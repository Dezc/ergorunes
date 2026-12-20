# ErgoRunes · design (2026-12-20)

## Intention

En Expedition (PoE2, ligue Conquerors of Wraeclast), le panneau **Runeshape Combinations** liste les objets que Tom peut
obtenir (« 1x Uhtred's Saga », « 3x Artificer's Orb », « 1x Greater Robust Rune »…). Il doit souvent choisir vite, et
chercher chaque prix à la main sur poe.ninja prend trop de temps. ErgoRunes donne la réponse en un raccourci.

## Ce que voit Tom

Ctrl+Alt+D en jeu, panneau ouvert :
1. **Sur la page**, à droite de chaque ligne de la liste : la valeur de la ligne en chaos (quantité × prix unitaire).
   La ligne la plus chère est mise en avant (couleur dorée, plus grande).
2. **Sur le côté droit du jeu** : un tooltip qui reprend les lignes lues, classées par valeur décroissante, la plus chère
   en tête et en avant.
3. Tout disparaît au bout de 10 s ou au prochain Ctrl+Alt+D. Rien ne prend le focus, rien n'intercepte la souris.

Objet non reconnu : la ligne apparaît avec « ? » en fin de classement. Prix inconnu de poe.ninja : idem.

## Périmètre

- Seulement ce panneau, à cet emplacement (zone fixe, réglable dans `config.json`), jeu en 3840×1600 plein écran fenêtré.
- Seulement les lignes visibles : si la liste défile, Tom fait défiler puis rappuie.
- **Anti-buts** : n'envoyer aucune touche ni aucun clic au jeu ; aucun appel au site de trade de GGG ; aucune
  interrogation de poe.ninja plus d'une fois par heure ; aucune fenêtre qui vole le focus au jeu.

## Approches envisagées

- **Retenue : appli Python résidente** (icône de la zone de notification, comme Voice ou FishHook) : raccourci global,
  capture de la zone, OCR Windows, correspondance floue avec les noms de poe.ninja, fenêtres d'affichage par-dessus le
  jeu. Réponse en 0,2 s environ.
- Écartée : raccourci AutoHotkey qui lance un script PowerShell (1 à 2 s de chargement de l'OCR à chaque appui).
- Écartée : reconnaissance des icônes de runes (fragile, et il faudrait recoder les recettes ; le texte du résultat suffit).
- Écartée : passer par Exiled Exchange (ne lit que les objets copiés par Ctrl+C).

## Comment

- **Zone lue** (pixels écran, 3840×1600) : x 75, y 223, largeur 735, hauteur 805 (colonne des recettes du panneau).
  Mesurée sur `tests/fixtures/runeshape-gauche-1200x1600.png` (capture recadrée aux 1200 premiers pixels, mêmes
  coordonnées que l'écran).
- **OCR** : `Windows.Media.Ocr` (langue installée : fr-FR seulement, suffit pour ces noms anglais). Testé sur la
  capture : 8 lignes sur 8 justes en 0,1 s, « 1x » lu « IX ». Les rectangles des lignes OCR donnent la position de
  chaque étiquette de prix.
- **Lecture d'une ligne** : `<quantité>x <nom>`, avec corrections OCR de la quantité (I, l, |, i → 1 ; O, o → 0).
  Nom rapproché de la liste complète des noms poe.ninja (`difflib` ou équivalent, seuil à calibrer sur la capture).
- **Prix** : API publique poe.ninja, `https://poe.ninja/poe2/api/economy/exchange/current/overview?league=<ligue>&type=<type>`.
  Réponse : `items` (id → nom), `lines` (`id`, `primaryValue` en divine), `core.rates.chaos` (chaos par divine).
  Prix en chaos = `primaryValue × core.rates.chaos`. Les Sagas sont dans `Ritual`, les runes dans `Runes`, les
  Artificer's Orb dans `Currency` : charger tous les types d'échange de poe.ninja (Currency, Fragments, Runes, Ritual,
  Expedition, et les autres qui répondent). Cache local (`%LOCALAPPDATA%\ErgoRunes\prices.json`), rafraîchi au plus
  une fois par heure, en arrière-plan, au démarrage et à l'appui si le cache est vieux. User-Agent générique.
  Relevé du 20/12 pour contrôle : Uhtred's Saga ≈ 10,5 c ; Olroth's 4,5 ; Medved's 2,8 ; Vorana's 2 ;
  Greater Robust Rune 0,45 ; Artificer's Orb 0,08 l'unité.
- **Affichage des prix** : chaos avec une décimale (deux sous 1 chaos).

## Laissé au constructeur

Bibliothèques exactes (raccourci global, capture, OCR depuis Python, fenêtres transparentes non cliquables et sans
focus), position et style précis du tooltip de droite (sans masquer durablement les objectifs de map : il disparaît
seul), structure du code, tests.

## Évolutions (2026-12-20, après l'essai en jeu)

- Raccourci : **Ctrl+E** (Ctrl+Alt+D était tenu par Exiled Exchange 2).
- **Tooltip de droite retiré** : les étiquettes à côté des lignes suffisent. Les points 2 et 3 de « Ce que voit Tom »
  ne portent plus que sur les étiquettes.
- **Toutes résolutions** : la zone fixe devient une bande calculée depuis la fenêtre du jeu, en fractions de sa
  hauteur (zone forcée encore possible dans `config.json`). Agrandissement ×2 avant l'OCR sous 1300 px de haut.
  Seules les lignes alignées à droite sur la colonne des noms reconnus sont gardées.
- **Ligue en auto** : la ligue en cours d'après l'index de poe.ninja.
- **Partage** : exécutable PyInstaller zippé (`build.ps1`) pour des amis sans Python.
