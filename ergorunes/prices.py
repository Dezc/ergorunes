"""Prix poe.ninja : récupération (au plus une fois par heure), cache local, consultation."""

import json
import logging
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .config import MIN_REFRESH_S
from .matching import normalize

log = logging.getLogger(__name__)

NINJA_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
NINJA_INDEX_URL = "https://poe.ninja/poe2/api/data/index-state"
AUTO = "auto"
# User-Agent générique, sans aucune donnée personnelle.
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
# Même une demande explicite ne relance pas poe.ninja moins de 5 min après la précédente.
FORCE_FLOOR_S = 300


def prices_from_responses(responses: dict) -> tuple[dict, float | None]:
    """{type: réponse JSON} -> ({nom: {"chaos": prix unitaire, "type": type}}, chaos par divine)."""
    prices: dict[str, dict] = {}
    chaos_per_divine = None
    for typ, data in responses.items():
        core = data.get("core") or {}
        rates = core.get("rates") or {}
        primary = core.get("primary", "divine")
        if primary == "chaos":
            factor = 1.0
        elif rates.get("chaos"):
            factor = float(rates["chaos"])
            if primary == "divine":
                chaos_per_divine = factor
        else:
            log.warning("Type %s : pas de taux chaos, ignoré", typ)
            continue
        names = {item["id"]: item["name"] for item in data.get("items", []) if "id" in item and "name" in item}
        for line in data.get("lines", []):
            name = names.get(line.get("id"))
            value = line.get("primaryValue")
            if not name or value is None:
                continue
            prices.setdefault(name, {"chaos": float(value) * factor, "type": typ})
    return prices, chaos_per_divine


def pick_league(index: dict) -> str | None:
    """Ligue en cours d'après l'index de poe.ninja : la première ligue d'économie non hardcore,
    non privée et indexée (la ligue de défi), à défaut la première non hardcore hors Standard."""
    leagues = [lg for lg in index.get("economyLeagues", []) if not lg.get("hardcore") and not lg.get("isPrivate")]
    for lg in leagues:
        if lg.get("indexed"):
            return lg["name"]
    for lg in leagues:
        if lg.get("name") != "Standard":
            return lg["name"]
    return leagues[0]["name"] if leagues else None


def fetch_current_league(timeout: float = 15.0) -> str | None:
    req = urllib.request.Request(NINJA_INDEX_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return pick_league(json.loads(resp.read().decode("utf-8")))


def fetch_type(league: str, typ: str, timeout: float = 15.0) -> dict:
    query = urllib.parse.urlencode({"league": league, "type": typ}, quote_via=urllib.parse.quote)
    req = urllib.request.Request(f"{NINJA_URL}?{query}", headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all(league: str, types: list[str], pause_s: float = 0.3) -> dict:
    """Interroge poe.ninja pour chaque type. Renvoie {type: réponse} pour ceux qui ont répondu."""
    out = {}
    for i, typ in enumerate(types):
        if i:
            time.sleep(pause_s)
        try:
            out[typ] = fetch_type(league, typ)
        except Exception as exc:  # réseau, JSON
            log.warning("poe.ninja %s : %s", typ, exc)
    return out


@dataclass
class PriceBook:
    prices: dict = field(default_factory=dict)  # nom -> {"chaos", "type"}
    fetched_at: float | None = None
    league: str = ""
    chaos_per_divine: float | None = None

    def __post_init__(self):
        self._norm = {normalize(n): n for n in self.prices}

    def names(self):
        return list(self.prices)

    def unit_chaos(self, name: str | None) -> float | None:
        if not name:
            return None
        entry = self.prices.get(name)
        if entry is None:
            real = self._norm.get(normalize(name))
            entry = self.prices.get(real) if real else None
        return None if entry is None else entry["chaos"]

    def age_s(self, now: float | None = None) -> float | None:
        if self.fetched_at is None:
            return None
        return max(0.0, (now or time.time()) - self.fetched_at)

    def to_json(self) -> dict:
        return {
            "version": 1,
            "league": self.league,
            "fetched_at": self.fetched_at,
            "chaos_per_divine": self.chaos_per_divine,
            "prices": self.prices,
        }

    @classmethod
    def from_json(cls, data: dict) -> "PriceBook":
        return cls(
            prices=data.get("prices") or {},
            fetched_at=data.get("fetched_at"),
            league=data.get("league", ""),
            chaos_per_divine=data.get("chaos_per_divine"),
        )

    @classmethod
    def from_responses(cls, responses: dict, league: str = "", fetched_at: float | None = None) -> "PriceBook":
        prices, rate = prices_from_responses(responses)
        return cls(prices=prices, fetched_at=fetched_at, league=league, chaos_per_divine=rate)

    @classmethod
    def from_fixture_dir(cls, folder: Path, league: str = "") -> "PriceBook":
        responses = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(folder).glob("*.json"))}
        return cls.from_responses(responses, league=league, fetched_at=None)


class PriceStore:
    """Cache des prix et règle « au plus une interrogation de poe.ninja par heure »."""

    def __init__(self, cache_file: Path, league: str, types: list[str], fetcher=fetch_all, clock=time.time,
                 league_finder=fetch_current_league):
        self.cache_file = Path(cache_file)
        self.league_cfg = league or AUTO
        # ligue effective : celle de la config, ou en auto celle du cache puis de poe.ninja
        self.league = "" if self.league_cfg == AUTO else self.league_cfg
        self._league_finder = league_finder
        self.types = list(types)
        self._fetcher = fetcher
        self._clock = clock
        self._lock = threading.Lock()
        self._refreshing = threading.Lock()
        self.book = PriceBook(league=league)
        self.last_attempt: float | None = None
        self.on_change = None  # rappel après un rafraîchissement réussi

    # -- cache -------------------------------------------------------------
    def load_cache(self) -> bool:
        try:
            data = json.loads(self.cache_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return False
        except (OSError, ValueError):
            log.exception("Cache des prix illisible : %s", self.cache_file)
            return False
        book = PriceBook.from_json(data)
        self.last_attempt = data.get("last_attempt") or book.fetched_at
        if self.league_cfg != AUTO and book.league and book.league != self.league_cfg:
            log.info("Cache pour la ligue %r, config %r : prix ignorés", book.league, self.league_cfg)
            return False
        if self.league_cfg == AUTO:
            self.league = book.league
        with self._lock:
            self.book = book
        return True

    def _save(self):
        data = self.book.to_json()
        data["last_attempt"] = self.last_attempt
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.cache_file)

    # -- règle de fréquence -------------------------------------------------
    def seconds_until_allowed(self, force: bool = False) -> float:
        if self.last_attempt is None:
            return 0.0
        floor = FORCE_FLOOR_S if force else MIN_REFRESH_S
        return max(0.0, self.last_attempt + floor - self._clock())

    def is_stale(self) -> bool:
        age = self.book.age_s(self._clock())
        return age is None or age >= MIN_REFRESH_S

    # -- rafraîchissement ---------------------------------------------------
    def refresh(self, force: bool = False) -> str:
        """Interroge poe.ninja si la règle le permet. Renvoie un message d'état (français)."""
        if not self._refreshing.acquire(blocking=False):
            return "Rafraîchissement déjà en cours"
        try:
            wait = self.seconds_until_allowed(force)
            if wait > 0:
                return f"Prix déjà récents, prochain rafraîchissement possible dans {int(wait // 60) + 1} min"
            self.last_attempt = self._clock()
            if self.league_cfg == AUTO:
                try:
                    found = self._league_finder()
                except Exception as exc:
                    log.warning("Ligue en cours introuvable sur poe.ninja : %s", exc)
                    found = None
                if found:
                    if found != self.league:
                        log.info("Ligue en cours : %s", found)
                    self.league = found
            if not self.league:
                self._save_attempt_only()
                return "Ligue inconnue (poe.ninja ne répond pas), réessai dans une heure"
            log.info("Interrogation de poe.ninja (%d types, ligue %s)", len(self.types), self.league)
            responses = self._fetcher(self.league, self.types)
            if not responses:
                self._save_attempt_only()
                return "poe.ninja ne répond pas, anciens prix conservés"
            book = PriceBook.from_responses(responses, league=self.league, fetched_at=self._clock())
            # Types en échec : on garde leurs anciens prix.
            missing = [t for t in self.types if t not in responses]
            if missing and self.book.league == book.league:
                for name, entry in self.book.prices.items():
                    if entry.get("type") in missing:
                        book.prices.setdefault(name, entry)
                book = PriceBook(book.prices, book.fetched_at, book.league, book.chaos_per_divine)
            with self._lock:
                self.book = book
            self._save()
            log.info("Prix à jour : %d objets, %d types en échec", len(book.prices), len(missing))
            if self.on_change:
                self.on_change()
            return f"Prix à jour : {len(book.prices)} objets"
        except Exception:
            log.exception("Rafraîchissement des prix en échec")
            return "Rafraîchissement en échec (voir le journal)"
        finally:
            self._refreshing.release()

    def _save_attempt_only(self):
        try:
            self._save()
        except OSError:
            log.exception("Écriture du cache impossible")

    def refresh_async(self, force: bool = False, done=None) -> threading.Thread:
        def run():
            msg = self.refresh(force)
            if done:
                done(msg)

        t = threading.Thread(target=run, name="ergorunes-prix", daemon=True)
        t.start()
        return t

    def refresh_if_stale_async(self, done=None):
        if self.is_stale() and self.seconds_until_allowed() <= 0:
            return self.refresh_async(False, done)
        return None

    def snapshot(self) -> PriceBook:
        with self._lock:
            return self.book
