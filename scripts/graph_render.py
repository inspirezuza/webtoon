import argparse
import json
import math
import sys
from pathlib import Path

NODE_R = 44
RING_GAP = 28
MARGIN = 40
BASE_R = 170


def _layout(nodes):
    """Return (positions, canvas_w, canvas_h). The ring radius grows with the
    node count so circles never overlap, no matter how large the cast."""
    n = len(nodes)
    if n <= 1:
        size = round(2 * (NODE_R + MARGIN), 1)
        c = size / 2
        pos = {nodes[0]: (round(c, 1), round(c, 1))} if n == 1 else {}
        return pos, size, size
    # chord between adjacent nodes = 2*r*sin(pi/n); require >= 2*NODE_R + RING_GAP
    min_r = (NODE_R + RING_GAP / 2) / math.sin(math.pi / n)
    r = max(BASE_R, min_r)
    size = round(2 * (r + NODE_R + MARGIN), 1)
    c = size / 2
    pos = {}
    for i, name in enumerate(nodes):
        angle = 2 * math.pi * i / n - math.pi / 2
        pos[name] = (round(c + r * math.cos(angle), 1), round(c + r * math.sin(angle), 1))
    return pos, size, size


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_graph(data):
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    pos, w, h = _layout(nodes)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for e in edges:
        a, b = pos.get(e.get("from")), pos.get(e.get("to"))
        if a and b:
            out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#5f5e5a" stroke-width="2"/>')
    for e in edges:
        a, b = pos.get(e.get("from")), pos.get(e.get("to"))
        label = e.get("type", "")
        if a and b and label:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            # generous per-char width so multi-byte (Thai/CJK) labels still fit
            lw = max(44, len(str(label)) * 8.5 + 16)
            out.append(f'<rect x="{mx - lw / 2:.1f}" y="{my - 11:.1f}" width="{lw:.1f}" height="22" rx="11" '
                       f'fill="#ffffff" stroke="#d3d1c7"/>')
            out.append(f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" '
                       f'font-family="sans-serif" font-size="12" fill="#2c2c2a">{_esc(label)}</text>')
    for name in nodes:
        x, y = pos[name]
        out.append(f'<circle cx="{x}" cy="{y}" r="{NODE_R}" fill="#e6f1fb" stroke="#0c447c" stroke-width="2"/>')
        out.append(f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-family="sans-serif" '
                   f'font-size="14" font-weight="bold" fill="#0c447c">{_esc(name)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description="Render relationships.json to SVG")
    p.add_argument("input")
    p.add_argument("-o", "--output", default=None)
    a = p.parse_args(argv)
    data = json.loads(Path(a.input).read_text(encoding="utf-8"))
    svg = render_graph(data)
    out = Path(a.output) if a.output else Path(a.input).with_suffix(".svg")
    out.write_text(svg, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(main(sys.argv[1:]))
