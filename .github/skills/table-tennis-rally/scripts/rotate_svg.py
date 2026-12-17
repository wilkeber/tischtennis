#!/usr/bin/env python3
"""Rotate a draw.io exported SVG by 90 degrees clockwise for display.

Usage:
    python rotate_svg.py <file.svg> [<file2.svg> ...]

Wraps the SVG content in a rotation group and swaps width/height, so the
diagram (drawn portrait) is displayed landscape. The .drawio source stays
unrotated and editable. Idempotence is guarded by a data attribute.
"""

import re
import sys
from pathlib import Path

MARK = "data-rotated-90"


def rotate_svg(path):
    text = path.read_text(encoding="utf-8")
    root_m = re.search(r"<svg[^>]*>", text)
    if not root_m:
        raise SystemExit(f"{path}: not an SVG file")
    root = root_m.group(0)
    if MARK in root:
        return f"{path.name}: already rotated, skipped"
    w_m = re.search(r'width="(\d+(?:\.\d+)?)px"', root)
    h_m = re.search(r'height="(\d+(?:\.\d+)?)px"', root)
    if not (w_m and h_m):
        raise SystemExit(f"{path}: width/height not found")
    w = float(w_m.group(1))
    h = float(h_m.group(1))
    new_root = root.replace(w_m.group(0), f'width="{h:g}px"', 1)
    new_root = new_root.replace(h_m.group(0), f'height="{w:g}px"', 1)
    new_root = re.sub(r'viewBox="[^"]+"', f'viewBox="0 0 {h:g} {w:g}"', new_root)
    new_root = new_root[:-1] + f" {MARK}=\"1\">"
    body = text[root_m.end(): text.rfind("</svg>")]
    out = (text[:root_m.start()] + new_root
           + f'<g transform="translate({h:g},0) rotate(90)">'
           + body + "</g></svg>")
    path.write_text(out, encoding="utf-8")
    return f"{path.name}: rotated {w:g}x{h:g} -> {h:g}x{w:g}"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    for arg in sys.argv[1:]:
        path = Path(arg)
        if not path.exists():
            print(f"{path}: not found")
            continue
        print(rotate_svg(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
