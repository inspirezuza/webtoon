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
import os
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
/* --- top action bar (back to dashboard / cross-nav) --- */
.topbar {{ position:sticky; top:0; z-index:20; display:flex; align-items:center; gap:9px; flex-wrap:wrap;
  background:rgba(246,247,251,.93); backdrop-filter:blur(6px);
  padding:12px 48px; margin:-40px -48px 18px; border-bottom:1px solid #e6e8f0; }}
.topbar a {{ text-decoration:none; font-size:13px; padding:7px 14px; border-radius:9px;
  border:1px solid var(--line); color:#2a2f52; background:#fff; white-space:nowrap; }}
.topbar a.primary {{ color:#fff; border:none; background:linear-gradient(135deg,var(--accent),var(--accent2)); }}
.topbar a:hover {{ filter:brightness(1.04); }}
.topbar a.disabled {{ opacity:.4; pointer-events:none; }}
.topbar .spacer {{ flex:1; }}
/* --- sidebar: filter + active highlight --- */
nav input.filter {{ width:100%; margin-bottom:12px; padding:8px 11px; border-radius:8px;
  border:1px solid var(--line); background:var(--ink); color:var(--fg); font-size:13px; }}
nav input.filter::placeholder {{ color:var(--muted); }}
nav a.active {{ background:var(--ink); opacity:1; box-shadow:inset 3px 0 0 var(--accent); }}
nav a.hidden {{ display:none; }}
/* --- floating back-to-top --- */
.totop {{ position:fixed; right:22px; bottom:22px; width:44px; height:44px; border-radius:50%;
  background:linear-gradient(135deg,var(--accent),var(--accent2)); color:#fff; border:none;
  font-size:20px; cursor:pointer; box-shadow:0 6px 18px rgba(10,14,50,.35);
  opacity:0; pointer-events:none; transition:opacity .2s; z-index:30; }}
.totop.show {{ opacity:1; pointer-events:auto; }}
/* --- image lightbox --- */
.pgrid img {{ cursor:zoom-in; }}
.lightbox {{ position:fixed; inset:0; background:rgba(8,10,25,.9); display:none;
  align-items:center; justify-content:center; z-index:50; cursor:zoom-out; padding:30px; }}
.lightbox.open {{ display:flex; }}
.lightbox img {{ max-width:95%; max-height:95%; border-radius:8px; box-shadow:0 10px 40px rgba(0,0,0,.5); }}
/* --- dialogue speaker chips --- */
.dlg {{ margin:4px 0; font-size:13.5px; }}
.dlg .who {{ display:inline-block; font-size:11.5px; font-weight:700; padding:1px 9px; border-radius:20px;
  margin-right:7px; background:hsl(var(--h),70%,94%); color:hsl(var(--h),48%,30%); border:1px solid hsl(var(--h),45%,82%); }}
/* --- character chip row (episode cast) --- */
.castrow {{ display:flex; flex-wrap:wrap; gap:8px; margin:8px 0 2px; }}
.chip {{ display:inline-flex; align-items:center; gap:7px; font-size:13px; padding:4px 13px; border-radius:20px;
  background:hsl(var(--h),70%,95%); color:hsl(var(--h),48%,30%); border:1px solid hsl(var(--h),45%,82%); }}
.chip .cnt {{ font-size:11px; opacity:.65; }}
/* --- cast overview grid (bible) --- */
.castgrid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(155px,1fr)); gap:12px; margin-top:8px; }}
.castcard {{ display:flex; align-items:center; gap:11px; text-decoration:none; color:#222a44;
  border:1px solid #e6e8f0; border-radius:12px; padding:10px 12px; background:#fff; transition:.15s; }}
.castcard:hover {{ border-color:hsl(var(--h),50%,70%); box-shadow:0 5px 16px rgba(20,24,60,.1); transform:translateY(-1px); }}
.avatar {{ flex:0 0 38px; width:38px; height:38px; border-radius:50%; display:flex; align-items:center;
  justify-content:center; font-weight:700; font-size:16px; color:#fff; background:hsl(var(--h),50%,52%); }}
.castcard .nm {{ font-size:14px; font-weight:600; line-height:1.25; }}
.castcard .rl {{ font-size:11.5px; color:var(--muted); }}
/* --- copy buttons on code blocks --- */
.prewrap {{ position:relative; }}
.copybtn {{ position:absolute; top:8px; right:8px; font-size:11.5px; padding:3px 11px; border-radius:7px;
  border:1px solid #2f3a66; background:#1a2140; color:#cfe0ff; cursor:pointer; opacity:.85; }}
.copybtn:hover {{ opacity:1; }}
.copybtn.ok {{ background:var(--ok,#1f9d6b); border-color:var(--ok,#1f9d6b); color:#fff; }}
/* --- print / save as PDF --- */
@media print {{
  nav, .topbar, .totop, .copybtn, .lightbox {{ display:none !important; }}
  .wrap {{ display:block; box-shadow:none; max-width:none; }}
  main {{ padding:0; background:#fff; }}
  section {{ box-shadow:none; border:1px solid #ddd; break-inside:avoid; }}
  header.top {{ background:none !important; color:#000; }}
  header.top h1 {{ color:#000; }}
}}
@media(max-width:760px){{ .wrap{{flex-direction:column;}} nav{{width:auto;height:auto;position:static;}}
  main{{padding:20px;}} .topbar{{padding:12px 20px;margin:-20px -20px 16px;}} }}
</style>
</head>
<body>
<div class="wrap">
<nav>
<h2>{nav_title}</h2>
<div class="sub">{nav_sub}</div>
{filter_box}
{nav_links}
</nav>
<main>
{topbar}
<header class="top"><h1>{title}</h1><p>{subtitle}</p></header>
{sections}
</main>
</div>
<button class="totop" aria-label="กลับขึ้นบน" title="กลับขึ้นบน">↑</button>
<div class="lightbox"><img alt=""></div>
{scripts}
</body>
</html>
"""


_SCRIPTS = """<script>
(function(){
  var links = [].slice.call(document.querySelectorAll('nav a[href^="#"]'));
  var map = {}; links.forEach(function(a){ map[a.getAttribute('href').slice(1)] = a; });
  var secs = [].slice.call(document.querySelectorAll('main section[id]'));
  // scrollspy: highlight the section currently in view
  function spy(){
    var top = window.scrollY + 120, cur = null;
    secs.forEach(function(s){ if (s.offsetTop <= top) cur = s.id; });
    links.forEach(function(a){ a.classList.remove('active'); });
    if (cur && map[cur]) map[cur].classList.add('active');
  }
  // floating back-to-top
  var tt = document.querySelector('.totop');
  function onScroll(){
    spy();
    if (window.scrollY > 400) tt.classList.add('show'); else tt.classList.remove('show');
  }
  window.addEventListener('scroll', onScroll, {passive:true}); onScroll();
  tt.addEventListener('click', function(){ window.scrollTo({top:0, behavior:'smooth'}); });
  // sidebar filter
  var f = document.querySelector('nav input.filter');
  if (f) f.addEventListener('input', function(){
    var q = f.value.trim().toLowerCase();
    links.forEach(function(a){
      a.classList.toggle('hidden', q && a.textContent.toLowerCase().indexOf(q) < 0);
    });
  });
  // lightbox: click any panel image to zoom
  var lb = document.querySelector('.lightbox'), lbimg = lb.querySelector('img');
  document.querySelectorAll('.pgrid img').forEach(function(img){
    img.addEventListener('click', function(){ lbimg.src = img.src; lb.classList.add('open'); });
  });
  lb.addEventListener('click', function(){ lb.classList.remove('open'); lbimg.src = ''; });
  document.addEventListener('keydown', function(e){ if (e.key === 'Escape'){ lb.classList.remove('open'); lbimg.src=''; } });
  // copy button on every code block (handy for prompts)
  document.querySelectorAll('main pre').forEach(function(pre){
    var w = document.createElement('div'); w.className = 'prewrap';
    pre.parentNode.insertBefore(w, pre); w.appendChild(pre);
    var b = document.createElement('button'); b.className = 'copybtn'; b.type = 'button'; b.textContent = 'คัดลอก';
    w.appendChild(b);
    b.addEventListener('click', function(){
      var done = function(){ b.textContent = 'คัดลอกแล้ว ✓'; b.classList.add('ok');
        setTimeout(function(){ b.textContent = 'คัดลอก'; b.classList.remove('ok'); }, 1400); };
      var txt = pre.innerText;
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, function(){});
      else { var r = document.createRange(); r.selectNode(pre); var s = getSelection(); s.removeAllRanges(); s.addRange(r); try{ document.execCommand('copy'); done(); }catch(e){} s.removeAllRanges(); }
    });
  });
  // print / save-as-PDF action in the top bar
  document.querySelectorAll('[data-print]').forEach(function(a){
    a.addEventListener('click', function(e){ e.preventDefault(); window.print(); });
  });
})();
</script>"""


def _slugify_anchor(idx):
    return f"sec-{idx}"


def build_html(title, subtitle, nav_title, nav_sub, parts, topbar="", filter_box=""):
    """parts: list of dicts {label, html}. Returns the full page string."""
    nav_links, sections = [], []
    for idx, p in enumerate(parts):
        anchor = p.get("anchor") or _slugify_anchor(idx)
        nav_links.append(f'<a href="#{anchor}">{_html.escape(p["label"])}</a>')
        sections.append(f'<section id="{anchor}">{p["html"]}</section>')
    return _PAGE.format(
        title=_html.escape(title),
        subtitle=_html.escape(subtitle),
        nav_title=_html.escape(nav_title),
        nav_sub=_html.escape(nav_sub),
        nav_links="\n".join(nav_links),
        sections="\n".join(sections),
        topbar=topbar,
        filter_box=filter_box,
        scripts=_SCRIPTS,
    )


def _href(from_file, to_file):
    """POSIX relative href from one file to another (works on Pages + local)."""
    return Path(os.path.relpath(Path(to_file), Path(from_file).parent)).as_posix()


def _topbar(buttons):
    """buttons: list of (label, href, css_class). href=None -> disabled. A None
    entry inserts a flexible spacer."""
    out = []
    for b in buttons:
        if b is None:
            out.append('<span class="spacer"></span>')
            continue
        label, href, cls = b
        cls = (cls + " ").strip()
        if href == "@print":
            out.append(f'<a class="{cls}" href="#" data-print="1">{_html.escape(label)}</a>')
        elif href:
            out.append(f'<a class="{cls}" href="{href}">{_html.escape(label)}</a>')
        else:
            out.append(f'<span class="{cls} disabled" role="link">{_html.escape(label)}</span>')
    return '<div class="topbar">' + "".join(out) + "</div>"


def _name_hue(name):
    """Stable hue (0-359) from a name, for per-character chip/avatar colors."""
    h = 0
    for ch in str(name):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 360


def _first_heading(text, fallback):
    for ln in text.splitlines():
        m = re.match(r"#{1,6}\s+(.+)", ln.strip())
        if m:
            return m.group(1).strip().strip("*").strip()
    return fallback


def _char_display_name(text, stem):
    """Concise character name for a card: strip a leading 'ตัวละคร:' prefix and
    cut off nickname/English in parentheses or after an em dash."""
    h = _first_heading(text, stem)
    h = re.sub(r"^\s*(ตัวละคร|Character)\s*[:：—\-]\s*", "", h)
    h = re.split(r"[—(]", h)[0].strip()
    return h or stem


def _short_role(text):
    """A one-line role/power for the cast overview card."""
    for key in ("บทบาท", "ตำแหน่ง", "พลัง", "Role"):
        m = re.search(rf"{key}[)\s]*[:：*]+\s*\**\s*([^\n*]+)", text)
        if m:
            v = m.group(1).strip(" *:：·-—")
            if v:
                return v[:46]
    m = _BOLD_RE.search(text)
    return (m.group(1).strip()[:46] if m else "")


def _cast_overview_part(char_files):
    """Quick-scan grid of every character (monogram avatar + role) linking to
    each character's full section below. char_files: list of (stem, path)."""
    cards = []
    for stem, path in char_files:
        text = _read(path)
        if not text.strip():
            continue
        name = _char_display_name(text, stem)
        role = _short_role(text)
        mono = (name or stem)[:1]
        hue = _name_hue(name)
        cards.append(
            f"<a class='castcard' href='#char-{_html.escape(stem)}' style='--h:{hue}'>"
            f"<span class='avatar'>{_html.escape(mono)}</span>"
            f"<span><span class='nm'>{_html.escape(name)}</span>"
            f"{('<br><span class=' + chr(39) + 'rl' + chr(39) + '>' + _html.escape(role) + '</span>') if role else ''}"
            f"</span></a>"
        )
    if not cards:
        return None
    html = ("<h1>ทำเนียบตัวละคร</h1>"
            f"<p class='sub'>{len(cards)} ตัวละคร · กดการ์ดเพื่อไปยังประวัติเต็ม</p>"
            f"<div class='castgrid'>{''.join(cards)}</div>")
    return {"label": f"ทำเนียบตัวละคร ({len(cards)})", "html": html, "anchor": "cast-overview"}


def _episode_cast_part(edir):
    """Chip row of characters appearing in this episode (from panels.json),
    each colored to match its dialogue speaker chip."""
    pj = edir / "panels.json"
    if not pj.exists():
        return None
    try:
        panels = json.loads(pj.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    if not isinstance(panels, list):
        return None
    counts, order = {}, []
    for p in panels:
        if not isinstance(p, dict):
            continue
        for c in p.get("characters", []) or []:
            c = str(c).strip()
            if not c:
                continue
            if c not in counts:
                order.append(c)
                counts[c] = 0
            counts[c] += 1
    if not order:
        return None
    chips = "".join(
        f"<span class='chip' style='--h:{_name_hue(c)}'>{_html.escape(c)}"
        f"<span class='cnt'>{counts[c]} ช่อง</span></span>"
        for c in order
    )
    html = ("<h1>ตัวละครในตอนนี้</h1>"
            f"<p class='sub'>{len(order)} ตัวละคร · ตัวเลข = จำนวนช่องที่ปรากฏ</p>"
            f"<div class='castrow'>{chips}</div>")
    return {"label": f"ตัวละครในตอนนี้ ({len(order)})", "html": html}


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
            f"<div class='dlg'><span class='who' style='--h:{_name_hue(d.get('speaker', ''))}'>"
            f"{_html.escape(str(d.get('speaker', '')))}</span> {_html.escape(str(d.get('text', '')))}</div>"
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

    char_files = [(path.stem, path) for path in sorted((sdir / "characters").glob("*.md"))]
    ov = _cast_overview_part(char_files)
    if ov:
        parts.append(ov)
    for stem, path in char_files:
        p = _part_from_md(f"ตัวละคร: {stem}", path)
        if p:
            p["anchor"] = f"char-{stem}"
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

    out = sdir / "review.html"
    root_p = Path(root)
    eps_index = sdir / "episodes"
    first_ep = None
    if eps_index.exists():
        for ed in sorted(eps_index.glob("ep*")):
            if (ed / "output" / "review.html").exists():
                first_ep = ed / "output" / "review.html"
                break
    topbar = _topbar([
        ("← แดชบอร์ด", _href(out, root_p / "index.html"), "primary"),
        None,
        ("🖨️ พิมพ์ / PDF", "@print", ""),
        ("ตอนแรก →", _href(out, first_ep) if first_ep else None, ""),
    ])
    filter_box = '<input class="filter" type="search" placeholder="🔍 ค้นหาในไบเบิล…" aria-label="ค้นหา">'

    html_doc = build_html(
        title=f"Series Bible — {slug}",
        subtitle="ไบเบิลซีรีส์ทั้งหมดสำหรับตรวจทาน",
        nav_title="SERIES BIBLE",
        nav_sub=slug,
        parts=parts,
        topbar=topbar,
        filter_box=filter_box,
    )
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

    cast = _episode_cast_part(edir)
    if cast:
        parts.append(cast)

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

    out_dir = edir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "review.html"
    root_p = Path(root)
    sdir = edir.parent.parent  # series/<slug>/episodes/epNN -> series/<slug>

    # prev / next episode (only link ones that already have a review.html)
    cur = ep_name(ep)
    sibs = sorted(d for d in (sdir / "episodes").glob("ep*") if d.is_dir())
    names = [d.name for d in sibs]
    idx = names.index(cur) if cur in names else -1

    def _sib_review(j):
        if 0 <= j < len(sibs):
            r = sibs[j] / "output" / "review.html"
            if r.exists() and sibs[j].name != cur:
                return r
        return None

    prev_r = _sib_review(idx - 1) if idx >= 0 else None
    next_r = _sib_review(idx + 1) if idx >= 0 else None
    bible = sdir / "review.html"
    topbar = _topbar([
        ("← แดชบอร์ด", _href(out, root_p / "index.html"), "primary"),
        ("📖 ไบเบิล", _href(out, bible) if bible.exists() else None, ""),
        ("🖨️ พิมพ์ / PDF", "@print", ""),
        None,
        ("‹ ตอนก่อน", _href(out, prev_r) if prev_r else None, ""),
        ("ตอนถัดไป ›", _href(out, next_r) if next_r else None, ""),
    ])

    html_doc = build_html(
        title=f"{slug} — {ep_name(ep)}",
        subtitle="ตอนนี้สำหรับตรวจทาน",
        nav_title="EPISODE",
        nav_sub=f"{slug} / {ep_name(ep)}",
        parts=parts,
        topbar=topbar,
    )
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
