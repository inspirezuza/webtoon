"""Render series/episode markdown into a single self-contained HTML review file.

Every deliverable the user reviews should be viewable as one clickable .html
file (no server, no external assets). This module gathers the relevant markdown
(plus the relationship SVG) and renders a styled page with a sidebar table of
contents.

Usage:
    python -m scripts.review_html series <slug>
    python -m scripts.review_html episode <N> --slug <slug>

Output:
    series   -> series/<slug>/review.html
    episode  -> series/<slug>/episodes/epNN/output/review.html
"""

import argparse
import base64
import html as _html
import json
import re
import sys
from io import BytesIO
from pathlib import Path

from scripts.lib.config import load_config
from scripts.lib.paths import series_dir, episode_dir, ep_name


# --------------------------------------------------------------------------- #
# Minimal, dependency-free Markdown -> HTML (handles the subset this repo uses)
# --------------------------------------------------------------------------- #
_CODE_RE = re.compile(r"`([^`]+)`")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def _inline(text):
    text = _html.escape(text, quote=False)
    text = _CODE_RE.sub(r"<code>\1</code>", text)
    text = _BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = _LINK_RE.sub(r'<a href="\2">\1</a>', text)
    return text


def _is_table_sep(line):
    s = line.strip()
    return bool(s) and set(s) <= set("|:- ") and "-" in s


def md_to_html(text):
    """Render a markdown string into an HTML fragment."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    i, n = 0, len(lines)
    para = []

    def flush_para():
        if para:
            out.append("<p>" + "<br>".join(_inline(x) for x in para) + "</p>")
            para.clear()

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # fenced code block
        if stripped.startswith("```"):
            flush_para()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # skip closing fence
            out.append("<pre><code>" + _html.escape("\n".join(buf), quote=False) + "</code></pre>")
            continue

        # blank line
        if not stripped:
            flush_para()
            i += 1
            continue

        # horizontal rule
        if stripped == "---":
            flush_para()
            out.append("<hr>")
            i += 1
            continue

        # heading
        m = re.match(r"(#{1,6})\s+(.*)$", stripped)
        if m:
            flush_para()
            level = len(m.group(1))
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
            i += 1
            continue

        # table: header row followed by separator row
        if stripped.startswith("|") and i + 1 < n and _is_table_sep(lines[i + 1]):
            flush_para()

            def cells(row):
                row = row.strip().strip("|")
                return [c.strip() for c in row.split("|")]

            header = cells(lines[i])
            i += 2  # skip header + separator
            body = []
            while i < n and lines[i].strip().startswith("|"):
                body.append(cells(lines[i]))
                i += 1
            thead = "".join(f"<th>{_inline(c)}</th>" for c in header)
            rows = []
            for r in body:
                tds = "".join(f"<td>{_inline(c)}</td>" for c in r)
                rows.append(f"<tr>{tds}</tr>")
            out.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{''.join(rows)}</tbody></table>")
            continue

        # blockquote
        if stripped.startswith(">"):
            flush_para()
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(_inline(lines[i].strip()[1:].strip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(buf) + "</blockquote>")
            continue

        # list (- or *), with one level of nesting via indentation
        if re.match(r"[-*]\s+", stripped):
            flush_para()
            out.append("<ul>")
            depth = 0
            while i < n and re.match(r"[-*]\s+", lines[i].strip()):
                indent = len(lines[i]) - len(lines[i].lstrip(" "))
                want = 1 if indent >= 2 else 0
                while depth < want:
                    out.append("<ul>")
                    depth += 1
                while depth > want:
                    out.append("</ul>")
                    depth -= 1
                item = re.sub(r"^[-*]\s+", "", lines[i].strip())
                out.append(f"<li>{_inline(item)}</li>")
                i += 1
            while depth > 0:
                out.append("</ul>")
                depth -= 1
            out.append("</ul>")
            continue

        # default: paragraph text
        para.append(stripped)
        i += 1

    flush_para()
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# Page assembly
# --------------------------------------------------------------------------- #
_PAGE = """<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ --bg:#0f1226; --panel:#171a33; --ink:#1d2230; --fg:#e9ecf5; --muted:#9aa3c0;
  --accent:#4a7dff; --accent2:#7c5cff; --line:#2a2f52; --code:#0b0d1c; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:#222;
  font-family:"Segoe UI","Noto Sans Thai","Sarabun",system-ui,sans-serif; line-height:1.7; }}
.wrap {{ display:flex; min-height:100vh; max-width:1320px; margin:0 auto;
  box-shadow:0 0 60px rgba(0,0,0,.25); }}
nav {{ width:280px; flex:0 0 280px; background:var(--panel); color:var(--fg);
  padding:24px 18px; position:sticky; top:0; height:100vh; overflow:auto; }}
nav h2 {{ font-size:15px; color:var(--accent); margin:0 0 4px; letter-spacing:.5px; }}
nav .sub {{ color:var(--muted); font-size:12px; margin-bottom:18px; }}
nav a {{ display:block; color:var(--fg); text-decoration:none; padding:6px 10px;
  border-radius:8px; font-size:14px; opacity:.85; }}
nav a:hover {{ background:var(--ink); opacity:1; }}
main {{ flex:1; min-width:0; background:#f6f7fb; padding:40px 48px; }}
section {{ background:#fff; border:1px solid #e6e8f0; border-radius:14px;
  padding:28px 34px; margin:0 0 28px; box-shadow:0 1px 3px rgba(20,24,60,.05); }}
section > h1:first-child, section > h2:first-child {{ margin-top:0; }}
h1 {{ font-size:26px; border-bottom:2px solid var(--accent); padding-bottom:8px; }}
h2 {{ font-size:21px; color:#2a2f52; margin-top:28px; }}
h3 {{ font-size:17px; color:#3a4170; }}
a {{ color:var(--accent); }}
code {{ background:#eef0f7; padding:2px 6px; border-radius:5px; font-size:.92em;
  font-family:"Cascadia Code",Consolas,monospace; }}
pre {{ background:var(--code); color:#cfe0ff; padding:16px 18px; border-radius:10px;
  overflow:auto; line-height:1.5; }}
pre code {{ background:none; color:inherit; padding:0; }}
blockquote {{ border-left:4px solid var(--accent2); margin:14px 0; padding:6px 16px;
  background:#f3f1ff; color:#444; border-radius:0 8px 8px 0; }}
table {{ border-collapse:collapse; width:100%; margin:14px 0; font-size:14.5px; }}
th,td {{ border:1px solid #e1e4ef; padding:8px 12px; text-align:left; vertical-align:top; }}
th {{ background:#eef1fb; }}
hr {{ border:none; border-top:1px solid #e1e4ef; margin:22px 0; }}
.graph {{ text-align:center; }}
.graph svg {{ max-width:100%; height:auto; border:1px solid #e6e8f0; border-radius:10px; background:#fff; }}
.tag {{ display:inline-block; background:var(--accent); color:#fff; font-size:11px;
  padding:2px 9px; border-radius:20px; vertical-align:middle; margin-left:8px; }}
.pcard {{ border:1px solid #e6e8f0; border-radius:12px; padding:14px 16px; margin:0 0 16px; background:var(--soft); }}
.pcard h3 {{ margin:0 0 10px; }}
.pgrid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:12px; margin-bottom:10px; }}
.pgrid figure {{ margin:0; }}
.pgrid img {{ width:100%; height:auto; border-radius:8px; border:1px solid #dfe2ee; display:block; background:#fff; }}
.pgrid figcaption {{ font-size:12px; color:var(--muted); margin-top:4px; text-align:center; }}
.ph {{ display:flex; align-items:center; justify-content:center; min-height:140px; border:1px dashed #cfd3e4;
  border-radius:8px; color:#aab; font-size:13px; background:#fbfcff; }}
.dlg {{ font-size:13.5px; margin:2px 0; }}
header.top {{ background:linear-gradient(120deg,var(--accent2),var(--accent));
  color:#fff; padding:26px 34px; border-radius:14px; margin-bottom:28px; }}
header.top h1 {{ border:none; margin:0; color:#fff; }}
header.top p {{ margin:6px 0 0; opacity:.9; }}
@media(max-width:760px){{ .wrap{{flex-direction:column;}} nav{{width:auto;height:auto;position:static;}}
  main{{padding:20px;}} }}
</style>
</head>
<body>
<div class="wrap">
<nav>
<h2>{nav_title}</h2>
<div class="sub">{nav_sub}</div>
{nav_links}
</nav>
<main>
<header class="top"><h1>{title}</h1><p>{subtitle}</p></header>
{sections}
</main>
</div>
</body>
</html>
"""


def _slugify_anchor(idx):
    return f"sec-{idx}"


def build_html(title, subtitle, nav_title, nav_sub, parts):
    """parts: list of dicts {label, html}. Returns the full page string."""
    nav_links, sections = [], []
    for idx, p in enumerate(parts):
        anchor = _slugify_anchor(idx)
        nav_links.append(f'<a href="#{anchor}">{_html.escape(p["label"])}</a>')
        sections.append(f'<section id="{anchor}">{p["html"]}</section>')
    return _PAGE.format(
        title=_html.escape(title),
        subtitle=_html.escape(subtitle),
        nav_title=_html.escape(nav_title),
        nav_sub=_html.escape(nav_sub),
        nav_links="\n".join(nav_links),
        sections="\n".join(sections),
    )


def _read(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _part_from_md(label, path):
    text = _read(path)
    if not text.strip():
        return None
    return {"label": label, "html": md_to_html(text)}


def _svg_part(label, path):
    if not path.exists():
        return None
    svg = path.read_text(encoding="utf-8")
    return {"label": label, "html": f"<h1>{_html.escape(label)}</h1>\n<div class='graph'>{svg}</div>"}


def _img_data_uri(path, max_w=420, quality=72):
    """Downscaled base64 JPEG data URI so review.html is truly self-contained
    (works in the Claude preview, on GitHub Pages, when moved, or emailed — not
    just file://). Kept small: it's a preview; full-res PNGs stay on disk."""
    try:
        from PIL import Image

        im = Image.open(path).convert("RGB")
        im.thumbnail((max_w, 10000))
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=quality)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def _panels_gallery_part(edir):
    """Storyboard-with-images from panels.json. Embeds generated PNGs as inline
    base64 (self-contained) so the whole episode shows in one portable file. PNGs
    are produced by scripts.gen_images; missing ones show a placeholder."""
    pj = edir / "panels.json"
    if not pj.exists():
        return None
    try:
        panels = json.loads(pj.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    if not isinstance(panels, list) or not panels:
        return None

    any_img = False
    cards = ["<h1>สตอรีบอร์ด (ภาพ)</h1>",
             "<p class='sub'>รูปจะปรากฏอัตโนมัติเมื่อ gen แล้ว (scripts.gen_images) · ช่องว่าง = ยังไม่ได้ gen</p>"]
    for p in panels:
        if not isinstance(p, dict):
            continue
        # ก้างปลา is derived from the panel id (02_fishbone/<id>.png)
        pid = str(p.get("id", "")).strip()
        fishbone_rel = f"02_fishbone/{pid}.png" if pid else None
        slots = [(fishbone_rel, "ก้างปลา"),
                 (p.get("layout3d"), "บล็อก 3D"),
                 (p.get("background"), "ฉากหลัง")]
        imgs = []
        for rel, tag in slots:
            if not rel:
                continue
            uri = _img_data_uri(edir / rel)
            if uri:
                any_img = True
                imgs.append(f"<figure><img src='{uri}' alt='{tag}'><figcaption>{tag}: {_html.escape(str(rel))}</figcaption></figure>")
            else:
                imgs.append(f"<div class='ph'>{tag} — ยังไม่ได้ gen</div>")
        head = f"{p.get('id', '')} · {p.get('camera', '')}"
        dlg = "".join(
            f"<div class='dlg'><b>{_html.escape(str(d.get('speaker', '')))}:</b> {_html.escape(str(d.get('text', '')))}</div>"
            for d in p.get("dialogue", []) if isinstance(d, dict)
        )
        cards.append(
            f"<div class='pcard'><h3>{_html.escape(head)}</h3>"
            f"<div class='pgrid'>{''.join(imgs)}</div>"
            f"<p>{_html.escape(str(p.get('action', '')))}</p>{dlg}</div>"
        )
    label = "สตอรีบอร์ด (ภาพ)" + (" ✓" if any_img else " — ยังไม่ได้ gen")
    return {"label": label, "html": "\n".join(cards)}


# --------------------------------------------------------------------------- #
# Collectors
# --------------------------------------------------------------------------- #
def build_series_review(slug=None, root=".", config=None):
    config = config or load_config()
    sdir = series_dir(config, slug, root)
    slug = slug or config["series_slug"]

    parts = []
    for label, rel in [
        ("แนวคิดซีรีส์ (Concept)", "00_concept.md"),
        ("โลก & ตำนาน (World)", "world.md"),
        ("โครงเรื่องทั้งซีรีส์ (Outline)", "series_outline.md"),
        ("สไตล์ภาพ (Style)", "style.md"),
    ]:
        p = _part_from_md(label, sdir / rel)
        if p:
            parts.append(p)

    g = _svg_part("ผังความสัมพันธ์ (Relationships)", sdir / "characters" / "relationships.svg")
    if g:
        parts.append(g)

    for path in sorted((sdir / "characters").glob("*.md")):
        p = _part_from_md(f"ตัวละคร: {path.stem}", path)
        if p:
            parts.append(p)
    for path in sorted((sdir / "locations").glob("*.md")):
        p = _part_from_md(f"สถานที่: {path.stem}", path)
        if p:
            parts.append(p)

    for label, rel in [("ดัชนีตอน (Episodes)", "episodes.md"),
                       ("ความต่อเนื่อง (Continuity)", "continuity.md")]:
        p = _part_from_md(label, sdir / rel)
        if p:
            parts.append(p)

    html_doc = build_html(
        title=f"Series Bible — {slug}",
        subtitle="ไบเบิลซีรีส์ทั้งหมดสำหรับตรวจทาน",
        nav_title="SERIES BIBLE",
        nav_sub=slug,
        parts=parts,
    )
    out = sdir / "review.html"
    out.write_text(html_doc, encoding="utf-8")
    return out


def build_episode_review(ep, slug=None, root=".", config=None):
    config = config or load_config()
    edir = episode_dir(config, ep, slug, root)
    slug = slug or config["series_slug"]

    parts = []
    p = _part_from_md("เนื้อเรื่อง (Story)", edir / "01_story.md")
    if p:
        parts.append(p)

    gallery = _panels_gallery_part(edir)
    if gallery:
        parts.append(gallery)

    for label, rel in [
        ("สคริปต์ต่อ panel (Script)", "03_script.md"),
        ("พรอมต์รวม (Prompts)", "prompts.md"),
    ]:
        p = _part_from_md(label, edir / rel)
        if p:
            parts.append(p)

    html_doc = build_html(
        title=f"{slug} — {ep_name(ep)}",
        subtitle="ตอนนี้สำหรับตรวจทาน",
        nav_title="EPISODE",
        nav_sub=f"{slug} / {ep_name(ep)}",
        parts=parts,
    )
    out_dir = edir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "review.html"
    out.write_text(html_doc, encoding="utf-8")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Render a series/episode into a self-contained review HTML")
    sub = p.add_subparsers(dest="kind", required=True)

    ps = sub.add_parser("series")
    ps.add_argument("slug", nargs="?", default=None)
    ps.add_argument("--root", default=".")

    pe = sub.add_parser("episode")
    pe.add_argument("ep", type=int)
    pe.add_argument("--slug", default=None)
    pe.add_argument("--root", default=".")

    a = p.parse_args(argv)
    if a.kind == "series":
        print(build_series_review(a.slug, root=a.root))
    else:
        print(build_episode_review(a.ep, slug=a.slug, root=a.root))


if __name__ == "__main__":
    main(sys.argv[1:])
