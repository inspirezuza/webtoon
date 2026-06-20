from scripts.collect_prompts import collect_prompts


def test_collect_prompts_gathers_all(tmp_path):
    (tmp_path / "layouts3d").mkdir()
    (tmp_path / "backgrounds").mkdir()
    (tmp_path / "layouts3d" / "panel_001.prompt.md").write_text("3d blocking prompt", encoding="utf-8")
    (tmp_path / "backgrounds" / "library.prompt.md").write_text("library bg prompt", encoding="utf-8")
    out = collect_prompts(tmp_path)
    text = out.read_text(encoding="utf-8")
    assert out.name == "prompts.md"
    assert "panel_001" in text
    assert "3d blocking prompt" in text
    assert "library bg prompt" in text
    assert "## backgrounds" in text and "## layouts3d" in text
