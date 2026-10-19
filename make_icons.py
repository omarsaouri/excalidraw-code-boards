"""Génère les icônes SVG du kit (icons/*.svg). Couleurs du thème clair : Excalidraw
inverse les images SVG avec le reste du canvas en thème sombre. Teinte 5 de la palette
(contour des blocs = teinte 9) : affichée plus foncée que le contour, en thème sombre."""
from pathlib import Path

OUT = Path(__file__).parent / "icons"

ICONS = {
    "classeur": ("#51cf66", '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18"/>'),
    "feuille": ("#51cf66", '<path d="M3 20V8a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9z"/><path d="M3 20h18"/>'),
    "colonne": ("#51cf66", '<rect x="3" y="3" width="18" height="18" rx="2"/><rect x="9" y="3" width="6" height="18" fill="#51cf66" fill-opacity="0.35"/>'),
    "lire": ("#4dabf7", '<path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4"/><path d="M3 12h11M10 8l4 4-4 4"/>'),
    "ecrire": ("#51cf66", '<path d="M17 3l4 4L8 20H4v-4z"/><path d="M14 6l4 4"/>'),
    "comparer": ("#fcc419", '<path d="M12 3v18M7 21h10M4 7h16"/><path d="M4 7l-2 6a3 3 0 0 0 4 0zM20 7l-2 6a3 3 0 0 0 4 0z"/>'),
    "recherche": ("#5c7cfa", '<circle cx="10" cy="10" r="6"/><path d="M14.5 14.5L21 21"/>'),
    "transformer": ("#845ef7", '<path d="M3 21L15 9"/><path d="M13 7l4 4"/><path d="M18 2v4M16 4h4M21 9v2M20 10h2M9 2v2M8 3h2"/>'),
    "decision": ("#fcc419", '<path d="M12 2l10 10-10 10L2 12z"/><path d="M10 9.5a2 2 0 1 1 2.5 2c-.5.2-.5.7-.5 1.5M12 16v.5"/>'),
    "alerte": ("#ff6b6b", '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>'),
    "boucle": ("#868e96", '<path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v5h-5"/>'),
    "non_enregistre": ("#ff922b", '<path d="M5 3h11l4 4v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/><path d="M8 3v5h7V3M3 21L21 3"/>'),
    "fichier_externe": ("#4dabf7", '<path d="M3 7V5a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M10 14h7M14 11l3 3-3 3"/>'),
    "supprimer": ("#ff922b", '<path d="M4 7h16M10 7V4h4v3M6 7l1 14h10l1-14"/><path d="M10 11v6M14 11v6"/>'),
    "copier": ("#22b8cf", '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>'),
}

OUT.mkdir(exist_ok=True)
for name, (color, body) in ICONS.items():
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>\n')
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
print(len(ICONS), "icônes ->", OUT)
