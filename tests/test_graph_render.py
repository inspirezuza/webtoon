import json
import math
from scripts.graph_render import render_graph, main, _layout, NODE_R


def test_render_graph_nodes_and_edges():
    data = {"nodes": ["mira", "ken"], "edges": [{"from": "mira", "to": "ken", "type": "rival"}]}
    svg = render_graph(data)
    assert svg.startswith("<svg")
    assert "</svg>" in svg
    assert ">mira<" in svg and ">ken<" in svg
    assert "rival" in svg
    assert svg.count("<circle") == 2
    assert svg.count("<line") == 1


def test_render_graph_empty():
    svg = render_graph({"nodes": [], "edges": []})
    assert "<svg" in svg
    assert "<circle" not in svg


def test_render_graph_escapes_amp():
    svg = render_graph({"nodes": ["a&b"], "edges": []})
    assert "a&amp;b" in svg


def test_main_writes_file(tmp_path):
    src = tmp_path / "relationships.json"
    src.write_text(json.dumps({"nodes": ["a"], "edges": []}), encoding="utf-8")
    out = main([str(src)])
    assert out.exists()
    assert out.suffix == ".svg"


def test_layout_scales_to_avoid_overlap_with_large_cast():
    nodes = [f"c{i}" for i in range(16)]
    pos, w, h = _layout(nodes)
    pts = list(pos.values())
    mind = min(
        math.dist(pts[i], pts[j])
        for i in range(len(pts))
        for j in range(i + 1, len(pts))
    )
    # no two node circles may overlap
    assert mind >= 2 * NODE_R
    # canvas must have grown beyond the old fixed 600x520
    assert w > 600 and h > 520


def test_render_graph_large_cast_has_all_circles():
    nodes = [f"c{i}" for i in range(16)]
    svg = render_graph({"nodes": nodes, "edges": []})
    assert svg.count("<circle") == 16
