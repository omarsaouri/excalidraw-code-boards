"""Kit de génération de boards Excalidraw conformes à RULES.md.

Usage (script par board) :
    from excalidraw_kit import Board
    b = Board("Titre", "contexte", project_root=...)
    col = b.column("Entrées")
    col.file("import.file.main", [...lignes...], src="import.py:42")
    ...
    b.arrow("id", "a", "b", kind="exec" | "data" | "note", label=...)
    b.save(path)          # fusionne avec le fichier existant (RULES.md § 9)

Positions : colonnes de gauche à droite, blocs empilés verticalement dans chaque colonne.
"""

import base64
import json
import posixpath
import random
import re
import subprocess
import textwrap
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote

KIT = Path(__file__).parent
ICONS = KIT / "icons"

# Thème clair (Excalidraw inverse en thème sombre)
STYLES = {
    "file": dict(bg="#ebfbee", stroke="#2f9e44", dashed=True, icon="classeur", label="Fichier Excel"),
    "read": dict(bg="#a5d8ff", stroke="#1971c2", icon="lire", label="Lire"),
    "write": dict(bg="#69db7c", stroke="#2f9e44", icon="ecrire", label="Écrire"),
    "compare": dict(bg="#ffec99", stroke="#f08c00", icon="comparer", label="Comparer / tester"),
    "decision": dict(bg="#ffec99", stroke="#f08c00", icon="decision", label="Décision", shape="diamond"),
    "transform": dict(bg="#d0bfff", stroke="#6741d9", icon="transformer", label="Transformer / calculer"),
    "lookup": dict(bg="#bac8ff", stroke="#3b5bdb", icon="recherche", label="Recherche V", width=4),
    "delete": dict(bg="#ffd8a8", stroke="#e8590c", icon="supprimer", label="Supprimer / vider"),
    "copy": dict(bg="#99e9f2", stroke="#0c8599", icon="copier", label="Copier / coller"),
    "note": dict(bg="transparent", stroke="#868e96", dashed=True, width=1, label="Note de règle métier", color="#868e96"),
    "success": dict(bg="#b2f2bb", stroke="#2f9e44", shape="ellipse", label="Issue : succès"),
    "error": dict(bg="#ffc9c9", stroke="#e03131", shape="ellipse", icon="alerte", label="Issue : erreur"),
    "stop": dict(bg="#ffd8a8", stroke="#e8590c", shape="ellipse", label="Issue : arrêt volontaire"),
    "warning": dict(bg="#ffec99", stroke="#f08c00", shape="ellipse", icon="alerte", label="Issue : avertissements"),
}
# Évolutions prévues (RULES.md § 11) : statut -> libellé, fond, contour
PLANNED = {
    "a_decider": ("À décider", "#fff9db", "#f08c00"),
    "a_verifier": ("À vérifier", "#f1f3f5", "#495057"),
    "prevu": ("Prévu", "#e7f5ff", "#1971c2"),
}
INK, CODE_COLOR, MUTED = "#1e1e1e", "#c2255c", "#868e96"
TEXT_FONT, CODE_FONT = 5, 8          # Excalifont, Comic Shanns
FS, CODE_FS, H_FS = 16, 14, 20
CHAR_W = {TEXT_FONT: 0.6, CODE_FONT: 0.6}   # largeur moyenne d'un caractère, en em
PAD, GAP, COL_GAP, ICON = 18, 34, 140, 30


def _measure(text, size, font=TEXT_FONT):
    lines = text.split("\n")
    return max(len(l) for l in lines) * size * CHAR_W[font], len(lines) * size * 1.25


class Block:
    def __init__(self, board, id, kind, text, code=None, src=None, heading=False):
        self.board, self.id, self.kind, self.text = board, id, kind, text
        self.code, self.src, self.heading = code, src, heading
        st = STYLES.get(kind, {})
        self.shape = "text" if heading else st.get("shape", "rectangle")
        tw, th = _measure(text, H_FS if heading else FS)
        if self.shape == "diamond":
            self.w, self.h = tw * 2 + 40, th * 2 + 40
        elif self.shape == "ellipse":
            self.w, self.h = tw * 1.45 + 40, th * 1.6 + 40
        elif heading:
            self.w, self.h = tw, th
        else:
            self.w, self.h = tw + 2 * PAD, th + 2 * PAD
        self.code_h = _measure(code, CODE_FS, CODE_FONT)[1] + 6 if code else 0
        self.code_w = _measure(code, CODE_FS, CODE_FONT)[0] if code else 0
        self.x = self.y = 0
        self.gap_after = GAP

    @property
    def outer_w(self):
        return max(self.w, self.code_w)


class Column:
    def __init__(self, board, title):
        self.board, self.title, self.blocks = board, title, []

    def _add(self, *a, **k):
        b = Block(self.board, *a, **k)
        b.col = self
        self.blocks.append(b)
        self.board.blocks[b.id] = b
        return b

    def file(self, id, lines, src=None):
        return self._add(id, "file", "\n".join(lines), src=src)

    def action(self, id, kind, text, code=None, src=None):
        return self._add(id, kind, text, code=code, src=src)

    def lookup(self, id, cherche, dans, ramene, si_absent, code=None, src=None):
        text = f"Cherche : {cherche}\nDans : {dans}\nRamène : {ramene}\nSi absent : {si_absent}"
        return self._add(id, "lookup", text, code=code, src=src)

    def note(self, id, text):
        return self._add(id, "note", text)

    def issue(self, id, kind, text, code=None, src=None):
        return self._add(id, kind, text, code=code, src=src)

    def heading(self, id, text):
        return self._add(id, "heading", text, heading=True)

    def space(self, px):
        if self.blocks:
            self.blocks[-1].gap_after += px


class Board:
    def __init__(self, title, subtitle, project_root=None, icon_px=ICON):
        self.title, self.subtitle = title, subtitle
        self.root = Path(project_root) if project_root else None
        self.columns, self.blocks, self.arrows, self.frames, self.plans = [], {}, [], [], []
        self.prefix = None
        self._base_url = None

    def column(self, title=None):
        c = Column(self, title)
        self.columns.append(c)
        return c

    def arrow(self, id, a, b, kind="exec", label=None, route="auto"):
        self.arrows.append(dict(id=id, a=a, b=b, kind=kind, label=label, route=route))

    def frame(self, id, name, block_ids, icon="boucle"):
        self.frames.append(dict(id=id, name=name, ids=block_ids, icon=icon))

    def planned(self, id, status, title, text, source=None, related=None, src=None, code=None):
        """Évolution prévue (RULES.md § 11) : carte numérotée En dans le cadre du bas, badge En sur `related`."""
        assert status in PLANNED, status
        self.plans.append(dict(id=id, status=status, title=title, text=text, source=source,
                               related=related, src=src, code=code))

    # ------------------------------------------------------------ layout
    def _layout(self):
        x, top = 0, 130
        for col in self.columns:
            y = top + (40 if col.title else 0)
            col.x, col.w = x, max(b.outer_w for b in col.blocks)
            for b in col.blocks:
                b.x, b.y = x + (col.w - b.w) / 2 if b.shape in ("diamond", "ellipse") else x, y
                if b.shape == "rectangle" and b.kind != "note":
                    b.w = col.w          # largeur uniforme dans une colonne
                y += b.h + b.code_h + b.gap_after
            x += col.w + COL_GAP
        self.width = x - COL_GAP

    # ------------------------------------------------------------ éléments
    def _base(self, id, t, x, y, w, h, **kw):
        e = dict(id=id, type=t, x=x, y=y, width=w, height=h, angle=0, strokeColor=INK,
                 backgroundColor="transparent", fillStyle="solid", strokeWidth=2, strokeStyle="solid",
                 roughness=1, opacity=100, groupIds=[], frameId=None, roundness=None,
                 seed=random.randint(1, 2**30), version=1, versionNonce=random.randint(1, 2**30),
                 isDeleted=False, boundElements=[], updated=int(time.time() * 1000), link=None,
                 locked=False, customData={"generatedBy": "claude"})
        e.update(kw)
        self.els.append(e)
        return e

    def _text(self, id, x, y, s, size=FS, font=TEXT_FONT, color=INK, container=None, w=None, h=None,
              align="left", valign="top", **kw):
        mw, mh = _measure(s, size, font)
        return self._base(id, "text", x, y, w or mw, h or mh, text=s, originalText=s, fontSize=size,
                          fontFamily=font, textAlign=align, verticalAlign=valign, containerId=container,
                          autoResize=container is None, lineHeight=1.25, strokeColor=color, **kw)

    def _icon(self, id, name, x, y, size, group):
        fid = f"icon-{name}"
        if fid not in self.files:
            data = base64.b64encode((ICONS / f"{name}.svg").read_bytes()).decode()
            now = int(time.time() * 1000)
            self.files[fid] = dict(mimeType="image/svg+xml", id=fid, created=now, lastRetrieved=now,
                                   dataURL=f"data:image/svg+xml;base64,{data}")
        return self._base(id, "image", x, y, size, size, fileId=fid, status="saved", scale=[1, 1],
                          crop=None, strokeColor="transparent", groupIds=group)

    def _link(self, src):
        if not src:
            return None
        path, _, line = src.rpartition(":")
        base = self._github_base()
        return f"{base}{quote(posixpath.normpath(self._prefix + path))}#L{line}" if base else None

    def _github_base(self):
        """Adresse GitHub du projet, sans chemin local (il contiendrait le login). None hors d'un dépôt GitHub."""
        if self._base_url is None:
            self._base_url, self._prefix = "", ""
            if self.root:
                def git(*args):
                    r = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, encoding="utf-8")
                    return r.stdout.strip() if r.returncode == 0 else ""
                depot = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", git("remote", "get-url", "origin"))
                if depot:
                    branche = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/") or "main"
                    self._base_url = f"https://github.com/{depot[1]}/blob/{branche}/"
                    self._prefix = git("rev-parse", "--show-prefix")
        return self._base_url

    def _emit_block(self, b):
        st = STYLES.get(b.kind, {})
        group = [f"g:{b.id}"]
        if b.heading:
            self._text(b.id, b.x, b.y, b.text, size=H_FS, color=INK)
            return
        r = self._base(b.id, b.shape, b.x, b.y, b.w, b.h, backgroundColor=st["bg"], strokeColor=st["stroke"],
                       strokeWidth=st.get("width", 2), strokeStyle="dashed" if st.get("dashed") else "solid",
                       roundness={"type": 3} if b.shape == "rectangle" else {"type": 2},
                       groupIds=group, link=self._link(b.src),
                       customData={"generatedBy": "claude", "source": b.src})
        if b.shape == "rectangle":
            t = self._text(f"{b.id}.text", b.x + PAD, b.y + PAD, b.text, container=r["id"],
                           color=st.get("color", INK), w=b.w - 2 * PAD, h=b.h - 2 * PAD,
                           valign="middle", groupIds=group)
        else:                                   # losange / ellipse : texte centré
            tw, th = _measure(b.text, FS)
            t = self._text(f"{b.id}.text", b.x + (b.w - tw) / 2, b.y + (b.h - th) / 2, b.text,
                           container=r["id"], color=st.get("color", INK), w=tw, h=th,
                           align="center", valign="middle", groupIds=group)
        r["boundElements"].append({"id": t["id"], "type": "text"})
        if st.get("icon"):
            self._icon(f"{b.id}.icon", st["icon"], b.x - ICON / 2 + 6, b.y - ICON / 2 + 4, ICON, group)
        if b.code:
            label = b.code + (f"   {b.src}" if b.src else "")
            self._text(f"{b.id}.code", b.x, b.y + b.h + 6, label, size=CODE_FS, font=CODE_FONT,
                       color=CODE_COLOR, groupIds=group)

    # ------------------------------------------------------------ routage des flèches
    def _obstacles(self, skip):
        boxes = [(b.x, b.y, b.x + b.outer_w, b.y + b.h + b.code_h)
                 for b in self.blocks.values() if b.id not in skip]
        boxes += [(e["x"], e["y"], e["x"] + e["width"], e["y"] + e["height"]) for e in self.els
                  if e["type"] == "text" and (e["id"] in ("title", "subtitle") or e["id"].startswith("col."))]
        return boxes

    @staticmethod
    def _crossings(path, boxes, m=8):
        n = 0
        for (x1, y1), (x2, y2) in zip(path, path[1:]):
            for bx0, by0, bx1, by1 in boxes:
                if y1 == y2 and by0 - m < y1 < by1 + m and min(x1, x2) < bx1 + m and max(x1, x2) > bx0 - m:
                    n += 1
                elif x1 == x2 and bx0 - m < x1 < bx1 + m and min(y1, y2) < by1 + m and max(y1, y2) > by0 - m:
                    n += 1
        return n

    @staticmethod
    def _length(path):
        return sum(abs(x2 - x1) + abs(y2 - y1) for (x1, y1), (x2, y2) in zip(path, path[1:]))

    def _route(self, A, B, top, bottom):
        """Chemin orthogonal (points absolus) qui croise le moins de blocs. Renvoie (chemin, côtés, voie externe ?)."""
        ax0, ay0, ax1, ay1 = A.x, A.y, A.x + A.w, A.y + A.h
        bx0, by0, bx1, by1 = B.x, B.y, B.x + B.w, B.y + B.h
        acx, acy, bcx, bcy = (ax0 + ax1) / 2, (ay0 + ay1) / 2, (bx0 + bx1) / 2, (by0 + by1) / 2
        boxes = self._obstacles({A.id, B.id})
        if B.col is A.col:
            if by0 >= ay1:      # même colonne, vers le bas
                my = (ay1 + A.code_h + by0) / 2
                path = [(acx, ay1), (acx, by0)] if abs(acx - bcx) < 1 else [(acx, ay1), (acx, my), (bcx, my), (bcx, by0)]
                return path, ("b", "t"), False
            return [(acx, ay0), (bcx, by1)], ("t", "b"), False
        if bx0 > ax1:           # vers la droite : sortie à droite, voie horizontale au choix, entrée à gauche
            gx1 = A.col.x + A.col.w + COL_GAP / 2
            gx2 = B.col.x - COL_GAP / 2
            if abs(gx1 - gx2) < 1:
                return [(ax1, acy), (gx1, acy), (gx1, bcy), (bx0, bcy)], ("r", "l"), False
            between = [b for b in self.blocks.values() if A.col.x + A.col.w < b.x < B.col.x]
            lanes = {acy, bcy, top, bottom}
            for b in between:
                lanes |= {b.y - 18, b.y + b.h + b.code_h + 18}
            best = None
            for lane in lanes:
                path = [(ax1, acy), (gx1, acy), (gx1, lane), (gx2, lane), (gx2, bcy), (bx0, bcy)]
                score = (self._crossings(path, boxes), lane in (top, bottom), self._length(path))
                if best is None or score < best[0]:
                    best = (score, path, lane in (top, bottom) and lane not in (acy, bcy))
            return best[1], ("r", "l"), best[2]
        return [(ax0, acy), (bx1, bcy)], ("l", "r"), False

    @staticmethod
    def _clean(path):
        out = [path[0]]
        for p in path[1:]:
            if p != out[-1]:
                out.append(p)
        i = 1
        while i < len(out) - 1:          # retire les points alignés
            (x0, y0), (x1, y1), (x2, y2) = out[i - 1], out[i], out[i + 1]
            if (x0 == x1 == x2) or (y0 == y1 == y2):
                out.pop(i)
            else:
                i += 1
        return out

    def _emit_arrow(self, a, top, bottom):
        ea, eb = self.by_id.get(a["a"]), self.by_id.get(a["b"])
        if not ea or not eb:
            return
        A, B = self.blocks[a["a"]], self.blocks[a["b"]]
        path, (sa, sb), outer = self._route(A, B, top, bottom)
        out = {"r": (6, 0), "l": (-6, 0), "t": (0, -6), "b": (0, 6)}
        path = self._clean(path)
        path[0] = (path[0][0] + out[sa][0], path[0][1] + out[sa][1])
        path[-1] = (path[-1][0] + out[sb][0], path[-1][1] + out[sb][1])

        def fixed(e, side, p):          # point d'accroche en ratio de la boîte (liaison Excalidraw 0.18)
            fx = {"r": 1.0, "l": 0.0}.get(side, (p[0] - e["x"]) / e["width"])
            fy = {"b": 1.0, "t": 0.0}.get(side, (p[1] - e["y"]) / e["height"])
            return [round(fx, 4), round(fy, 4) if fy != 0.5 else 0.5001]

        x1, y1 = path[0]
        pts = [[px - x1, py - y1] for px, py in path]
        kind = a["kind"]
        color = {"exec": INK, "note": MUTED}.get(kind) or STYLES.get(A.kind, {}).get("stroke", INK)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        ar = self._base(a["id"], "arrow", x1, y1, max(xs) - min(xs), max(ys) - min(ys), points=pts,
                        lastCommittedPoint=None, startArrowhead=None,
                        endArrowhead=None if kind == "note" else "arrow", elbowed=True, roundness=None,
                        fixedSegments=None, startIsSpecial=False, endIsSpecial=False,
                        strokeColor=color, strokeWidth=1 if kind == "note" else 2,
                        opacity=40 if outer else 100,
                        strokeStyle={"exec": "solid", "data": "dashed", "note": "dotted"}[kind],
                        startBinding={"elementId": ea["id"], "focus": 0, "gap": 6,
                                      "fixedPoint": fixed(ea, sa, path[0])},
                        endBinding={"elementId": eb["id"], "focus": 0, "gap": 6,
                                    "fixedPoint": fixed(eb, sb, path[-1])})
        ea["boundElements"].append({"id": ar["id"], "type": "arrow"})
        eb["boundElements"].append({"id": ar["id"], "type": "arrow"})
        if a["label"]:
            t = self._text(f"{a['id']}.label", x1, y1, a["label"], size=14, color=color, container=ar["id"],
                           align="center", valign="middle", opacity=ar["opacity"])
            ar["boundElements"].append({"id": t["id"], "type": "text"})

    def _emit_frame(self, f):
        members = [self.blocks[i] for i in f["ids"]]
        x0 = min(b.x for b in members) - 30
        y0 = min(b.y for b in members) - 50
        x1 = max(b.x + b.outer_w for b in members) + 30
        y1 = max(b.y + b.h + b.code_h for b in members) + 30
        fr = self._base(f["id"], "frame", x0, y0, x1 - x0, y1 - y0, name=f["name"], strokeColor="#495057",
                        backgroundColor="transparent", roughness=0)
        for e in self.els:
            if e is not fr and any(e["id"] == i or e["id"].startswith(i + ".") for i in f["ids"]):
                e["frameId"] = fr["id"]
        if f["icon"]:
            self._icon(f"{f['id']}.icon", f["icon"], x0 + 8, y0 + 8, 26, [])
        return fr

    def _legend(self, x, y):
        used = []
        for b in self.blocks.values():
            if not b.heading and b.kind not in used:
                used.append(b.kind)
        items, ly = [], y + 50
        self._text("legend.title", x + 20, y + 14, "Légende", size=H_FS)
        for k in used:
            st = STYLES[k]
            shape = st.get("shape", "rectangle")
            r = self._base(f"legend.{k}", shape, x + 50, ly, 210, 40, backgroundColor=st["bg"],
                           strokeColor=st["stroke"], strokeWidth=st.get("width", 2),
                           strokeStyle="dashed" if st.get("dashed") else "solid",
                           roundness={"type": 3} if shape == "rectangle" else {"type": 2})
            t = self._text(f"legend.{k}.text", x + 58, ly + 8, st["label"], size=14, container=r["id"],
                           color=st.get("color", INK), w=194, h=24, align="center", valign="middle")
            r["boundElements"].append({"id": t["id"], "type": "text"})
            if st.get("icon"):
                self._icon(f"legend.{k}.icon", st["icon"], x + 14, ly + 6, 28, [])
            ly += 52
        if self.plans:
            for status, (lab, bg, stroke) in PLANNED.items():
                r = self._base(f"legend.planned.{status}", "rectangle", x + 50, ly, 210, 40, backgroundColor=bg,
                               strokeColor=stroke, strokeStyle="dashed", roundness={"type": 3})
                t = self._text(f"legend.planned.{status}.text", x + 58, ly + 8, f"Évolution : {lab}", size=14,
                               container=r["id"], w=194, h=24, align="center", valign="middle")
                r["boundElements"].append({"id": t["id"], "type": "text"})
                ly += 52
            self._text("legend.planned.badge", x + 20, ly,
                       "E1 sur un bloc = évolution n° 1,\ndétaillée en bas du board", size=14)
            ly += 52
        for kind, lab in (("exec", "ordre d'exécution"), ("data", "flux de données (libellé = donnée)"),
                          ("note", "lien vers une note")):
            self._base(f"legend.arrow.{kind}", "arrow", x + 20, ly + 10, 70, 0, points=[[0, 0], [70, 0]],
                       lastCommittedPoint=None, startArrowhead=None,
                       endArrowhead=None if kind == "note" else "arrow", elbowed=False, roundness=None,
                       strokeColor=MUTED if kind == "note" else (INK if kind == "exec" else "#1971c2"),
                       strokeStyle={"exec": "solid", "data": "dashed", "note": "dotted"}[kind],
                       strokeWidth=1 if kind == "note" else 2, startBinding=None, endBinding=None)
            self._text(f"legend.arrow.{kind}.text", x + 104, ly, lab, size=14)
            ly += 36
        self._text("legend.code", x + 20, ly + 4, "nom_dans_le_code()  fichier.py:ligne", size=CODE_FS,
                   font=CODE_FONT, color=CODE_COLOR)
        ly += 40
        fr = self._base("legend", "frame", x, y, 420, ly - y, name="Légende", strokeColor="#495057", roughness=0)
        for e in self.els:
            if e["id"].startswith("legend.") and e["type"] != "frame":
                e["frameId"] = "legend"

    # ------------------------------------------------------------ évolutions prévues (§ 11)
    @staticmethod
    def _wrap(s):
        return "\n".join("\n".join(textwrap.wrap(line, PLANNED_WRAP)) or "" for line in s.split("\n"))

    def _planned_text(self, p):
        return (f"{PLANNED[p['status']]['label']} · {p['num']}\n{self._wrap(p['title'])}\n\n"
                f"{self._wrap(p['text'])}\n\nSource : {self._wrap(p['source'])}")

    def _emit_planned(self):
        """Frame(s) « Évolutions prévues » sous tout le reste, toujours présente(s) ; badges sur les blocs."""
        y = max(e["y"] + e["height"] for e in self.els) + 120
        max_x = max(max(e["x"] + e["width"] for e in self.els), 1400)
        cats = list(dict.fromkeys(p["category"] for p in self.planned_items)) or [None]
        for ci, cat in enumerate(cats):
            fid = "planned" if ci == 0 and cat is None else f"planned.cat.{ci}"
            name = "Évolutions prévues" + (f" : {cat}" if cat else "")
            items = [p for p in self.planned_items if p["category"] == cat]
            x, row_y, row_h, ids = 30, y + 60, 0, []
            if not items:
                ids.append(self._text("planned.none", x, row_y, "Aucune évolution prévue.", color=MUTED)["id"])
                row_h = 30
            for p in items:
                st, text = PLANNED[p["status"]], self._planned_text(p)
                tw, th = _measure(text, FS)
                w, h = max(tw + 2 * PAD, PLANNED_MIN_W), th + 2 * PAD
                code = " ".join(v for v in (p["code"], p["src"]) if v)
                code_h = _measure(code, CODE_FS, CODE_FONT)[1] + 6 if code else 0
                if x > 30 and x + w > max_x:
                    x, row_y, row_h = 30, row_y + row_h + 40, 0
                eid, group = f"planned.{p['id']}", [f"g:planned.{p['id']}"]
                r = self._base(eid, "rectangle", x, row_y, w, h, backgroundColor=st["bg"], strokeColor=st["stroke"],
                               strokeStyle="dashed", roundness={"type": 3}, groupIds=group,
                               link=p["url"] or self._link(p["src"]),
                               customData={"generatedBy": "claude", "source": p["src"],
                                           "planned": {k: p[k] for k in ("num", "status", "title", "text", "source",
                                                                          "url", "src", "category", "related")}})
                t = self._text(f"{eid}.text", x + PAD, row_y + PAD, text, container=r["id"], w=w - 2 * PAD,
                               h=h - 2 * PAD, valign="middle", groupIds=group)
                r["boundElements"].append({"id": t["id"], "type": "text"})
                ids += [eid, t["id"]]
                if code:
                    ids.append(self._text(f"{eid}.code", x, row_y + h + 6, code, size=CODE_FS, font=CODE_FONT,
                                          color=CODE_COLOR, groupIds=group)["id"])
                x += w + 40
                row_h = max(row_h, h + code_h)
            fr = self._base(fid, "frame", 0, y, max_x, row_y + row_h + 40 - y, name=name, strokeColor="#495057",
                            roughness=0)
            for e in self.els:
                if e["id"] in ids:
                    e["frameId"] = fr["id"]
            y = row_y + row_h + 100
        per_block = {}
        for p in self.planned_items:
            b = self.blocks.get(p["related"]) if p["related"] else None
            if not b:
                continue
            k = per_block.setdefault(b.id, 0)
            per_block[b.id] += 1
            st, bx, by = PLANNED[p["status"]], b.x + b.w - 56 - k * 52, b.y - 14
            r = self._base(f"badge.{p['id']}", "rectangle", bx, by, 48, 28, backgroundColor=st["bg"],
                           strokeColor=st["stroke"], strokeStyle="dashed", roundness={"type": 3},
                           groupIds=[f"g:{b.id}"])
            t = self._text(f"badge.{p['id']}.text", bx + 4, by + 4, p["num"], size=14, container=r["id"], w=40, h=20,
                           align="center", valign="middle", groupIds=[f"g:{b.id}"])
            r["boundElements"].append({"id": t["id"], "type": "text"})

    # ------------------------------------------------------------ sortie
    def _build(self):
        self._layout()
        self.els, self.files = [], {}
        self._text("title", 0, 0, self.title, size=28)
        self._text("subtitle", 0, 44, self.subtitle, size=FS, color=MUTED)
        for col in self.columns:
            if col.title:
                self._text(f"col.{col.title}", col.x, 130, col.title.upper(), size=FS, color=MUTED)
        for b in self.blocks.values():
            self._emit_block(b)
        self.by_id = {e["id"]: e for e in self.els}
        frames = [self._emit_frame(f) for f in self.frames]
        bottom = max([b.y + b.h + b.code_h for b in self.blocks.values()]
                     + [f["y"] + f["height"] for f in frames]) + 40
        top = min([b.y for b in self.blocks.values()] + [f["y"] for f in frames]) - 30
        for a in self.arrows:
            self._emit_arrow(a, top, bottom)
        self._legend(self.width + COL_GAP, 130)
        self._emit_planned(bottom)

    def _emit_planned(self, bottom):
        """Cadre « Évolutions prévues » sous le flux, sur toute la largeur du board (RULES.md § 11)."""
        legend = next(e for e in self.els if e["id"] == "legend")
        x1 = legend["x"] + legend["width"]
        y0 = max(bottom, legend["y"] + legend["height"]) + 60
        x, cy, h = 30, y0 + 60, 20
        if not self.plans:
            self._text("planned.none", x, cy, "Aucune évolution prévue.", color=MUTED, frameId="planned")
        for n, p in enumerate(self.plans, 1):
            lab, bg, stroke = PLANNED[p["status"]]
            lines = [f"{lab} · E{n}", *textwrap.wrap(p["title"], 46), "", *textwrap.wrap(p["text"], 46)]
            if p["source"]:
                lines += ["", *textwrap.wrap(f"Source : {p['source']}", 55)]
            s = "\n".join(lines)
            tw, th = _measure(s, FS)
            w, bh = max(tw + 2 * PAD, 440), th + 2 * PAD
            pid, group = f"planned.{p['id']}", [f"g:planned.{p['id']}"]
            r = self._base(pid, "rectangle", x, cy, w, bh, backgroundColor=bg, strokeColor=stroke,
                           strokeStyle="dashed", roundness={"type": 3}, groupIds=group, frameId="planned",
                           link=self._link(p["src"]), customData={"generatedBy": "claude", "source": p["src"]})
            t = self._text(f"{pid}.text", x + PAD, cy + PAD, s, container=pid, w=w - 2 * PAD, h=bh - 2 * PAD,
                           valign="middle", groupIds=group, frameId="planned")
            r["boundElements"].append({"id": t["id"], "type": "text"})
            card_h = bh
            if p["code"] or p["src"]:
                label = " ".join(v for v in (p["code"], p["src"]) if v)
                self._text(f"{pid}.code", x, cy + bh + 6, label, size=CODE_FS, font=CODE_FONT, color=CODE_COLOR,
                           groupIds=group, frameId="planned")
                card_h += 6 + CODE_FS * 1.25
            h = max(h, card_h)
            x += w + 40
            rel = self.blocks.get(p["related"]) if p["related"] else None
            if rel:                          # badge En à cheval sur le coin haut droit du bloc concerné
                bid, bgrp = f"badge.{p['id']}", [f"g:{rel.id}"]
                br = self._base(bid, "rectangle", rel.x + rel.w - 56, rel.y - 14, 48, 28, backgroundColor=bg,
                                strokeColor=stroke, strokeStyle="dashed", roundness={"type": 3}, groupIds=bgrp)
                bt = self._text(f"{bid}.text", br["x"] + 4, br["y"] + 4, f"E{n}", size=14, container=bid,
                                w=40, h=20, align="center", valign="middle", groupIds=bgrp)
                br["boundElements"].append({"id": bt["id"], "type": "text"})
        self._base("planned", "frame", 0, y0, x1, h + 100, name="Évolutions prévues",
                   strokeColor="#495057", roughness=0)

    def save(self, path):
        """Écrit le board ; fusionne avec un fichier existant sans perdre les retouches manuelles."""
        self._build()
        path = Path(path)
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        report = {"ajoutés": [], "modifiés": [], "retirés": [], "gardés (manuels)": 0}
        new_ids = [e["id"] for e in self.els]
        if old:
            olds = {e["id"]: e for e in old["elements"]}
            title = olds.get("title", {})
            registry = set((title.get("customData") or {}).get("registry", []))
            merged = []
            for e in self.els:
                o = olds.get(e["id"])
                if o is None and e["id"] in registry:
                    continue                    # supprimé à la main : on ne le recrée pas
                if o is None:
                    report["ajoutés"].append(e["id"])
                    merged.append(e)
                    continue
                if o.get("isDeleted"):
                    merged.append(o)
                    continue
                # garder la géométrie posée par l'utilisateur, mettre à jour le contenu ; la section
                # « Évolutions prévues » et ses badges sont toujours recalculés (RULES.md § 11)
                for k in ("x", "y", "width", "height", "points", "groupIds", "frameId"):
                    if k in o and not e["id"].startswith(("planned", "badge.")):
                        e[k] = o[k]
                if any(e.get(k) != o.get(k) for k in ("text", "link", "backgroundColor", "strokeColor")):
                    report["modifiés"].append(e["id"])
                    e["version"] = o.get("version", 1) + 1
                else:
                    e["version"], e["versionNonce"], e["seed"] = o["version"], o["versionNonce"], o["seed"]
                merged.append(e)
            kept = [o for o in old["elements"] if not (o.get("customData") or {}).get("generatedBy")]
            report["gardés (manuels)"] = len(kept)
            report["retirés"] = [i for i, o in olds.items()
                                 if (o.get("customData") or {}).get("generatedBy") and i not in new_ids]
            files = {**old.get("files", {}), **self.files}
            self.els = merged + kept
            registry |= set(new_ids)
        else:
            files, registry = self.files, set(new_ids)
            report["ajoutés"] = new_ids
        for e in self.els:
            if e["id"] == "title":
                e["customData"] = {"generatedBy": "claude", "registry": sorted(registry)}
        doc = {"type": "excalidraw", "version": 2, "source": "claude-code/diagram-kit", "elements": self.els,
               "appState": {"theme": "dark", "viewBackgroundColor": "#ffffff", "gridSize": None,
                            "currentItemFontFamily": TEXT_FONT},
               "files": files}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        return report


# ---------------------------------------------------------------- index des évolutions prévues (§ 11)
STATUS_ORDER = list(PLANNED)


def planned_items(repo_root):
    """Toutes les cartes « Évolutions prévues » des boards du dépôt (lues dans les .excalidraw)."""
    root = Path(repo_root)
    out = []
    # docs/diagrams à la racine et jusqu'à 2 niveaux de sous-projets (pas de « ** » : trop lent sur
    # un dossier synchronisé OneDrive avec un venv)
    files = [f for pat in ("docs/diagrams/*.excalidraw", "*/docs/diagrams/*.excalidraw",
                           "*/*/docs/diagrams/*.excalidraw") for f in root.glob(pat)]
    for f in sorted(files, key=lambda p: (len(p.relative_to(root).parts) > 3, p.as_posix().lower())):
        els = json.loads(f.read_text(encoding="utf-8"))["elements"]
        title = next((e.get("text", "") for e in els if e["id"] == "title"), f.stem)
        rel = f.relative_to(root)
        project = rel.parts[0] if rel.parts[0] != "docs" else "(général)"
        found = False
        for e in els:
            p = (e.get("customData") or {}).get("planned")
            if p and not e.get("isDeleted"):
                found = True
                out.append(dict(p, board=rel.as_posix(), board_title=title, project=project))
        if not found:
            out.append(dict(board=rel.as_posix(), board_title=title, project=project, num=None))
    return out


def _md_link(text, target):
    return f"[{text}]({target if target.startswith(('http://', 'https://')) else quote(target)})"


def _md_cell(s):
    return " ".join(str(s).split()).replace("|", r"\|")


def write_planned_index(repo_root, out_md):
    """Écrit le .md de synthèse (à la racine du dépôt) à partir des boards. Ne pas éditer le .md à la main."""
    root = Path(repo_root)
    items = planned_items(root)
    boards = {}
    for it in items:
        boards.setdefault(it["board"], {"title": it["board_title"], "project": it["project"], "items": []})
        if it.get("num"):
            boards[it["board"]]["items"].append(it)
    labels = [PLANNED[s]["label"] for s in STATUS_ORDER]
    lines = [
        "# Évolutions prévues",
        "",
        f"> Généré le {date.today():%d/%m/%Y} par `python ~/.claude/diagram-kit/excalidraw_kit.py index` "
        "à partir des cartes « Évolutions prévues » des boards Excalidraw. Ne pas éditer à la main : "
        "modifier le script `_src` du board concerné, le relancer, puis relancer l'index.",
        "",
        "## Synthèse",
        "",
        "| Board | " + " | ".join(labels) + " | Total |",
        "|---|" + "---:|" * (len(labels) + 1),
    ]
    totals = [0] * len(labels)
    for path, b in boards.items():
        counts = [sum(1 for it in b["items"] if it["status"] == s) for s in STATUS_ORDER]
        totals = [a + c for a, c in zip(totals, counts)]
        lines.append(f"| {b['project']} : {_md_link(b['title'], path)} | "
                     + " | ".join(str(c or "") for c in counts) + f" | {sum(counts) or ''} |")
    lines.append("| **Total** | " + " | ".join(f"**{c}**" for c in totals) + f" | **{sum(totals)}** |")
    project = None
    for path, b in boards.items():
        if not b["items"]:
            continue
        if b["project"] != project:
            project = b["project"]
            lines += ["", f"## {project}"]
        lines += ["", f"### {_md_link(b['title'], path)}", "",
                  "| # | Statut | Évolution | Description | Source |", "|---|---|---|---|---|"]
        for it in sorted(b["items"], key=lambda i: int(i["num"][1:])):
            src = _md_cell(it["source"])
            if it.get("url"):
                src += " · " + _md_link("ticket", it["url"])
            if it.get("src"):
                file, _, line = it["src"].rpartition(":")
                base = Path(path).parents[2].as_posix() if len(Path(path).parts) > 3 else ""
                target = f"{base}/{file}" if base else file
                src += f" · [{it['src']}]({quote(target)}#L{line})"
            cat = f" ({it['category']})" if it.get("category") else ""
            lines.append(f"| {it['num']} | {PLANNED[it['status']]['label']} | {_md_cell(it['title'])}{cat} | "
                         f"{_md_cell(it['text'])} | {src} |")
    Path(out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_md


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "index":
        repo = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
        out = Path(sys.argv[3]) if len(sys.argv) > 3 else repo / "EVOLUTIONS_PREVUES.md"
        print(write_planned_index(repo, out))
    else:
        print("usage : python excalidraw_kit.py index [racine_du_depot] [sortie.md]")
