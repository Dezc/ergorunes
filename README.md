# ErgoRunes

Path of Exile 2, Expedition : en un raccourci, la valeur en chaos de chaque ligne du panneau
**Runeshape Combinations**, sans chercher à la main sur poe.ninja.

Ctrl+Alt+D en jeu, panneau ouvert :

- à droite de chaque ligne du panneau, sa valeur (quantité × prix unitaire), la plus chère en doré ;
- sur le côté droit du jeu (à gauche des objectifs de map), un tooltip qui classe les lignes de la plus chère à la
  moins chère ; objet non reconnu ou sans prix : « ? » en fin de liste ;
- tout disparaît au bout de 10 s. Un nouvel appui relit l'écran : si la liste a défilé, les valeurs sont mises à jour ;
  si rien n'a changé, l'affichage se ferme.

Rien ne prend le focus ni n'intercepte la souris, aucune touche n'est envoyée au jeu. Design : `docs/design.md`.

## Lancement

`ErgoRunes.bat` (sans console, une seule instance). Icône dans la zone de notification, menu :
**Rafraîchir les prix** (au plus une fois par heure), **Forcer le rafraîchissement** (5 min minimum entre deux
interrogations), **Quitter**. Pas de démarrage avec Windows.

Si le raccourci est déjà pris par une autre appli, une notification le signale et ErgoRunes réessaie toutes les
30 s : il le récupère dès qu'il se libère. Sur ce PC, **Exiled Exchange 2** tient Ctrl+Alt+D (vérification de prix
« verrouillée », `hotkeyLocked`) : soit lui retirer ce raccourci dans ses réglages, soit changer `raccourci` ici.

Installation (une fois) :

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Fonctionnement

Capture de la zone fixe du panneau (`mss`), OCR de Windows (`Windows.Media.Ocr` via pywinrt, langue fr-FR), lecture
de « <quantité>x <nom> » (le « 1x » lu « IX » est corrigé), rapprochement du nom avec les noms de poe.ninja, prix en
chaos = `primaryValue × core.rates.chaos` de l'API d'échange de poe.ninja (14 catégories, voir `types_ninja`).
Les prix sont mis en cache et rafraîchis en arrière-plan, au plus une fois par heure (au démarrage et à l'appui si le
cache a plus d'une heure).

## Config · `config.json`

| Clé | Rôle |
|---|---|
| `ligue` | ligue poe.ninja (`Conquerors of Wraeclast`) |
| `zone` | zone lue en pixels écran : `x`, `y`, `largeur`, `hauteur` (jeu en 3840×1600) |
| `raccourci` | `ctrl+alt+d` (modificateurs `ctrl`, `alt`, `shift`, `win` + une lettre, un chiffre ou F1 à F24) |
| `duree_affichage_s` | durée d'affichage (10) |
| `etiquettes.decalage_x` | écart entre le bord droit de la zone et les étiquettes |
| `tooltip.marge_droite`, `tooltip.haut` | position du tooltip : distance au bord droit de l'écran, haut |
| `seuil_rapprochement` | score minimal (0 à 1) pour accepter un nom lu par l'OCR |
| `types_ninja` | catégories d'échange de poe.ninja chargées |

Quitter puis relancer l'appli après une modification.

## Tester sans le jeu

```
.venv\Scripts\python -m ergorunes dry tests\fixtures\runeshape-gauche-1200x1600.png
.venv\Scripts\python -m ergorunes demo tests\fixtures\runeshape-gauche-1200x1600.png --verif
.venv\Scripts\python -m pytest
```

- `dry <image>` : lit l'image (mêmes coordonnées que l'écran) et affiche le classement dans la console.
- `demo <image>` : affiche l'image en fond et les fenêtres par-dessus, aux positions réelles, pendant la durée
  d'affichage (`--duree`, `--sans-fond`). `--verif` contrôle que le premier plan ne change pas et que les clics
  traversent.
- `--prix tests\fixtures\ninja` : prix enregistrés au lieu du cache (aucun accès réseau).
- `refresh [--force]` : rafraîchit les prix en ligne de commande.

## Fichiers

- Journal : `%LOCALAPPDATA%\ErgoRunes\ergorunes.log`
- Cache des prix : `%LOCALAPPDATA%\ErgoRunes\prices.json`
