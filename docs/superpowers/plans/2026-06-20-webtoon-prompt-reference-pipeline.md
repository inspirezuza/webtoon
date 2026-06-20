# Webtoon Prompt & Reference Pipeline — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Claude Code workflow that writes detailed English image-prompts + creative bibles for producing a multi-episode webtoon, plus Python tooling that assembles a storyboard PDF, contact sheets, and an SVG relationship graph — while the user generates images externally and draws/colors by hand.

**Architecture:** Claude follows two stage-gated runbook skills (`series-setup` run once, `episode` run per episode) that read/write a living `series/<slug>/` bible. Deterministic work lives in small, focused Python modules under `scripts/` (each one responsibility), driven by JSON/markdown artifacts. No image-generation API is called — scripts only assemble documents from prompts + user-generated images.

**Tech Stack:** Python 3.14, Pillow 12.2 (already installed), pytest. Markdown skills/runbooks. SVG generated as plain strings. PDF via Pillow multipage save.

**Spec:** `docs/superpowers/specs/2026-06-20-webtoon-workflow-design.md` (HTML companion `docs/webtoon-workflow-design.html`)

**Conventions used throughout:**
- All Python is a package under `scripts/`; run modules with `python -m scripts.<name>` (so absolute imports like `from scripts.lib.config import load_config` work).
- Run tests from repo root with `python -m pytest`.
- Prompt files are `<name>.prompt.md` (English). Narrative/dialogue/bibles are Thai.

---

## File Structure

```
webtoon/
├── CLAUDE.md                       # project guide for Claude
├── config.json                     # global config (language, sizes, style suffix, font)
├── pyproject.toml                  # pytest pythonpath config
├── .gitignore
├── scripts/
│   ├── __init__.py
│   ├── lib/
│   │   ├── __init__.py
│   │   ├── config.py               # load_config()
│   │   ├── paths.py                # ep_name(), series_dir(), episode_dir()
│   │   └── fonts.py                # thai_font_path(), load_font()
│   ├── new_series.py               # create_series()  + CLI
│   ├── new_episode.py              # create_episode() + CLI
│   ├── collect_prompts.py          # collect_prompts() + CLI
│   ├── graph_render.py             # render_graph() JSON→SVG + CLI
│   ├── sheet.py                    # make_contact_sheet() + CLI
│   ├── storyboard_pdf.py           # build_storyboard() + CLI
│   └── fetch_fonts.py              # best-effort Noto Sans Thai downloader + CLI
├── templates/                      # markdown skeletons for bible/episode files
├── assets/fonts/                   # Noto Sans Thai (downloaded; gitignored)
├── tests/
│   ├── test_config.py  test_paths.py  test_fonts.py
│   ├── test_new_series.py  test_new_episode.py  test_collect_prompts.py
│   ├── test_graph_render.py  test_sheet.py  test_storyboard_pdf.py
│   └── test_end_to_end.py
└── .claude/skills/
    ├── series-setup/SKILL.md
    └── episode/SKILL.md
```

---

## Task 1: Repo init, config, and config loader

**Files:**
- Create: `.gitignore`, `pyproject.toml`, `config.json`, `scripts/__init__.py`, `scripts/lib/__init__.py`, `scripts/lib/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Initialize git and base files**

Run:
```bash
cd /d/coding/clauding/webtoon && git init
```

Create `.gitignore`:
```gitignore
__pycache__/
*.pyc
.pytest_cache/
assets/fonts/*.ttf
series/*/episodes/*/output/
```

Create `pyproject.toml`:
```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

Create `config.json`:
```json
{
  "series_slug": "demo",
  "language": { "narrative": "th", "prompt": "en" },
  "image_defaults": { "panel": "1024x1536", "sheet": "1024x1024" },
  "style_suffix": "consistent webtoon art style, clean line art, soft cel shading",
  "fonts": { "thai": "assets/fonts/NotoSansThai-Regular.ttf" },
  "paths": { "series_root": "series" }
}
```

Create empty `scripts/__init__.py` and `scripts/lib/__init__.py` (0 bytes each).

- [ ] **Step 2: Write the failing test**

Create `tests/test_config.py`:
```python
import json
from scripts.lib.config import load_config, DEFAULTS


def test_load_config_returns_defaults_when_missing(tmp_path):
    cfg = load_config(tmp_path / "nope.json")
    assert cfg["language"]["prompt"] == "en"
    assert cfg["paths"]["series_root"] == "series"


def test_load_config_deep_merges_overrides(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"series_slug": "x", "language": {"prompt": "ja"}}), encoding="utf-8")
    cfg = load_config(p)
    assert cfg["series_slug"] == "x"
    assert cfg["language"]["prompt"] == "ja"
    assert cfg["language"]["narrative"] == DEFAULTS["language"]["narrative"]
```

- [ ] **Step 3: Run test to verify it fails**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.lib.config'`

- [ ] **Step 4: Write minimal implementation**

Create `scripts/lib/config.py`:
```python
import json
from pathlib import Path

DEFAULTS = {
    "series_slug": "demo",
    "language": {"narrative": "th", "prompt": "en"},
    "image_defaults": {"panel": "1024x1536", "sheet": "1024x1024"},
    "style_suffix": "",
    "fonts": {"thai": "assets/fonts/NotoSansThai-Regular.ttf"},
    "paths": {"series_root": "series"},
}


def _merge(base, override):
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path="config.json"):
    p = Path(path)
    data = {}
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
    return _merge(DEFAULTS, data)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/test_config.py -v`
Expected: PASS (2 passed)

- [ ] **Step 6: Commit**

```bash
git add .gitignore pyproject.toml config.json scripts/__init__.py scripts/lib/__init__.py scripts/lib/config.py tests/test_config.py
git commit -m "feat: project scaffold + config loader"
```

---

## Task 2: Path helpers

**Files:**
- Create: `scripts/lib/paths.py`
- Test: `tests/test_paths.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_paths.py`:
```python
from pathlib import Path
from scripts.lib.config import load_config
from scripts.lib.paths import ep_name, series_dir, episode_dir


def test_ep_name_zero_pads():
    assert ep_name(1) == "ep01"
    assert ep_name(12) == "ep12"


def test_series_and_episode_dir():
    cfg = load_config("nope.json")
    s = series_dir(cfg, "demo", root="root")
    assert s == Path("root") / "series" / "demo"
    e = episode_dir(cfg, 3, "demo", root="root")
    assert e == Path("root") / "series" / "demo" / "episodes" / "ep03"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_paths.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.lib.paths'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/lib/paths.py`:
```python
from pathlib import Path


def ep_name(n):
    return f"ep{int(n):02d}"


def series_dir(config, slug=None, root="."):
    slug = slug or config["series_slug"]
    return Path(root) / config["paths"]["series_root"] / slug


def episode_dir(config, ep, slug=None, root="."):
    return series_dir(config, slug, root) / "episodes" / ep_name(ep)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_paths.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/lib/paths.py tests/test_paths.py
git commit -m "feat: series/episode path helpers"
```

---

## Task 3: Thai font loader (tolerant)

**Files:**
- Create: `scripts/lib/fonts.py`
- Test: `tests/test_fonts.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_fonts.py`:
```python
from scripts.lib.config import load_config
from scripts.lib.fonts import thai_font_path, load_font


def test_thai_font_path_from_config():
    cfg = load_config("nope.json")
    assert str(thai_font_path(cfg)).endswith("NotoSansThai-Regular.ttf")


def test_load_font_falls_back_when_missing(tmp_path):
    cfg = load_config("nope.json")
    cfg["fonts"]["thai"] = str(tmp_path / "absent.ttf")
    font = load_font(cfg, 20)
    assert font is not None  # PIL default font when file absent
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fonts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.lib.fonts'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/lib/fonts.py`:
```python
from pathlib import Path
from PIL import ImageFont


def thai_font_path(config):
    return Path(config["fonts"]["thai"])


def load_font(config, size=24):
    p = thai_font_path(config)
    if p.exists():
        try:
            return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fonts.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/lib/fonts.py tests/test_fonts.py
git commit -m "feat: tolerant Thai font loader"
```

---

## Task 4: Markdown templates

**Files:**
- Create: `templates/concept.md`, `templates/world.md`, `templates/series_outline.md`, `templates/style.md`, `templates/continuity.md`, `templates/episodes.md`, `templates/character.md`, `templates/location.md`, `templates/story.md`, `templates/script.md`, `templates/panel.prompt.md`

- [ ] **Step 1: Create the template files**

Create `templates/concept.md`:
```markdown
# Series Concept

- Logline:
- แนว (genre):
- ธีม (themes):
- โทน (tone):
- กลุ่มเป้าหมาย (audience):
- โครงซีซัน / ปลายทาง (season arc & ending):
```

Create `templates/world.md`:
```markdown
# World & Lore Bible

## ฉากโลก (setting)
## กติกา / ระบบ (rules)
## ฝ่าย / องค์กร (factions)
## ไทม์ไลน์ (timeline)
```

Create `templates/series_outline.md`:
```markdown
# Series Story Outline

> โครงเรื่องทั้งซีรีส์แบบตอนต่อตอน (synopsis ย่อ). ขยายเป็นตอนเต็มใน episode loop.

## Arc รวม
## ปลายทาง (ending)

## ตอนต่อตอน
- ep01 —
- ep02 —
- ep03 —
```

Create `templates/style.md`:
```markdown
# Style & Mood Board

- เส้น (linework):
- สี / พาเลต (palette):
- โทน / แสง (lighting):
- อิทธิพล (influences):

## style_suffix (ต่อท้ายทุก prompt)
```
consistent webtoon art style, clean line art, soft cel shading
```
```

Create `templates/continuity.md`:
```markdown
# Continuity

> สถานะเนื้อเรื่องสะสม อัปเดตทุกจบตอน (B11).

## ไทม์ไลน์เหตุการณ์
## พล็อต threads ที่ยังเปิด
## พัฒนาการตัวละคร
```

Create `templates/episodes.md`:
```markdown
# Episodes Index

> รายการตอน + สถานะ (อ้าง series_outline.md สำหรับ synopsis เต็ม).
```

Create `templates/character.md`:
```markdown
# ตัวละคร: <name>

- รูปลักษณ์ (locked appearance):
- บุคลิก:
- เสียง / วิธีพูด:
- ปูมหลัง:
- เป้าหมาย:
- arc:

## prompt tokens (อังกฤษ — ต่อท้ายทุก prompt ที่มีตัวนี้)
```
```

Create `templates/location.md`:
```markdown
# สถานที่: <name>

## รายละเอียดล็อก (ไทย)

## canonical_prompt (อังกฤษ — ใช้ทุกครั้งที่ gen สถานที่นี้)
```
```

## ref_images
- 
```

Create `templates/story.md`:
```markdown
# <ep> — Story

> ขยายจาก entry ของตอนนี้ใน series_outline.md (ปรับตาม continuity).

## Synopsis
## Arc ของตอน
## Beat sheet
```

Create `templates/script.md`:
```markdown
# <ep> — Script (panel breakdown)

> รายละเอียดต่อ panel. แหล่งข้อมูลโครงสร้างอยู่ที่ panels.json

| panel | location | characters | camera | action | dialogue |
|-------|----------|-----------|--------|--------|----------|
```

Create `templates/panel.prompt.md`:
```markdown
<English image prompt here>

style: {{style_suffix}}
attach refs: <ref image filenames for your image tool>
```

- [ ] **Step 2: Verify the files exist**

Run:
```bash
ls templates/
```
Expected: all 11 `.md` files listed.

- [ ] **Step 3: Commit**

```bash
git add templates/
git commit -m "feat: markdown templates for bibles and episodes"
```

---

## Task 5: Series scaffolder

**Files:**
- Create: `scripts/new_series.py`
- Test: `tests/test_new_series.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_new_series.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_new_series.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.new_series'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/new_series.py`:
```python
import argparse
import json
import sys
from pathlib import Path

from scripts.lib.config import load_config
from scripts.lib.paths import series_dir

SUBDIRS = [
    "characters", "locations",
    "refs/style", "refs/characters", "refs/outfits", "refs/locations", "refs/props",
    "episodes",
]
TEMPLATE_MAP = {
    "concept.md": "00_concept.md",
    "world.md": "world.md",
    "series_outline.md": "series_outline.md",
    "style.md": "style.md",
    "continuity.md": "continuity.md",
    "episodes.md": "episodes.md",
}


def create_series(slug, root=".", config=None, templates_dir="templates"):
    config = config or load_config()
    sdir = series_dir(config, slug, root)
    sdir.mkdir(parents=True, exist_ok=True)
    for sub in SUBDIRS:
        (sdir / sub).mkdir(parents=True, exist_ok=True)
    td = Path(templates_dir)
    for tname, dest in TEMPLATE_MAP.items():
        src = td / tname
        content = src.read_text(encoding="utf-8") if src.exists() else f"# {dest}\n"
        (sdir / dest).write_text(content, encoding="utf-8")
    rel = sdir / "characters" / "relationships.json"
    rel.write_text(
        json.dumps({"nodes": [], "edges": [], "history": []}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return sdir


def main(argv=None):
    p = argparse.ArgumentParser(description="Scaffold a new webtoon series")
    p.add_argument("slug")
    p.add_argument("--root", default=".")
    a = p.parse_args(argv)
    print(create_series(a.slug, root=a.root))


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_new_series.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/new_series.py tests/test_new_series.py
git commit -m "feat: series scaffolder"
```

---

## Task 6: Episode scaffolder

**Files:**
- Create: `scripts/new_episode.py`
- Test: `tests/test_new_episode.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_new_episode.py`:
```python
from scripts.lib.config import load_config
from scripts.new_series import create_series
from scripts.new_episode import create_episode


def test_create_episode_builds_tree(tmp_path):
    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    edir = create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    assert edir.name == "ep01"
    assert (edir / "layouts3d").is_dir()
    assert (edir / "backgrounds").is_dir()
    assert (edir / "output" / "art").is_dir()
    assert (edir / "panels.json").read_text(encoding="utf-8").strip() == "[]"
    idx = (tmp_path / "series" / "demo" / "episodes.md").read_text(encoding="utf-8")
    assert "ep01" in idx
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_new_episode.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.new_episode'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/new_episode.py`:
```python
import argparse
import sys
from pathlib import Path

from scripts.lib.config import load_config
from scripts.lib.paths import series_dir, episode_dir, ep_name

EP_SUBDIRS = [
    "02_fishbone", "layouts3d", "backgrounds", "refs",
    "output/reference_pack", "output/art", "output/colored",
]


def create_episode(ep, slug=None, root=".", config=None, templates_dir="templates"):
    config = config or load_config()
    edir = episode_dir(config, ep, slug, root)
    edir.mkdir(parents=True, exist_ok=True)
    for sub in EP_SUBDIRS:
        (edir / sub).mkdir(parents=True, exist_ok=True)
    td = Path(templates_dir)

    def tmpl(name, default):
        src = td / name
        return src.read_text(encoding="utf-8") if src.exists() else default

    (edir / "01_story.md").write_text(tmpl("story.md", f"# {ep_name(ep)} story\n"), encoding="utf-8")
    (edir / "03_script.md").write_text(tmpl("script.md", f"# {ep_name(ep)} script\n"), encoding="utf-8")
    (edir / "panels.json").write_text("[]\n", encoding="utf-8")
    (edir / "prompts.md").write_text(f"# Prompts — {ep_name(ep)}\n", encoding="utf-8")

    idx = series_dir(config, slug, root) / "episodes.md"
    entry = f"- {ep_name(ep)} — (synopsis: see series_outline.md)\n"
    if idx.exists():
        idx.write_text(idx.read_text(encoding="utf-8") + entry, encoding="utf-8")
    return edir


def main(argv=None):
    p = argparse.ArgumentParser(description="Scaffold a new episode")
    p.add_argument("ep", type=int)
    p.add_argument("--slug", default=None)
    p.add_argument("--root", default=".")
    a = p.parse_args(argv)
    print(create_episode(a.ep, slug=a.slug, root=a.root))


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_new_episode.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/new_episode.py tests/test_new_episode.py
git commit -m "feat: episode scaffolder"
```

---

## Task 7: Prompt aggregator

**Files:**
- Create: `scripts/collect_prompts.py`
- Test: `tests/test_collect_prompts.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_collect_prompts.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_collect_prompts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.collect_prompts'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/collect_prompts.py`:
```python
import argparse
import sys
from pathlib import Path


def collect_prompts(episode_dir, out_name="prompts.md"):
    episode_dir = Path(episode_dir)
    files = sorted(episode_dir.rglob("*.prompt.md"))
    lines = [f"# Prompts — {episode_dir.name}", ""]
    current = None
    for f in files:
        group = f.parent.relative_to(episode_dir).as_posix() or "."
        if group != current:
            lines += [f"## {group}", ""]
            current = group
        lines += [f"### {f.stem}", "", "```", f.read_text(encoding="utf-8").strip(), "```", ""]
    out = episode_dir / out_name
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Aggregate *.prompt.md into prompts.md")
    p.add_argument("episode_dir")
    a = p.parse_args(argv)
    print(collect_prompts(a.episode_dir))


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_collect_prompts.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/collect_prompts.py tests/test_collect_prompts.py
git commit -m "feat: prompt aggregator"
```

---

## Task 8: Relationship graph renderer (JSON → SVG)

**Files:**
- Create: `scripts/graph_render.py`
- Test: `tests/test_graph_render.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_graph_render.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_graph_render.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.graph_render'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/graph_render.py`:
```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_graph_render.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/graph_render.py tests/test_graph_render.py
git commit -m "feat: relationship graph JSON to SVG renderer"
```

---

## Task 9: Contact sheet builder

**Files:**
- Create: `scripts/sheet.py`
- Test: `tests/test_sheet.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_sheet.py`:
```python
from PIL import Image
from scripts.sheet import make_contact_sheet


def _img(path, size=(200, 300), color=(120, 120, 200)):
    Image.new("RGB", size, color).save(path)


def test_contact_sheet_dimensions(tmp_path):
    a = tmp_path / "a.png"; b = tmp_path / "b.png"
    _img(a); _img(b)
    out = tmp_path / "sheet.png"
    make_contact_sheet([a, b], out, cols=3, thumb=(320, 480), pad=16)
    assert out.exists()
    sheet = Image.open(out)
    assert sheet.size == (3 * 320 + 4 * 16, 1 * 480 + 2 * 16)


def test_contact_sheet_missing_image_uses_placeholder(tmp_path):
    out = tmp_path / "sheet.png"
    make_contact_sheet([tmp_path / "nope.png"], out, cols=1, thumb=(100, 100), pad=10)
    assert out.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_sheet.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.sheet'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/sheet.py`:
```python
import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def make_contact_sheet(image_paths, out_path, cols=3, thumb=(320, 480), pad=16, bg="white"):
    paths = list(image_paths)
    n = len(paths)
    cols = max(1, cols)
    rows = max(1, math.ceil(max(n, 1) / cols))
    tw, th = thumb
    W = cols * tw + (cols + 1) * pad
    H = rows * th + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), bg)
    for i, p in enumerate(paths):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad)
        try:
            im = Image.open(p).convert("RGB")
            im.thumbnail((tw, th))
            sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        except Exception:
            ph = Image.new("RGB", (tw, th), (230, 230, 230))
            ImageDraw.Draw(ph).rectangle([0, 0, tw - 1, th - 1], outline=(180, 180, 180))
            sheet.paste(ph, (x, y))
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Build a contact sheet from images")
    p.add_argument("output")
    p.add_argument("images", nargs="+")
    p.add_argument("--cols", type=int, default=3)
    a = p.parse_args(argv)
    print(make_contact_sheet(a.images, a.output, cols=a.cols))


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_sheet.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/sheet.py tests/test_sheet.py
git commit -m "feat: contact sheet builder"
```

---

## Task 10: Storyboard PDF builder

`panels.json` schema (the structured per-episode manifest Claude writes in B3; storyboard reads it):

```json
[
  {
    "id": "panel_001",
    "location": "uni_library",
    "characters": ["mira"],
    "camera": "wide",
    "action": "มิระเดินเข้าห้องสมุด",
    "dialogue": [{"speaker": "mira", "text": "เงียบจัง..."}],
    "layout3d": "layouts3d/panel_001.png",
    "background": "backgrounds/uni_library.png",
    "refs": ["refs/characters/mira_turnaround.png"]
  }
]
```

**Files:**
- Create: `scripts/storyboard_pdf.py`
- Test: `tests/test_storyboard_pdf.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_storyboard_pdf.py`:
```python
import json
from PIL import Image
from scripts.lib.config import load_config
from scripts.storyboard_pdf import build_storyboard


def test_build_storyboard_creates_pdf(tmp_path):
    edir = tmp_path / "ep01"
    (edir / "layouts3d").mkdir(parents=True)
    (edir / "backgrounds").mkdir(parents=True)
    Image.new("RGB", (400, 600), (180, 180, 220)).save(edir / "layouts3d" / "panel_001.png")
    Image.new("RGB", (400, 600), (200, 220, 180)).save(edir / "backgrounds" / "bg.png")
    panels = [{
        "id": "panel_001", "location": "lib", "camera": "wide",
        "action": "walks in", "dialogue": [{"speaker": "mira", "text": "hi"}],
        "layout3d": "layouts3d/panel_001.png", "background": "backgrounds/bg.png",
        "refs": ["refs/x.png"],
    }]
    (edir / "panels.json").write_text(json.dumps(panels), encoding="utf-8")
    out = build_storyboard(edir, config=load_config("nope.json"))
    assert out.exists()
    assert out.stat().st_size > 0


def test_build_storyboard_handles_empty_panels(tmp_path):
    edir = tmp_path / "ep02"
    edir.mkdir()
    (edir / "panels.json").write_text("[]", encoding="utf-8")
    out = build_storyboard(edir, config=load_config("nope.json"))
    assert out.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_storyboard_pdf.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.storyboard_pdf'`

- [ ] **Step 3: Write minimal implementation**

Create `scripts/storyboard_pdf.py`:
```python
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.lib.config import load_config
from scripts.lib.fonts import load_font

PAGE = (1240, 1754)


def _thumb(path, box):
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        im = Image.new("RGB", box, (230, 230, 230))
    im.thumbnail(box)
    return im


def build_storyboard(episode_dir, config=None, out_path=None):
    episode_dir = Path(episode_dir)
    config = config or load_config()
    panels = json.loads((episode_dir / "panels.json").read_text(encoding="utf-8"))
    title_font = load_font(config, 34)
    body_font = load_font(config, 26)
    pages = []
    for panel in panels:
        page = Image.new("RGB", PAGE, "white")
        d = ImageDraw.Draw(page)
        y = 40
        head = f"{panel.get('id', '')}  [{panel.get('location', '')}]  {panel.get('camera', '')}"
        d.text((40, y), head, font=title_font, fill="black")
        y += 70
        if panel.get("layout3d"):
            page.paste(_thumb(episode_dir / panel["layout3d"], (560, 800)), (40, y))
        if panel.get("background"):
            page.paste(_thumb(episode_dir / panel["background"], (560, 800)), (640, y))
        y += 820
        if panel.get("action"):
            d.text((40, y), str(panel["action"]), font=body_font, fill="black")
            y += 48
        for line in panel.get("dialogue", []):
            d.text((40, y), f"{line.get('speaker', '')}: {line.get('text', '')}", font=body_font, fill="black")
            y += 44
        refs = ", ".join(panel.get("refs", []))
        if refs:
            d.text((40, y), f"refs: {refs}", font=body_font, fill=(90, 90, 90))
        pages.append(page)
    if not pages:
        pages = [Image.new("RGB", PAGE, "white")]
    out = Path(out_path) if out_path else episode_dir / "output" / "storyboard.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(out, save_all=True, append_images=pages[1:], format="PDF")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Build storyboard PDF from panels.json + images")
    p.add_argument("episode_dir")
    p.add_argument("-o", "--output", default=None)
    a = p.parse_args(argv)
    print(build_storyboard(a.episode_dir, out_path=a.output))


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_storyboard_pdf.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scripts/storyboard_pdf.py tests/test_storyboard_pdf.py
git commit -m "feat: storyboard PDF builder"
```

---

## Task 11: Font fetcher (best-effort) + manual fallback

**Files:**
- Create: `scripts/fetch_fonts.py`

- [ ] **Step 1: Write the implementation**

Create `scripts/fetch_fonts.py`:
```python
import argparse
import sys
import urllib.request
from pathlib import Path

FONT_URL = (
    "https://github.com/google/fonts/raw/main/ofl/notosansthai/"
    "NotoSansThai%5Bwdth%2Cwght%5D.ttf"
)
DEST = Path("assets/fonts/NotoSansThai-Regular.ttf")


def fetch(url=FONT_URL, dest=DEST):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"downloaded {dest}")
        return dest
    except Exception as exc:  # offline / blocked
        print(f"could not download font ({exc}).")
        print(f"manual: download Noto Sans Thai and save to {dest}")
        return None


def main(argv=None):
    p = argparse.ArgumentParser(description="Download Noto Sans Thai (best effort)")
    p.add_argument("--url", default=FONT_URL)
    p.add_argument("--dest", default=str(DEST))
    a = p.parse_args(argv)
    fetch(a.url, a.dest)


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 2: Run it (best-effort; non-blocking)**

Run: `python -m scripts.fetch_fonts`
Expected: either `downloaded assets/fonts/NotoSansThai-Regular.ttf`, or a "could not download" message with manual instructions. Either outcome is acceptable — the storyboard/sheet code falls back to PIL's default font (Task 3).

- [ ] **Step 3: Commit**

```bash
git add scripts/fetch_fonts.py
git commit -m "feat: best-effort Thai font fetcher"
```

---

## Task 12: `series-setup` skill (runbook)

**Files:**
- Create: `.claude/skills/series-setup/SKILL.md`

- [ ] **Step 1: Write the skill**

Create `.claude/skills/series-setup/SKILL.md`:
```markdown
---
name: series-setup
description: Run ONCE per webtoon series. Stage-gated setup that builds the series bible (concept, world, full story outline, character profiles + relationship graph, location bible with locked canonical prompts, style, cast reference-sheet prompts). Claude writes English image prompts; the user generates images externally.
---

# Series Setup

Run once to establish a new series. Work stage by stage. **After every stage, STOP and ask the user to review/approve before continuing.** If they request changes, revise that stage and re-ask.

## 0. Scaffold

Ask the user for a `slug` (e.g. `campus-rain`). Then run:

`python -m scripts.new_series <slug>`

This creates `series/<slug>/` from `templates/`. All later files live there.

## Stages (each ends with an approval gate)

- **A0 Series concept** → `series/<slug>/00_concept.md` — expand the user's seed deeply: logline, genre, themes, tone, audience, season arc & ending. 🔍
- **A1 World & lore bible** → `world.md` — setting, rules, factions, timeline. 🔍
- **A2 Series story outline** → `series_outline.md` — the WHOLE series episode-by-episode (short synopsis each) + overall arc + ending. This is the source every episode expands. 🔍
- **A3 Character profiles + relationship graph** → `characters/<char>.md` (one file per character: appearance/personality/voice/backstory/goal/arc + English prompt tokens) and `characters/relationships.json` (nodes/edges/history). Then run `python -m scripts.graph_render series/<slug>/characters/relationships.json` to produce `relationships.svg`. 🔍
- **A4 Location bible + canonical prompts** → `locations/<place>.md` for each key place: Thai locked details + an English `canonical_prompt`. Tell the user to generate a reference image per location and drop it in `refs/locations/`. 🔍 (lock locations)
- **A5 Style & mood board** → fill `style.md` including a fixed `style_suffix`. Write an English style prompt; user generates a sample. 🔍 (lock style)
- **A6 Cast reference sheets** → write `<char>.turnaround.prompt.md` and `<char>.expressions.prompt.md` (English) under `refs/characters/`. Have the user generate ONE character first, approve, then the rest. 🔍 (lock character look)
- **A7 Recurring outfits / props** → write prompt files under `refs/outfits/` and `refs/props/`; user generates. 🔍

## Rules

- Image prompts are **English**; everything narrative (story, dialogue, bibles) is **Thai**.
- Always append the series `style_suffix` to every image prompt.
- Never call an image API. Output prompts as `<name>.prompt.md` for the user to copy into their own image tool.

## Done

When A0–A7 are approved, the series bible is ready. Tell the user to run the `episode` skill to produce episodes.
```

- [ ] **Step 2: Verify the skill file**

Run:
```bash
grep -c "A2 Series story outline" .claude/skills/series-setup/SKILL.md
```
Expected: `1`

- [ ] **Step 3: Commit**

```bash
git add .claude/skills/series-setup/SKILL.md
git commit -m "feat: series-setup runbook skill"
```

---

## Task 13: `episode` skill (runbook loop)

**Files:**
- Create: `.claude/skills/episode/SKILL.md`

- [ ] **Step 1: Write the skill**

Create `.claude/skills/episode/SKILL.md`:
```markdown
---
name: episode
description: Run per episode of a webtoon series (the repeatable loop). Reads the series bible + continuity, then produces one episode's story, panel breakdown, and English prompts for fishbone storyboard, 3D blocking, backgrounds, and clothing/object refs; assembles a storyboard PDF for the user to draw and color by hand; then updates profiles, relationship graph, and continuity.
---

# Episode Loop

Produce one episode. Requires a series created by the `series-setup` skill. Work stage by stage; **STOP for review/approval after each stage.**

## 0. Scaffold

Ask which episode number `N` (and `slug` if multiple series). Run:

`python -m scripts.new_episode N --slug <slug>`

Creates `series/<slug>/episodes/epNN/` with `01_story.md`, `03_script.md`, `panels.json` (`[]`), and asset folders.

## Stages

- **B0 Load & plan** — read `continuity.md`, `characters/relationships.json`, `series_outline.md`, relevant `locations/*.md`. Summarize where the story stands and the plan for this episode. 🔍
- **B1 Story & plot** → `01_story.md` — expand this episode's entry from `series_outline.md` into a full synopsis + arc (adjust for continuity). 🔍
- **B2 Fishbone storyboard (ก้างปลา)** — write a rough beat→panel list with rough dialogue, and one rough-sketch English prompt per panel under `02_fishbone/<panel>.prompt.md` (loose, gestural — "rough pencil thumbnail storyboard sketch"). User generates/sketches. Lock composition & flow. 🔍
- **B3 Panel breakdown** → fill `03_script.md` AND write the structured `panels.json` (array of `{id, location, characters, camera, action, dialogue:[{speaker,text}], layout3d, background, refs}`). 🔍
- **B4 New assets** — for any new character/outfit/location this episode, write prompt files + update the relevant bible (`locations/<place>.md` gets a canonical_prompt). User generates. 🔍
- **B5 โครงร่าง 3D** — per panel write `layouts3d/<panel>.prompt.md`: blue/grayscale 3D-style figure blocking posed in the scene at the right perspective (a draw-over layer). Have the user generate a sample first, approve, then the rest. Reference each panel's `layout3d` path in `panels.json`. 🔍
- **B6 Backgrounds** — per scene write `backgrounds/<scene>.prompt.md` reusing the location's `canonical_prompt`. User generates; set each panel's `background` path. 🔍
- **B7 Clothing / object refs** — write prompt files under `refs/` for this episode's items. User generates. 🔍
- **B8 Assemble** — run:
  - `python -m scripts.collect_prompts series/<slug>/episodes/epNN`
  - `python -m scripts.storyboard_pdf series/<slug>/episodes/epNN`
  - `python -m scripts.graph_render series/<slug>/characters/relationships.json -o series/<slug>/episodes/epNN/relationships.svg`
  Output lands in `epNN/output/` + `epNN/prompts.md`.
- **B9 Draw (user)** — the user draws line/characters over the 3D blocking + backgrounds → `output/art/`.
- **B10 Color (user)** — the user colors → `output/colored/`.
- **B11 Update** — write back changes to `characters/<char>.md`, `characters/relationships.json` (then re-run `graph_render`), `continuity.md`, and `episodes.md`. The series bible has grown; the next episode loops back to B0.

## Rules

- Image prompts **English** + always append the series `style_suffix`; narrative/dialogue **Thai**.
- Never call an image API — prompts only; the user generates images.
- For consistency, every prompt should note which reference images the user should attach in their own tool.
```

- [ ] **Step 2: Verify the skill file**

Run:
```bash
grep -c "B11 Update" .claude/skills/episode/SKILL.md
```
Expected: `1`

- [ ] **Step 3: Commit**

```bash
git add .claude/skills/episode/SKILL.md
git commit -m "feat: episode loop runbook skill"
```

---

## Task 14: Project CLAUDE.md

**Files:**
- Create: `CLAUDE.md`

- [ ] **Step 1: Write the guide**

Create `CLAUDE.md`:
```markdown
# Webtoon Prompt & Reference Pipeline

This project helps create a multi-episode webtoon. Claude writes the story and **English image prompts**; the user generates images with their own AI tool and draws/colors by hand. **No image API is ever called.**

## How to use

- New series (run once): invoke the `series-setup` skill (stages A0–A7).
- Each episode (repeat): invoke the `episode` skill (stages B0–B11).

## Conventions

- Image prompts: **English**, saved as `<name>.prompt.md`, always end with the series `style_suffix`.
- Story / dialogue / bibles: **Thai**.
- Series data lives in `series/<slug>/`; it is a living bible updated every episode (profiles, `relationships.json`, `continuity.md`).
- Structured per-episode panel data is `panels.json`; `03_script.md` is its human-readable twin.

## Scripts (run from repo root)

- `python -m scripts.new_series <slug>` — scaffold a series
- `python -m scripts.new_episode <N> --slug <slug>` — scaffold an episode
- `python -m scripts.graph_render <relationships.json> [-o out.svg]` — relationship graph → SVG
- `python -m scripts.collect_prompts <episode_dir>` — gather `*.prompt.md` → `prompts.md`
- `python -m scripts.sheet <out.png> <img...> [--cols N]` — contact sheet
- `python -m scripts.storyboard_pdf <episode_dir>` — build `output/storyboard.pdf`
- `python -m scripts.fetch_fonts` — best-effort download of Noto Sans Thai (for PDF)

## Tests

`python -m pytest`
```

- [ ] **Step 2: Verify**

Run:
```bash
grep -c "No image API is ever called" CLAUDE.md
```
Expected: `1`

- [ ] **Step 3: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: project CLAUDE.md guide"
```

---

## Task 15: End-to-end smoke test

**Files:**
- Test: `tests/test_end_to_end.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_end_to_end.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails (then passes)**

Run: `python -m pytest tests/test_end_to_end.py -v`
Expected: PASS (all modules already exist from prior tasks). If anything fails, fix the offending module before continuing.

- [ ] **Step 3: Run the full suite**

Run: `python -m pytest -v`
Expected: all tests pass.

- [ ] **Step 4: Commit**

```bash
git add tests/test_end_to_end.py
git commit -m "test: end-to-end pipeline smoke test"
```

---

## Self-Review notes (for the implementer)

- **Spec coverage:** two workflows → Tasks 12–13 skills; living profiles + relationship graph SVG → Tasks 8, 12 (A3), 13 (B11); location canonical prompts → templates (Task 4) + skill A4; production flow fishbone→3D→bg→refs→draw→color → skill B2–B10; storyboard PDF / contact sheet / graph SVG scripts → Tasks 8–10; no-API / English-prompt rule → CLAUDE.md + both skills; scaffolding & file conventions → Tasks 5–7; config/font → Tasks 1, 3, 11.
- **Open items deferred to implementation** (from spec §12): exact storyboard page layout (implemented simply in Task 10 — refine later), SVG layout library (plain-string circular layout chosen), bible file schema (markdown templates chosen — Task 4), git init (done in Task 1).
- All script entry points are `python -m scripts.<name>`; names are consistent across tasks (`create_series`, `create_episode`, `render_graph`, `collect_prompts`, `make_contact_sheet`, `build_storyboard`, `load_config`, `load_font`, `ep_name`, `series_dir`, `episode_dir`).
```
