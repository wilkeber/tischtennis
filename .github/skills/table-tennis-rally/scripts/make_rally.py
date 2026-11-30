#!/usr/bin/env python3
"""Generate a draw.io table tennis rally diagram from a spec file.

Usage:
    python make_rally.py --spec <spec.yaml> --out <diagram.drawio> [--template <tisch_template.drawio>]

The template provides the table, net, centre line and the 3x3 position grid
per half. The generator removes the template's example arrow and adds:
  - straight ball arrows (cell centre to cell centre), labelled with the shot
  - serve arrows starting behind the server's baseline
  - order badges (numbered layout) or one table per ball (per-ball layout)
  - target zone highlights, title and captions

Spec format: references/diagram-specs.md. Stdlib only.
"""

import argparse
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_TEMPLATE = SCRIPT_DIR.parent / "assets" / "tisch_template.drawio"

PLAYERS = ("A", "B")
SIDES = ("VH", "MITTE", "RH")
DEPTHS = ("KURZ", "MITTE", "LANG")

PLAIN_SHOTS = {"VH", "RH", "VHT", "VHK", "VHB", "VHS", "RHT", "RHK", "RHB", "RHS", "BLOCK"}
SERVE_SPINS = {"0", "↑", "↓", "→", "←", "↗", "↘", "↙", "↖"}

ARROW_STYLE = "endArrow=classic;html=1;rounded=0;strokeWidth=4;strokeColor=#000000;"
LABEL_TEXT_STYLE = ("text;html=1;align=center;verticalAlign=middle;"
                   "fontSize=24;fontColor=#000000;")
LABEL_VTEXT_STYLE = LABEL_TEXT_STYLE + "horizontal=0;"
TARGET_STYLE = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"
                "strokeWidth=3;dashed=0;opacity=70;")
TITLE_STYLE = "text;html=1;align=center;verticalAlign=middle;fontSize=24;fontStyle=1;"
CAPTION_STYLE = "text;html=1;align=center;verticalAlign=middle;fontSize=20;"
NET_STYLE = "endArrow=none;html=1;rounded=0;strokeWidth=4;"
MID_STYLE = "endArrow=none;html=1;strokeWidth=1;rounded=0;"

BALL_KEYS = {"from", "to", "shot", "repeat", "caption"}
REQUIRED_BALL_KEYS = {"from", "to", "shot"}


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- spec parsing

def _strip_comment(line):
    if line.lstrip().startswith("#"):
        return ""
    i = line.find(" #")
    return line[:i] if i >= 0 else line


def _field(text):
    key, sep, value = text.partition(":")
    if not sep:
        return None
    return key.strip().lower(), value.strip().strip('"').strip("'")


def parse_spec(path):
    spec = {"balls": [], "targets": []}
    section = None
    item = None
    for lineno, raw in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()
        if indent == 0:
            section, item = None, None
            kv = _field(content)
            if kv is None:
                raise SpecError(f"line {lineno}: expected 'key: value', got: {content!r}")
            key, value = kv
            if key in ("balls", "targets"):
                spec[key] = []
                section, item = key, None
            else:
                spec[key] = value
        else:
            if section is None:
                raise SpecError(f"line {lineno}: indented line outside 'balls:'/'targets:'")
            if content.startswith("- "):
                item = {}
                spec[section].append(item)
                content = content[2:].strip()
                if not content:
                    continue
            if item is None:
                raise SpecError(f"line {lineno}: field before list item")
            kv = _field(content)
            if kv is None:
                item["cell"] = content
            else:
                item[kv[0]] = kv[1]
    return spec


def validate_spec(spec, warnings):
    for key in spec:
        if key not in ("title", "layout", "balls", "targets"):
            warnings.append(f"unknown top-level key '{key}' ignored")
    if not spec["balls"]:
        raise SpecError("spec contains no balls")
    layout = spec.get("layout", "numbered").strip().lower()
    if layout not in ("numbered", "per-ball"):
        raise SpecError(f"invalid layout '{spec.get('layout')}' (use 'numbered' or 'per-ball')")
    spec["layout"] = layout
    for i, ball in enumerate(spec["balls"], 1):
        missing = REQUIRED_BALL_KEYS - set(ball)
        unknown = set(ball) - BALL_KEYS
        if unknown:
            raise SpecError(f"ball {i}: unknown field(s): {', '.join(sorted(unknown))}")
        if missing:
            raise SpecError(f"ball {i}: missing field(s): {', '.join(sorted(missing))}")
        if "repeat" in ball:
            if ball["repeat"] in ("∞", "infinity", "unbegrenzt"):
                ball["repeat"] = "∞"
            else:
                try:
                    ball["repeat"] = int(ball["repeat"])
                except ValueError:
                    raise SpecError(f"ball {i}: repeat must be a whole number "
                                    f"or '∞'")
                if ball["repeat"] < 1:
                    raise SpecError(f"ball {i}: repeat must be 1 or more")
        if ball.get("caption") and layout == "numbered":
            warnings.append(f"ball {i}: caption is only shown in per-ball layout")
    for i, target in enumerate(spec["targets"], 1):
        if "cell" not in target or not target["cell"]:
            raise SpecError(f"target {i}: expected a position or 'cell: <position>'")
    if layout == "numbered" and len(spec["balls"]) > 9:
        warnings.append("more than 9 balls in one diagram may look cluttered")
    if layout == "per-ball" and len(spec["balls"]) > 6:
        warnings.append("per-ball layout becomes very wide with more than 6 balls")
    return spec


# ------------------------------------------------------- positions and shots

def parse_position(name, allow_player_only=False):
    parts = [p.strip().upper() for p in name.strip().split("-")]
    if not parts or parts[0] not in PLAYERS:
        raise SpecError(f"invalid position '{name}' (must start with A or B)")
    player = parts[0]
    if len(parts) == 1:
        if not allow_player_only:
            raise SpecError(f"position '{name}' needs a side (e.g. {player}-VH-LANG)")
        side, depth = "MITTE", "LANG"
    elif len(parts) == 2:
        side, depth = parts[1], "MITTE"
    elif len(parts) == 3:
        side, depth = parts[1], parts[2]
    else:
        raise SpecError(f"invalid position '{name}'")
    if side not in SIDES:
        raise SpecError(f"invalid side in '{name}' (use VH, MITTE or RH)")
    if depth not in DEPTHS:
        raise SpecError(f"invalid depth in '{name}' (use KURZ, MITTE or LANG)")
    return player, side, depth


def parse_shot(shot):
    s = shot.strip()
    up = s.upper()
    if up in PLAIN_SHOTS:
        return {"kind": "shot", "label": "Block" if up == "BLOCK" else up}
    if up in ("AUFSCHLAG", "A"):
        return {"kind": "serve", "label": "A", "spin": None}
    if s[:1].upper() == "A" and len(s) >= 2 and s[1:] in SERVE_SPINS:
        return {"kind": "serve", "label": s, "spin": s[1:]}
    raise SpecError(f"unknown shot '{shot}' (see references/shot-abbreviations.md)")


# ------------------------------------------------------------------- template

class Template:
    def __init__(self, tree, table, rects, table_style, cell_style):
        self.tree = tree
        self.model = tree.find(".//mxGraphModel")
        self.mxroot = self.model.find("root")
        self.table = table
        self.rects = rects
        self.table_style = table_style
        self.cell_style = cell_style
        self.cell_w = rects[0][2]
        tx, ty, tw, th = table
        self.cols = sorted({x + w / 2 for x, y, w, h in rects})
        rows = sorted({y + h / 2 for x, y, w, h in rects})
        mid = ty + th / 2
        self.top_rows = [r for r in rows if r < mid]
        self.bottom_rows = [r for r in rows if r > mid]
        self.net_y = mid
        self.mid_x = self.cols[1]


def load_template(path):
    tree = ET.parse(path)
    model = tree.find(".//mxGraphModel")
    if model is None:
        raise SpecError(f"{path}: no mxGraphModel found (not a draw.io file?)")
    mxroot = model.find("root")
    if mxroot is None:
        raise SpecError(f"{path}: no mxGraphModel/root found (not a draw.io file?)")

    table_cell = None
    group_id = None
    for c in mxroot:
        style = c.get("style") or ""
        if c.get("vertex") == "1" and c.get("parent") == "1":
            if "group" in style:
                group_id = c.get("id")
            elif table_cell is None:
                table_cell = c
    if table_cell is None or group_id is None:
        raise SpecError(f"{path}: table rectangle or cell group not found")

    def geo(cell):
        g = cell.find("mxGeometry")
        return (float(g.get("x", 0)), float(g.get("y", 0)),
                float(g.get("width", 0)), float(g.get("height", 0)))

    tx, ty, tw, th = geo(table_cell)
    if tw <= 0 or th <= 0:
        raise SpecError(f"{path}: table rectangle has no size")

    group = next(c for c in mxroot if c.get("id") == group_id)
    gx, gy, _, _ = geo(group)
    rects = []
    cell_style = None
    for c in mxroot:
        if c.get("parent") == group_id and c.get("vertex") == "1":
            x, y, w, h = geo(c)
            rects.append((gx + x, gy + y, w, h))
            if cell_style is None:
                cell_style = c.get("style") or ""
    if len(rects) != 18:
        raise SpecError(f"{path}: expected 18 position cells, found {len(rects)}")
    if len({(w, h) for _, _, w, h in rects}) != 1:
        raise SpecError(f"{path}: position cells have differing sizes")
    cols = {x + w / 2 for x, _, w, _ in rects}
    rows = {y + h / 2 for _, y, _, h in rects}
    if len(cols) != 3 or len(rows) != 6:
        raise SpecError(f"{path}: expected a 3x6 cell grid")
    # Fade the 18 zone boxes out: they are a placement guide, not content.
    cell_style = (cell_style or "").replace("opacity=20", "opacity=6")
    return Template(tree, (tx, ty, tw, th), rects,
                    table_cell.get("style") or "", cell_style)


# ------------------------------------------------------------------ geometry

def col_center(tmpl, player, side):
    if player == "A":
        return {"RH": tmpl.cols[0], "MITTE": tmpl.cols[1], "VH": tmpl.cols[2]}[side]
    return {"VH": tmpl.cols[0], "MITTE": tmpl.cols[1], "RH": tmpl.cols[2]}[side]


def row_center(tmpl, player, depth):
    if player == "A":
        return {"KURZ": tmpl.bottom_rows[0], "MITTE": tmpl.bottom_rows[1],
                "LANG": tmpl.bottom_rows[2]}[depth]
    return {"KURZ": tmpl.top_rows[2], "MITTE": tmpl.top_rows[1],
            "LANG": tmpl.top_rows[0]}[depth]


def cell_rect(tmpl, player, side, depth):
    cx = col_center(tmpl, player, side)
    cy = row_center(tmpl, player, depth)
    for x, y, w, h in tmpl.rects:
        if abs(x + w / 2 - cx) < 0.5 and abs(y + h / 2 - cy) < 0.5:
            return x, y, w, h
    raise SpecError(f"no grid cell matches {player}-{side}-{depth}")


def serve_start(tmpl, player, cx):
    tx, ty, tw, th = tmpl.table
    if player == "A":
        return cx, ty + th + 30
    return cx, ty - 30


def check_chain(balls, warnings):
    """Warn when the rally path is broken (ball k+1 must start at ball k's end)."""
    prev = None
    for i, ball in enumerate(balls, 1):
        start = parse_position(ball["from"], allow_player_only=True)
        if prev is not None and start != prev:
            warnings.append(f"ball {i}: starts at {'-'.join(start).lower()} but ball "
                            f"{i - 1} ended at {'-'.join(prev).lower()} - the rally "
                            f"path is disconnected")
        prev = parse_position(ball["to"])


def ball_segment(tmpl, ball, index, warnings):
    """Compute the start/end points and shot of one ball segment."""
    shot = parse_shot(ball["shot"])
    fp, fs, fd = parse_position(ball["from"], allow_player_only=shot["kind"] == "serve")
    tp, ts_, td = parse_position(ball["to"])
    if fp == tp:
        raise SpecError(f"ball {index}: 'from' and 'to' are on the same half")
    x1 = col_center(tmpl, fp, fs)
    y1 = row_center(tmpl, fp, fd)
    x2 = col_center(tmpl, tp, ts_)
    y2 = row_center(tmpl, tp, td)
    if shot["kind"] == "serve":
        if fd != "LANG":
            warnings.append(f"ball {index}: serve 'from' is not at LANG (baseline)")
        x1, y1 = serve_start(tmpl, fp, x1)
    return (x1, y1), (x2, y2), shot


def node_cell(tmpl, node):
    """Return the grid cell (x, y) containing the node, or None if outside."""
    x, y = node
    for rx, ry, rw, rh in tmpl.rects:
        if rx <= x < rx + rw and ry <= y < ry + rh:
            return (rx, ry)
    return None


def serve_from_cell(tmpl, ball, shot):
    """Grid cell a serve start node is assigned to for offset purposes.

    The serve start lies behind the baseline; it is assigned to the LANG
    cell of the serving player's column so it is offset together with any
    other nodes in that cell.
    """
    fp, fs, fd = parse_position(ball["from"], allow_player_only=True)
    return cell_rect(tmpl, fp, fs, "LANG")[:2]


def compute_node_offsets(tmpl, cells, warnings):
    """Horizontal offset per path node, so nodes sharing a cell stay apart.

    `cells` holds one grid-cell key (or None) per path node. All nodes
    assigned to the same cell are spread horizontally with spacing
    cell_width / (N + 2), centred on the cell centre; a single node per cell
    means no offset. Serve start nodes lie behind the baseline but are
    assigned to their from-cell (the LANG cell of the serving column), so
    they are offset together with the cell's other nodes.
    """
    by_cell = {}
    for idx, cell in enumerate(cells):
        if cell is None:
            continue
        by_cell.setdefault(cell, []).append(idx)
    offsets = [0.0] * len(cells)
    for (rx, ry), idxs in by_cell.items():
        n = len(idxs)
        if n > 4:
            warnings.append(f"{n} path nodes share the cell at ({rx}, {ry}); "
                            f"the diagram may look cluttered")
        for rank, idx in enumerate(idxs):
            offsets[idx] = (rank - (n - 1) / 2) * (tmpl.cell_w / (n + 2))
    return offsets





# ------------------------------------------------------------ XML generation

def fmt(v):
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def add_vertex(mxroot, cid, value, style, x, y, w, h):
    cell = ET.SubElement(mxroot, "mxCell", {
        "id": cid, "value": value, "style": style, "vertex": "1", "parent": "1"})
    ET.SubElement(cell, "mxGeometry", {
        "x": fmt(x), "y": fmt(y), "width": fmt(w), "height": fmt(h), "as": "geometry"})


def add_edge(mxroot, cid, style, p1, p2):
    edge = ET.SubElement(mxroot, "mxCell", {
        "id": cid, "value": "", "style": style, "edge": "1", "parent": "1"})
    geo = ET.SubElement(edge, "mxGeometry", {"relative": "1", "as": "geometry"})
    ET.SubElement(geo, "mxPoint", {"x": fmt(p1[0]), "y": fmt(p1[1]), "as": "sourcePoint"})
    ET.SubElement(geo, "mxPoint", {"x": fmt(p2[0]), "y": fmt(p2[1]), "as": "targetPoint"})
    return edge


def label_length(text):
    """Estimated rendered text length in px."""
    return max(70, 13 * len(text)) + 14


def title_y(ty, label_data):
    """Y position for the title: above the table and any top-half label.

    The title always sits at least 45 px above the table top edge; it moves
    further up only when a rotated top-half label extends above that line.
    """
    tops = [s[1] - 10 - label_length(t) for _, t, s, b in label_data if not b]
    y = ty - 45
    for top in tops:
        y = min(y, top - 45)
    return y


def add_label(mxroot, cid, text, start, below):
    """Place the shot label rotated 90 degrees, centered on the start node.

    Bottom-half starts get the label just below the node, top-half starts
    just above it, so labels stay anchored to the executing player. The box
    is laid out horizontally (length x 30) and rotated about its centre, so
    the visual footprint is 30 px wide x length tall, starting 10 px away
    from the node and extending away from the table.
    """
    length = label_length(text)
    cy = start[1] + 10 + length / 2 if below else start[1] - 10 - length / 2
    add_vertex(mxroot, cid, text, LABEL_VTEXT_STYLE,
               start[0] - length / 2, cy - 15, length, 30)


def add_target(mxroot, tmpl, cid, pos, dx=0):
    player, side, depth = parse_position(pos)
    x, y, w, h = cell_rect(tmpl, player, side, depth)
    add_vertex(mxroot, cid, "", TARGET_STYLE, x + dx, y, w, h)


def emit_table(mxroot, tmpl, dx, suffix):
    tx, ty, tw, th = tmpl.table
    add_vertex(mxroot, f"{suffix}table", "", tmpl.table_style, tx + dx, ty, tw, th)
    add_edge(mxroot, f"{suffix}net", NET_STYLE, (tx + dx, tmpl.net_y), (tx + dx + tw, tmpl.net_y))
    add_edge(mxroot, f"{suffix}mid", MID_STYLE, (tmpl.mid_x + dx, ty), (tmpl.mid_x + dx, ty + th))
    for i, (x, y, w, h) in enumerate(tmpl.rects):
        add_vertex(mxroot, f"{suffix}cell-{i}", "", tmpl.cell_style, x + dx, y, w, h)


def strip_example_arrow(tmpl):
    root = tmpl.mxroot
    doomed = set()
    changed = True
    while changed:
        changed = False
        for c in root.iter("mxCell"):
            cid = c.get("id")
            if cid in doomed:
                continue
            style = c.get("style") or ""
            if c.get("edge") == "1" and "endArrow=classic" in style:
                doomed.add(cid)
                changed = True
            elif c.get("parent") in doomed:
                doomed.add(cid)
                changed = True
    for parent in root.iter():
        for child in list(parent):
            if child.get("id") in doomed:
                parent.remove(child)


def ball_label(shot, ball, index, total):
    parts = []
    if total >= 2:
        parts.append(f"{index}.")
    parts.append(shot["label"])
    if ball.get("repeat") == "∞":
        parts.append("∞")
    elif isinstance(ball.get("repeat"), int) and ball["repeat"] > 1:
        parts.append(f"{ball['repeat']}x")
    return " ".join(parts)


def generate_numbered(tmpl, spec, balls, warnings):
    # The template's table, net, centre line and grid stay as they are;
    # only the example arrow is removed.
    strip_example_arrow(tmpl)
    root = tmpl.mxroot
    for i, target in enumerate(spec["targets"], 1):
        add_target(root, tmpl, f"rally-target-{i}", target["cell"])
    check_chain(balls, warnings)
    # Collect per-ball segments. Consecutive balls share a node when one
    # ends where the next starts; other ends get their own node entry, so
    # disconnected paths (e.g. serve + repeating cycle) render correctly.
    segs = [ball_segment(tmpl, b, i, warnings)
            for i, b in enumerate(balls, 1)]
    entries = []
    cells = []
    seg_nodes = []
    prev_end_pos = None
    for i, (start, end, shot) in enumerate(segs):
        s_idx = len(entries)
        entries.append(start)
        cells.append(serve_from_cell(tmpl, balls[i], shot)
                     if shot["kind"] == "serve" else node_cell(tmpl, start))
        if prev_end_pos == start and seg_nodes:
            # The previous ball ends exactly at this shared node.
            seg_nodes[i - 1][1] = s_idx
        if i + 1 < len(segs) and segs[i + 1][0] == end:
            e_idx = None  # shared with the next ball's start entry
        else:
            e_idx = len(entries)
            entries.append(end)
            cells.append(node_cell(tmpl, end))
        seg_nodes.append([s_idx, e_idx])
        prev_end_pos = end
    # Offset nodes so several nodes in one cell stay horizontally apart.
    offsets = compute_node_offsets(tmpl, cells, warnings)
    shifted = [(x + dx, y) for (x, y), dx in zip(entries, offsets)]
    net_y = tmpl.net_y
    label_data = []
    for i, ball in enumerate(balls, 1):
        s_idx, e_idx = seg_nodes[i - 1]
        shot = segs[i - 1][2]
        add_edge(root, f"rally-ball-{i}", ARROW_STYLE, shifted[s_idx], shifted[e_idx])
        below = shifted[s_idx][1] > net_y
        label_data.append((f"rally-ball-{i}-label",
                           ball_label(shot, ball, i, len(balls)),
                           shifted[s_idx], below))
    for cid, text, anchor, below in label_data:
        add_label(root, cid, text, anchor, below)
    tx, ty, tw, th = tmpl.table
    if spec.get("title"):
        add_vertex(root, "rally-title", spec["title"], TITLE_STYLE,
                   tx, title_y(ty, label_data), tw, 32)


def generate_per_ball(tmpl, spec, balls, warnings):
    root = tmpl.mxroot
    for c in list(root):
        if c.get("id") not in ("0", "1"):
            root.remove(c)
    tx, ty, tw, th = tmpl.table
    pitch = tw + 80
    label_top = None
    for i, ball in enumerate(balls, 1):
        dx = (i - 1) * pitch
        suffix = f"rally-t{i}-"
        emit_table(root, tmpl, dx, suffix)
        for j, target in enumerate(spec["targets"], 1):
            add_target(root, tmpl, f"rally-t{i}-target-{j}", target["cell"], dx=dx)
        start, end, shot = ball_segment(tmpl, ball, i, warnings)
        add_edge(root, f"rally-ball-{i}", ARROW_STYLE,
                 (start[0] + dx, start[1]), (end[0] + dx, end[1]))
        below = start[1] > tmpl.net_y
        add_label(root, f"rally-ball-{i}-label",
                  ball_label(shot, ball, i, len(balls)),
                  (start[0] + dx, start[1]), below)
        if not below:
            top = start[1] - 10 - label_length(ball_label(shot, ball, i, len(balls)))
            label_top = min(label_top, top) if label_top is not None else top
        caption = ball.get("caption") or f"Ball {i}"
        add_vertex(root, f"rally-caption-{i}", caption, CAPTION_STYLE,
                   tx + dx, ty + th + 15, tw, 30)
    if spec.get("title"):
        # Above the tables (y=0) and any top-half label sticking out.
        title_top_y = 0 if label_top is None else min(0, label_top - 45)
        add_vertex(root, "rally-title", spec["title"], TITLE_STYLE,
                   tx, title_top_y, pitch * (len(balls) - 1) + tw, 32)
    # Grow the page so all tables fit on it in the editor.
    tmpl.model.set("pageWidth", str(int(tx + pitch * (len(balls) - 1) + tw + 80)))
    tmpl.model.set("pageHeight", str(int(ty + th + 125)))


# ----------------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", required=True, help="rally spec file (YAML subset)")
    parser.add_argument("--out", required=True, help="output .drawio file")
    parser.add_argument("--template", default=str(DEFAULT_TEMPLATE),
                        help="table template .drawio file")
    args = parser.parse_args()

    warnings = []
    try:
        spec = validate_spec(parse_spec(args.spec), warnings)
        tmpl = load_template(args.template)
        balls = spec["balls"]
        if spec["layout"] == "per-ball":
            generate_per_ball(tmpl, spec, balls, warnings)
        else:
            generate_numbered(tmpl, spec, balls, warnings)
        diagram = tmpl.tree.find(".//diagram")
        if diagram is not None and spec.get("title"):
            diagram.set("name", spec["title"])
    except SpecError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpl.tree.write(str(out), encoding="utf-8", xml_declaration=False)

    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"{args.spec} -> {out} ({spec['layout']}, {len(balls)} ball(s), "
          f"{len(spec['targets'])} target zone(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
