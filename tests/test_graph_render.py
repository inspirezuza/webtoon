import json
from scripts.graph_render import render_graph, main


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
