import json
from scripts.lib.config import load_config
from scripts.new_series import create_series


def test_create_series_builds_tree(tmp_path):
    cfg = load_config("nope.json")
    sdir = create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    assert (sdir / "00_concept.md").exists()
    assert (sdir / "series_outline.md").exists()
    assert (sdir / "refs" / "characters").is_dir()
    assert (sdir / "locations").is_dir()
    rel = json.loads((sdir / "characters" / "relationships.json").read_text(encoding="utf-8"))
    assert rel == {"nodes": [], "edges": [], "history": []}
