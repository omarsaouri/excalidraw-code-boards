# Règles de création des diagrammes (boards Excalidraw)

S'applique à tout diagramme qui explique du code (étape, macro, script) dans n'importe quel projet.
Version 3, 2026-12-23 (§ 8 liens GitHub, sans chemin local).

## 1. Principes

- Format : fichier `.excalidraw` (JSON), ouvert dans VS Code (extension `pomdtr.excalidraw-editor`) ou sur excalidraw.com.
- Un board par étape (ou macro). Les fonctions internes appelées sont dessinées sur le même board.
- Public : développeur repreneur ET opérateur technique ou non technique. Les phrases des blocs sont en français métier, sans jargon de code.
- Thème sombre obligatoire : `appState.theme = "dark"`. Excalidraw stocke les couleurs du thème clair et les inverse à l'affichage : choisir les couleurs dans la palette standard Excalidraw (ci-dessous), jamais des couleurs pensées pour fond noir.
- Jamais de tiret cadratin (—) ni demi-cadratin (–) dans le texte d'un board. Utiliser `:`, `,`, `->` ou une nouvelle ligne.
- Le contenu vient uniquement du code lu (et de son fichier de constantes). Rien d'inventé : un doute se signale par une note, pas par une supposition dessinée.

## 2. Mise en page

- Lecture de gauche à droite, par colonnes de phases : Entrées (fichiers) -> Contrôles -> Lecture -> Traitements (transformations, recherches, comparaisons) -> Écriture -> Issues.
- Dans chaque colonne, empiler verticalement pour utiliser la hauteur au maximum ; éviter un board très large et plat.
- En haut à gauche : titre du board (taille 28) + ligne de contexte (projet, fichier source).
- En haut à droite : légende (frame « Légende ») avec un exemple de chaque type de bloc, de flèche et d'icône utilisés sur ce board.
- Le technique (écran figé, calcul manuel, `finally`, recalcul) est caché par défaut. Sur demande, il est ajouté dans une frame « Détails techniques » sous le flux principal, supprimable en un geste.

## 3. Polices et texte

- Texte des blocs : Excalifont (`fontFamily: 5`), taille 16 ; titres de blocs 20.
- Code : Comic Shanns (`fontFamily: 8`), couleur `#c2255c`. Tout nom venant du code (fonction, variable, constante, `fichier.py:ligne`) est écrit UNIQUEMENT ainsi.
- Le code n'apparaît jamais au milieu d'une phrase : il va sur une étiquette code séparée, posée sous le bloc concerné et groupée avec lui (`groupIds` communs) pour qu'ils bougent ensemble. Ex. : `run_import(book, catalogue_path)  import.py:42`.
- Noms de fichiers, feuilles et colonnes : toujours la valeur réelle entre guillemets (« "Commandes" »), jamais le nom de la constante.

## 4. Types de blocs

Couleurs données en valeurs du thème clair (fond / contour).

| Type | Forme | Fond | Contour | Icône |
|---|---|---|---|---|
| Fichier Excel | rectangle arrondi, contour pointillé | `#ebfbee` | `#2f9e44` pointillé | classeur |
| Lire | rectangle | `#a5d8ff` | `#1971c2` | flèche entrante |
| Écrire | rectangle | `#69db7c` | `#2f9e44` | crayon |
| Comparer / tester / filtrer | rectangle ; losange si le résultat crée deux chemins | `#ffec99` | `#f08c00` | balance (losange : point d'interrogation) |
| Transformer / calculer | rectangle | `#d0bfff` | `#6741d9` | baguette magique |
| Recherche V (lookup) | rectangle, contour épais (4) | `#bac8ff` | `#3b5bdb` | loupe |
| Supprimer / vider | rectangle | `#ffd8a8` | `#e8590c` | corbeille |
| Copier / coller | rectangle | `#99e9f2` | `#0c8599` | deux feuilles |
| Boucle | frame autour des blocs répétés | aucun | `#495057` | boucle circulaire |
| Note de règle métier | rectangle sans fond, contour pointillé fin | transparent | `#868e96` | aucune |
| Issue | ellipse | voir § 7 | voir § 7 | voir § 7 |

### 4.1 Bloc fichier Excel
Un bloc par fichier, qui contient toutes ses feuilles utilisées :
```
Fichier -> "Ventes 2026"
Feuille -> "Commandes"
  Colonnes lues -> "Client", "Code produit"
  Colonnes écrites -> "Libellé produit", "Prix unitaire"
Feuille -> "Catalogue"
  Colonnes lues -> "Code produit", "Libellé"
```
Aucune distinction entre classeur principal et fichier externe. Ni numéro de ligne d'en-têtes, ni mention « choisi au lancement » : seulement les noms de fichier, feuilles et colonnes.

### 4.2 Blocs action (lire, écrire, comparer, transformer, supprimer, copier)
Une phrase complète, au passif, qui dit quoi, où et comment :
`Colonne "Client" de la feuille "Commandes" lue en bloc`
Le mode est obligatoire : « en bloc » ou « ligne à ligne (~N lignes) ». Le ligne à ligne porte l'icône alerte : c'est un point de lenteur à repérer.

### 4.3 Bloc Recherche V (carte P1)
Quatre lignes fixes :
```
Cherche   : "Code produit" tronqué à 8   (Commandes)
Dans      : "Code produit" tronqué à 8   (Catalogue)
Ramène    : "Libellé"
Si absent : source suivante | cellule vide | erreur
```
Plusieurs sources de repli : une carte par source, numérotées 1, 2, 3, empilées verticalement, reliées par des flèches libellées « sinon ». Le dernier « sinon » mène à ce qui arrive sans correspondance. Les doublons (« la dernière occurrence gagne ») vont dans une note de règle métier.

## 5. Flèches

| Rôle | Style | Libellé |
|---|---|---|
| Ordre d'exécution | trait plein, épaisseur 2, `#1e1e1e` | aucun, ou la condition (« oui », « non », « sinon ») |
| Flux de données | pointillé, épaisseur 2, couleur du bloc source | obligatoire : la colonne ou la donnée transportée |
| Lien vers une note | pointillé fin, sans pointe, `#868e96` | aucun |

- Flèches coudées liées (`elbowed: true`, `startBinding` / `endBinding` avec `fixedPoint`) : elles restent accrochées aux blocs et se recalculent quand on les déplace.
- Routage : une flèche ne passe jamais au-dessus d'un bloc si un autre chemin existe (le kit choisit la voie qui croise le moins de blocs, puis la plus courte).
- Une flèche qui contourne tout le board (voie au-dessus ou au-dessous de tous les blocs) prend une opacité de 40, libellé compris, pour ne pas masquer le contenu.
- Texte d'un losange ou d'une ellipse : toujours centré.

## 6. Icônes

Couleur d'une icône : même teinte que son bloc, mais affichée plus foncée que le contour pour ne pas se confondre avec lui. Comme le thème sombre inverse les couleurs, on enregistre la nuance 5 de la palette Excalidraw (`#4dabf7`, `#51cf66`, `#fcc419`, `#845ef7`, `#5c7cfa`, `#ff6b6b`, `#ff922b`, `#22b8cf`, `#868e96`) alors que le contour utilise la nuance 9.

Icônes génériques, pas de logos de marque. Stockées en SVG dans `~/.claude/diagram-kit/icons/`, intégrées au board (`files`, dataURL), posées à cheval sur le coin haut gauche du bloc et groupées avec lui. Répertoire au § 10.

## 7. Issues (fin de l'étape)

| Issue | Fond / contour | Texte type |
|---|---|---|
| Succès | `#b2f2bb` / `#2f9e44` | Excel visible, classeur modifié non enregistré |
| Erreur | `#ffc9c9` / `#e03131` | Popup d'erreur, Excel fermé, fichier intact |
| Arrêt volontaire | `#ffd8a8` / `#e8590c` | Résultat dans le classeur, Excel reste ouvert |
| Avertissements | `#ffec99` / `#f08c00` | Liste affichée dans une popup, le run réussit |

Ne dessiner que les issues que le code peut réellement produire.

## 8. Liens vers le code

Chaque bloc issu d'un endroit précis du code porte :
- dans son étiquette code : `fichier.py:ligne` ;
- dans `link` : `https://github.com/<compte>/<dépôt>/blob/<branche>/<chemin>#L<ligne>`, calculé par le kit. Jamais de chemin absolu (`vscode://file/C:/Users/...`) : il contient le login et part dans git ;
- dans `customData.source` : `fichier.py:ligne` (chemin relatif au projet).

## 9. Fichiers, régénération et modifications manuelles

- Emplacement : `<projet>/docs/diagrams/<nom>.excalidraw`.
- Chaque élément généré a un `id` stable et sémantique (`import.read.commandes`, `import.lookup.libelle.1`) et `customData.generatedBy = "claude"`.
- Mise à jour d'un board existant : ne JAMAIS le régénérer de zéro. Lire le fichier, modifier uniquement les éléments générés concernés (texte, lien), garder leur position et leur taille si l'utilisateur les a bougés, ajouter les nouveaux blocs à proximité.
- Ne jamais toucher aux éléments sans `customData.generatedBy` (ajoutés à la main). Un élément généré supprimé par l'utilisateur n'est pas recréé sans demande.
- Après une mise à jour : lister ce qui a été ajouté, modifié, retiré.

## 10. Outillage

- `~/.claude/diagram-kit/excalidraw_kit.py` : générateur (classe `Board`, colonnes, blocs, flèches, frames, légende, fusion avec un fichier existant). Toujours l'utiliser plutôt que d'écrire le JSON à la main.
- Un script source par board, versionné à côté : `<projet>/docs/diagrams/_src/<nom>.py`. Le relancer met à jour le board (fusion § 9) et affiche le rapport ajoutés / modifiés / retirés.
- Changement de mise en page d'un board jamais retouché à la main : supprimer le `.excalidraw` puis relancer (la fusion garderait l'ancienne position des blocs).
- Icônes : `icons/*.svg`, générées par `make_icons.py`. Répertoire validé (2026-10-19) : classeur, feuille, colonne, lire, ecrire, comparer, recherche, transformer, decision, alerte, boucle, non_enregistre, fichier_externe, supprimer, copier. En SVG, Excalidraw les inverse en thème sombre comme les formes : les dessiner avec les couleurs du thème clair.
- Pas d'export `.svg` / `.png` (décision 2026-10-19) : le `.excalidraw` est le seul livrable.

## 11. Évolutions prévues

Ce qui reste à décider, à vérifier ou à faire sur l'étape est montré sur son board, pas seulement dans un fichier à part.

- Cadre « Évolutions prévues » sous le flux, sur toute la largeur du board (légende comprise). Sans évolution : texte gris « Aucune évolution prévue. ».
- Une carte par évolution, numérotée E1, E2… dans l'ordre du script : `Statut · En`, titre, explication, puis `Source : <document, section>`. Lien vers le code (étiquette code, `link`, `customData.source`) si l'évolution touche un endroit précis.
- Statuts (rectangle à contour pointillé) :

| Statut | Fond | Contour | Sens |
|---|---|---|---|
| À décider | `#fff9db` | `#f08c00` | question à trancher avec le métier ; l'hypothèse appliquée est dite |
| À vérifier | `#f1f3f5` | `#495057` | appliqué, reste à vérifier sur de vraies données |
| Prévu | `#e7f5ff` | `#1971c2` | décidé, pas encore fait |

- Badge `En` (même couleur que la carte) à cheval sur le coin haut droit du bloc concerné, groupé avec lui.
- La légende ajoute les trois statuts et « E1 sur un bloc = évolution n° 1 » dès qu'il y a une carte.
- Une évolution faite ou tranchée est retirée du script (le rapport de fusion la liste dans « retirés »).
- Kit : `b.planned(id, statut, titre, texte, source=..., related=<id du bloc>, src="fichier.py:ligne", code="nom")`, statut parmi `a_decider`, `a_verifier`, `prevu`.
