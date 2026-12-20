# ErgoRunes

Path of Exile 2, Expedition : en un raccourci, la valeur en chaos de chaque ligne du panneau
**Runeshape Combinations**, sans chercher à la main sur poe.ninja.

Ctrl+E en jeu, panneau ouvert : à droite de chaque ligne du panneau s'affiche sa valeur (quantité × prix unitaire),
la plus chère en doré ; objet non reconnu ou sans prix : « ? ». Tout disparaît au bout de 10 s. Un nouvel appui
relit l'écran : si la liste a défilé, les valeurs sont mises à jour ; si rien n'a changé, l'affichage se ferme.

Rien ne prend le focus ni n'intercepte la souris, aucune touche n'est envoyée au jeu. Design : `docs/design.md`.

Le client du jeu doit être **en anglais** : les noms lus sont comparés aux noms anglais de poe.ninja.

## Télécharger (sans Python)

Prendre le zip de la dernière version dans [Releases](https://github.com/Dezc/ergorunes/releases/latest),
le décompresser, lancer `ErgoRunes.exe`, puis Ctrl+E en jeu, panneau Runeshape ouvert. Le jeu doit être en anglais
et en plein écran fenêtré. Windows affiche une alerte au premier lancement (exe non signé) :
« Informations complémentaires », puis « Exécuter quand même ». Raccourci et réglages : `config.json` à côté de l'exe.
Pour quitter : clic droit sur l'icône près de l'horloge.

## Lancement (depuis les sources)

`ErgoRunes.bat` (venv, sans console, une seule instance). Icône dans la zone de notification, menu :
**Rafraîchir les prix** (au plus une fois par heure), **Forcer le rafraîchissement** (5 min minimum entre deux
interrogations), **Quitter**. Pas de démarrage avec Windows.

Si le raccourci est déjà pris par une autre appli, une notification le signale et ErgoRunes réessaie toutes les
30 s : il le récupère dès qu'il se libère. Le raccourci est global : tant qu'ErgoRunes tourne, Ctrl+E ne parvient plus
aux autres applis (recherche du navigateur, par exemple).

Installation (une fois) :

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Partager avec des amis (sans Python)

```
pwsh -NoProfile -File build.ps1
```

Produit `dist\ErgoRunes-<version>.zip` (PyInstaller, dossier `onedir`, environ 20 Mo) : `ErgoRunes.exe`, son dossier
`_internal`, un `config.json` par défaut (ligue et zone en auto, Ctrl+E) et `packaging\LISEZMOI.txt` pour les amis
(lancement, alerte SmartScreen, réglages). `dist\` et `build\` ne sont pas versionnés.

## Fonctionnement

- **Où lire** : la fenêtre du jeu (classe `POEWindowClass`) est retrouvée et sa zone cliente sert de repère ; à défaut,
  l'écran principal. L'interface de PoE2 suit la hauteur de la fenêtre et le panneau est ancré à gauche : la bande lue
  part du coin haut gauche du jeu, en fractions de sa hauteur (`ergorunes\geometry.py`). Plein écran fenêtré ou
  fenêtré, toutes résolutions, zoom de Windows compris (process DPI-aware par écran).
- **OCR** : OCR de Windows (`Windows.Media.Ocr` via pywinrt), en anglais s'il est installé, sinon la langue du profil.
  Sous 1300 px de haut, l'image est agrandie ×2 avant l'OCR. Lecture de « <quantité>x <nom> » (le « 1x » lu « IX »
  est corrigé), rapprochement avec les noms de poe.ninja. Seules restent les lignes alignées à droite sur la colonne
  des noms reconnus : le reste de la bande (titres, icônes, autre interface) est écarté.
- **Affichage** : étiquettes en colonne à droite des lignes, police proportionnelle à la hauteur du jeu.
- **Prix** : chaos = `primaryValue × core.rates.chaos` de l'API d'échange de poe.ninja (14 catégories, voir
  `types_ninja`). Ligue en auto : la ligue en cours d'après l'index de poe.ninja (`/poe2/api/data/index-state`).
  Cache rafraîchi en arrière-plan, au plus une fois par heure (au démarrage et à l'appui si le cache a plus d'une
  heure).

## Config · `config.json`

| Clé | Rôle |
|---|---|
| `ligue` | `auto` (ligue en cours selon poe.ninja) ou le nom exact (`Standard`…) |
| `zone` | `auto`, ou une zone forcée en pixels écran : `{"x": 75, "y": 223, "largeur": 735, "hauteur": 805}` |
| `raccourci` | `ctrl+e` (modificateurs `ctrl`, `alt`, `shift`, `win` + une lettre, un chiffre ou F1 à F24) |
| `duree_affichage_s` | durée d'affichage (10) |
| `seuil_rapprochement` | score minimal (0 à 1) pour accepter un nom lu par l'OCR |
| `types_ninja` | catégories d'échange de poe.ninja chargées |

Quitter puis relancer l'appli après une modification.

## Tester sans le jeu

```
.venv\Scripts\python -m ergorunes dry tests\fixtures\runeshape-gauche-1200x1600.png
.venv\Scripts\python -m ergorunes demo tests\fixtures\runeshape-gauche-1200x1600.png --echelle 0.675 --verif
.venv\Scripts\python -m pytest
```

- `dry <image>` : l'image tient lieu d'écran (le jeu occupe toute sa hauteur) ; classement dans la console.
- `demo <image>` : affiche l'image en fond et les étiquettes par-dessus, aux positions réelles, pendant la durée
  d'affichage (`--duree`, `--sans-fond`). `--verif` contrôle que le premier plan ne change pas et que les clics
  traversent.
- `--echelle 0.675` : réduit l'image (1600 px de haut vers 1080 px) pour simuler une autre résolution.
- `--prix tests\fixtures\ninja` : prix enregistrés au lieu du cache (aucun accès réseau).
- `refresh [--force]` : rafraîchit les prix en ligne de commande.
- Les mêmes commandes marchent avec `ErgoRunes.exe` à la place de `python -m ergorunes`.

## Fichiers

- Journal : `%LOCALAPPDATA%\ErgoRunes\ergorunes.log`
- Cache des prix : `%LOCALAPPDATA%\ErgoRunes\prices.json`
