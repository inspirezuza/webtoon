from scripts.lib.config import load_config
from scripts.new_series import create_series
from scripts.new_episode import create_episode
from scripts.review_html import (
    md_to_html,
    build_series_review,
    build_episode_review,
    _char_display_name,
    _name_hue,
)


def test_char_display_name_strips_prefix_and_nickname():
    md = '# ตัวละคร: แซฟเฟียร์ แวร์ลีน (Sapphire) — ชื่อเล่น "แซฟ"\n\nบทบาท: นางเอก\n'
    assert _char_display_name(md, "sapphire") == "แซฟเฟียร์ แวร์ลีน"


def test_name_hue_is_stable_and_in_range():
    assert _name_hue("แซฟ") == _name_hue("แซฟ")
    assert 0 <= _name_hue("anything") < 360


def test_md_to_html_handles_core_blocks():
    md = (
        "# Title\n\n"
        "Some **bold** and `code` and a [link](world.md).\n\n"
        "- one\n- two\n\n"
        "| a | b |\n|---|---|\n| 1 | 2 |\n\n"
        "> a quote\n\n"
        "```\nraw <stuff> & ok\n```\n"
    )
    out = md_to_html(md)
    assert "<h1>Title</h1>" in out
    assert "<strong>bold</strong>" in out
    assert "<code>code</code>" in out
    assert '<a href="world.md">link</a>' in out
    assert "<li>one</li>" in out and "<li>two</li>" in out
    assert "<table>" in out and "<th>a</th>" in out and "<td>1</td>" in out
    assert "<blockquote>" in out
    # code fence content is escaped and not treated as markup
    assert "raw &lt;stuff&gt; &amp; ok" in out
    assert "```" not in out


def test_build_series_review_is_self_contained(tmp_path):
    cfg = load_config("nope.json")
    sdir = create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    (sdir / "00_concept.md").write_text("# Concept\n\nไอเดีย **เด็ด**\n", encoding="utf-8")
    (sdir / "characters" / "hero.md").write_text("# ฮีโร่\n\n- กล้าหาญ\n", encoding="utf-8")
    (sdir / "locations" / "town.md").write_text("# เมือง\n", encoding="utf-8")

    out = build_series_review("demo", root=tmp_path, config=cfg)
    assert out.exists() and out.name == "review.html"
    doc = out.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in doc
    assert 'charset="utf-8"' in doc
    # no external assets referenced
    assert "http://" not in doc and "https://" not in doc
    # content + nav present
    assert "ไอเดีย" in doc and "<strong>เด็ด</strong>" in doc
    assert "ฮีโร่" in doc and "เมือง" in doc
    assert 'href="#sec-0"' in doc
    # back-to-dashboard button (relative, works on Pages + local)
    assert "แดชบอร์ด" in doc and "../../index.html" in doc
    # cast overview grid links to each character section by stable anchor
    assert "ทำเนียบตัวละคร" in doc
    assert "class='castgrid'" in doc
    assert 'id="char-hero"' in doc and "href='#char-hero'" in doc


def test_build_episode_review(tmp_path):
    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    out = build_episode_review(1, slug="demo", root=tmp_path, config=cfg)
    assert out.exists()
    assert out.parent.name == "output"
    assert "<!DOCTYPE html>" in out.read_text(encoding="utf-8")


def test_episode_review_embeds_images_as_data_uri(tmp_path):
    import json
    from PIL import Image

    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    edir = tmp_path / "series" / "demo" / "episodes" / "ep01"
    (edir / "backgrounds").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (8, 8), (10, 20, 30)).save(edir / "backgrounds" / "hall.png")
    (edir / "panels.json").write_text(
        json.dumps([{"id": "p01", "camera": "wide", "action": "x",
                     "background": "backgrounds/hall.png", "dialogue": []}]),
        encoding="utf-8",
    )
    out = build_episode_review(1, slug="demo", root=tmp_path, config=cfg)
    doc = out.read_text(encoding="utf-8")
    # image is inlined (self-contained), not a relative path
    assert "data:image/jpeg;base64," in doc
    assert "../backgrounds/hall.png" not in doc
    assert "สตอรีบอร์ด" in doc


def test_episode_review_cast_chips_and_nav(tmp_path):
    import json

    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    edir = tmp_path / "series" / "demo" / "episodes" / "ep01"
    (edir / "panels.json").write_text(
        json.dumps([{"id": "p01", "camera": "wide", "action": "x",
                     "characters": ["แซฟ", "นิล"],
                     "dialogue": [{"speaker": "แซฟ", "text": "สวัสดี"}]}]),
        encoding="utf-8",
    )
    out = build_episode_review(1, slug="demo", root=tmp_path, config=cfg)
    doc = out.read_text(encoding="utf-8")
    # episode cast chip row + colored dialogue speaker chip
    assert "ตัวละครในตอนนี้" in doc
    assert "class='castrow'" in doc and "class='chip'" in doc
    assert "class='who'" in doc and "--h:" in doc
    # back to dashboard (5 levels up) + bible link
    assert "../../../../../index.html" in doc
    assert "ไบเบิล" in doc
    # print action present
    assert 'data-print="1"' in doc
