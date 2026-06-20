import argparse
import json
import math
import sys
from pathlib import Path

CANVAS_W, CANVAS_H = 600, 520
CX, CY, R = 300, 250, 170
NODE_R = 44


def _node_positions(nodes):
    pos = {}
    n = len(nodes)
    if n == 0:
        return pos
    if n == 1:
        pos[nodes[0]] = (CX, CY)
        return pos
    for i, name in enumerate(nodes):
        angle = 2 * math.pi * i / n - math.pi / 2
        pos[name] = (round(CX + R * math.cos(angle), 1), round(CY + R * math.sin(angle), 1))
    return pos


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_graph(data):
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    pos = _node_positions(nodes)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_H}" '
        f'viewBox="0 0 {CANVAS_W} {CANVAS_H}" role="img">',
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
            w = len(str(label)) * 7 + 14
            out.append(f'<rect x="{mx - w / 2:.1f}" y="{my - 11:.1f}" width="{w:.1f}" height="22" rx="11" '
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
