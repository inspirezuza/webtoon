import json
from PIL import Image
from scripts.lib.config import load_config
from scripts.new_series import create_series
from scripts.new_episode import create_episode
from scripts.graph_render import main as graph_main
from scripts.collect_prompts import collect_prompts
from scripts.sheet import make_contact_sheet
from scripts.storyboard_pdf import build_storyboard


def test_full_pipeline(tmp_path):
    cfg = load_config("nope.json")
    no_tmpl = tmp_path / "no_templates"

    sdir = create_series("demo", root=tmp_path, config=cfg, templates_dir=no_tmpl)
    edir = create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=no_tmpl)

    rel = sdir / "characters" / "relationships.json"
    rel.write_text(json.dumps({
        "nodes": ["mira", "ken"],
        "edges": [{"from": "mira", "to": "ken", "type": "rival"}],
        "history": [],
    }), encoding="utf-8")
    svg = graph_main([str(rel)])
    assert svg.exists()
    assert "mira" in svg.read_text(encoding="utf-8")

    (edir / "layouts3d" / "panel_001.prompt.md").write_text("3d blocking, blue figures", encoding="utf-8")
    img = edir / "layouts3d" / "panel_001.png"
    Image.new("RGB", (400, 600), (150, 150, 210)).save(img)

    (edir / "panels.json").write_text(json.dumps([{
        "id": "panel_001", "location": "lib", "camera": "wide",
        "action": "เดินเข้า", "dialogue": [{"speaker": "mira", "text": "เงียบจัง"}],
        "layout3d": "layouts3d/panel_001.png", "refs": [],
    }]), encoding="utf-8")

    prompts = collect_prompts(edir)
    assert "panel_001" in prompts.read_text(encoding="utf-8")

    sheet = make_contact_sheet([img], edir / "output" / "reference_pack" / "sheet.png", cols=2)
    assert sheet.exists()

    pdf = build_storyboard(edir, config=cfg)
    assert pdf.exists() and pdf.stat().st_size > 0
