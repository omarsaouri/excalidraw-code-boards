# excalidraw-code-boards

Kit pour générer des boards [Excalidraw](https://excalidraw.com) qui expliquent du code étape par étape (macros, scripts de traitement de fichiers Excel…), lisibles par un développeur comme par un opérateur non technique.

- **`RULES.md`** : les règles de création (types de blocs, couleurs, polices, flèches, icônes, mise en page, régénération sans perdre les retouches manuelles).
- **`excalidraw_kit.py`** : le générateur (Python 3, sans dépendance).
- **`icons/`** : 15 icônes SVG génériques, générées par `make_icons.py`.

## Utilisation

Un script par board, par exemple `docs/diagrams/_src/import.py` :

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".claude" / "diagram-kit"))
from excalidraw_kit import Board

b = Board("Import des commandes", "Source : import.py", project_root=Path(__file__).parents[3])

c = b.column("Entrées")
c.file("in.ventes", ['Fichier -> "Ventes 2026"', 'Feuille -> "Commandes"',
                     '   Colonnes lues -> "Code produit"'])

c = b.column("Lecture")
c.action("read.cmd", "read", 'Feuille "Commandes" lue en bloc',
         code="read_sheet(ws)", src="import.py:12")

c = b.column("Traitements")
c.lookup("lk.libelle", '"Code produit" (Commandes)', '"Code produit" (Catalogue)',
         '"Libellé"', "cellule vide", code="lookup", src="import.py:20")

c = b.column("Issues")
c.issue("end.ok", "success", "Succès")

b.arrow("d.in", "in.ventes", "read.cmd", kind="data", label='"Commandes"')
b.arrow("x.1", "read.cmd", "lk.libelle")
b.arrow("x.2", "lk.libelle", "end.ok")

print(b.save(Path(__file__).parents[1] / "import.excalidraw"))
```

Relancer le script met le board à jour : les éléments ajoutés ou déplacés à la main sont conservés.

## Évolutions prévues (RULES.md § 11)

Chaque board a une frame « Évolutions prévues » sous le flux (vide : « Aucune évolution prévue. »). On y ajoute une carte par changement pas encore fait :

```python
b.planned("libelle-vide", "prevu", "Ignorer les libellés vides",
          "Une source dont la valeur est vide passe à la source suivante.",
          source="décision du 20/10/2026", related="lk.libelle",
          src="import.py:20")
```

Statuts : `prevu`, `desactive`, `a_decider`, `bug`, `a_verifier`. Les évolutions générales (appli, UI, distribution) vont sur `docs/diagrams/evolutions_generales.excalidraw` à la racine du dépôt. Synthèse de tout le dépôt, générée à partir des boards :

```
python ~/.claude/diagram-kit/excalidraw_kit.py index <racine_du_depot>   # -> EVOLUTIONS_PREVUES.md
```

Ouvrir le `.excalidraw` dans VS Code (extension `pomdtr.excalidraw-editor`) ou par glisser-déposer sur excalidraw.com. Le board est en thème sombre.

## Avec Claude Code

Placé dans `~/.claude/diagram-kit/` et référencé depuis `~/.claude/CLAUDE.md`, le kit est appliqué automatiquement :

```markdown
## Diagrammes de code

Avant de créer ou modifier un diagramme qui explique du code (board Excalidraw `.excalidraw`), lire et appliquer `~/.claude/diagram-kit/RULES.md`.
```
