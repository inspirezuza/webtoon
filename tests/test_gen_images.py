from pathlib import Path

import pytest

from scripts.gen_images import (
    prompt_text,
    out_png_for,
    find_prompts,
    parse_size,
    make_backend,
    _encode_prompt,
    _extract_gemini_image,
    run,
)


def test_encode_prompt_escapes_slash():
    # regression: "framing/flow" must not create extra URL path segments (Pollinations 404)
    enc = _encode_prompt("a study — framing/flow only")
    assert "/" not in enc
    assert "%2F" in enc


def test_prompt_text_drops_attach_refs(tmp_path):
    f = tmp_path / "p01.prompt.md"
    f.write_text(
        "a quiet hall, empty scene\n\nstyle: webtoon, clean line art\nattach refs: refs/locations/hall\n",
        encoding="utf-8",
    )
    txt = prompt_text(f)
    assert "a quiet hall" in txt
    assert "style: webtoon" in txt
    assert "attach refs" not in txt


def test_out_png_for_and_parse_size():
    assert out_png_for(Path("a/b/main-hall.prompt.md")).name == "main-hall.png"
    assert out_png_for(Path("a/b/p01.prompt.md")).name == "p01.png"
    assert parse_size("1024x1536") == (1024, 1536)


def test_find_prompts_by_subdir(tmp_path):
    (tmp_path / "backgrounds").mkdir()
    (tmp_path / "layouts3d").mkdir()
    (tmp_path / "backgrounds" / "hall.prompt.md").write_text("x", encoding="utf-8")
    (tmp_path / "layouts3d" / "p01.prompt.md").write_text("y", encoding="utf-8")
    (tmp_path / "ignore.prompt.md").write_text("z", encoding="utf-8")
    found = find_prompts(tmp_path, ["backgrounds", "layouts3d"])
    names = sorted(p.name for p in found)
    assert names == ["hall.prompt.md", "p01.prompt.md"]


def test_extract_gemini_image_handles_camel_and_snake():
    import base64

    raw = b"\x89PNG fake"
    b64 = base64.b64encode(raw).decode()
    camel = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": b64}}]}}]}
    snake = {"candidates": [{"content": {"parts": [{"inline_data": {"mime_type": "image/png", "data": b64}}]}}]}
    assert _extract_gemini_image(camel) == raw
    assert _extract_gemini_image(snake) == raw
    assert _extract_gemini_image({"candidates": []}) is None


def test_make_backend_gemini_requires_key():
    with pytest.raises(ValueError):
        make_backend("gemini", size=(1024, 1024), api_key=None)
    # pollinations needs no key
    assert callable(make_backend("pollinations", size=(1024, 1024)))


def test_run_dry_run_makes_no_calls(tmp_path):
    (tmp_path / "backgrounds").mkdir()
    (tmp_path / "backgrounds" / "hall.prompt.md").write_text("a hall", encoding="utf-8")

    def boom(_):
        raise AssertionError("generate must not be called during dry-run")

    res = run(tmp_path, generate=boom, subdirs=["backgrounds"], dry_run=True, sleep=0)
    assert res["planned"] == ["backgrounds/hall.png"]
    assert res["generated"] == []


def test_run_skips_existing_and_generates_missing(tmp_path):
    bg = tmp_path / "backgrounds"
    bg.mkdir()
    (bg / "done.prompt.md").write_text("x", encoding="utf-8")
    (bg / "done.png").write_bytes(b"already")
    (bg / "todo.prompt.md").write_text("y", encoding="utf-8")

    calls = []

    def fake_gen(prompt):
        calls.append(prompt)
        # minimal valid 1x1 PNG
        import base64
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )

    res = run(tmp_path, generate=fake_gen, subdirs=["backgrounds"], sleep=0)
    assert "backgrounds/done.png" in res["skipped"]
    assert "backgrounds/todo.png" in res["generated"]
    assert (bg / "todo.png").exists()
    assert len(calls) == 1
