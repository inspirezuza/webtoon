"""Build the top-level dashboard (index.html) — a hub that lists every series and
lets you click into each series' bible and each episode's review.

Scans `series/*/` and writes a self-contained `index.html` at the repo root that
links to:
  - each series bible      -> series/<slug>/review.html
  - each series summary     -> series/<slug>/summary_*.html (if present)
  - each episode review     -> series/<slug>/episodes/epNN/output/review.html

Works locally (file://) and on GitHub Pages (index.html at site root).

Usage:
  python -m scripts.dashboard
"""

import argparse
import html as _html
import json
import re
import sys
from pathlib import Path

from scripts.lib.config import load_config
from scripts.review_html import _img_data_uri


def _read(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _cover_uri(edir):
    """First available generated panel image as a small cover thumbnail."""
    for sub in ("02_fishbone", "layouts3d", "backgrounds"):
        d = edir / sub
        if d.exists():
            for img in sorted(d.glob("*.png")):
                uri = _img_data_uri(img, max_w=300, quality=70)
                if uri:
                    return uri
    return None


def _progress(edir):
    """Coarse per-stage completion for the episode, derived from artifacts."""
    def any_in(*parts):
        """parts: folder segments... + a final glob pattern."""
        folder = edir.joinpath(*parts[:-1])
        return folder.exists() and any(folder.glob(parts[-1]))

    story = (edir / "01_story.md").exists() and bool((edir / "01_story.md").read_text(encoding="utf-8").strip())
    panels_ok = False
    pj = edir / "panels.json"
    if pj.exists():
        try:
            panels_ok = bool(json.loads(pj.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            panels_ok = False
    return [
        ("เรื่อง", bool(story)),
        ("บอร์ด", panels_ok),
        ("3D", any_in("layouts3d", "*.png")),
        ("ฉาก", any_in("backgrounds", "*.png")),
        ("วาด", any_in("output", "art", "*")),
        ("สี", any_in("output", "colored", "*")),
    ]


def _series_title(concept_text, slug):
    m = re.search(r"ชื่อชั่วคราว[:：*\s]*\*([^*]+)\*", concept_text)
    return m.group(1).strip() if m else slug


def _logline(concept_text):
    lines = concept_text.splitlines()
    for i, ln in enumerate(lines):
        if "Logline" in ln:
            buf = []
            for nxt in lines[i + 1:]:
                s = nxt.strip()
                if not s:
                    if buf:
                        break
                    continue
                if s.startswith("- ") or s.startswith("#"):
                    break
                buf.append(s)
            text = " ".join(buf).strip("* ")
            return text[:260]
    return ""


def _episode_title(story_text, fallback):
    # first heading: # epNN — Story · "ชื่อ"
    m = re.search(r'·\s*"([^"]+)"', story_text) or re.search(r'—\s*(.+)', story_text.splitlines()[0] if story_text else "")
    return m.group(1).strip() if m else fallback


def _episode_status(episodes_md, ep_name):
    for ln in episodes_md.splitlines():
        if ln.strip().startswith(f"- {ep_name} "):
            for emo, label in (("✅", "เสร็จ"), ("🟡", "กำลังทำ"), ("⬜", "ยังไม่เริ่ม")):
                if emo in ln:
                    return emo, label
    return "", ""


def _collect_series(sdir):
    slug = sdir.name
    concept = _read(sdir / "00_concept.md")
    episodes_md = _read(sdir / "episodes.md")
    summaries = sorted(sdir.glob("summary_*.html"))
    eps = []
    epdir = sdir / "episodes"
    if epdir.exists():
        for ed in sorted(epdir.glob("ep*")):
            if not ed.is_dir():
                continue
            review = ed / "output" / "review.html"
            emo, label = _episode_status(episodes_md, ed.name)
            eps.append({
                "name": ed.name,
                "title": _episode_title(_read(ed / "01_story.md"), ed.name),
                "review": review if review.exists() else None,
                "emo": emo or ("🟡" if review.exists() else "⬜"),
                "label": label or ("พร้อมดู" if review.exists() else "ยังไม่เริ่ม"),
                "cover": _cover_uri(ed),
                "progress": _progress(ed),
            })
    return {
        "slug": slug,
        "dir": sdir,
        "title": _series_title(concept, slug),
        "logline": _logline(concept),
        "has_bible": (sdir / "review.html").exists(),
        "summary": summaries[-1] if summaries else None,
        "episodes": eps,
    }


_PAGE = """<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Webtoon Dashboard</title>
<style>
:root{{ --sap:#2f6bff; --sap-d:#0c447c; --violet:#7c5cff; --muted:#9aa3c0; --ok:#1f9d6b; --line:#e4e7f2; --soft:#f5f7fc; }}
*{{box-sizing:border-box}}
body{{margin:0;background:linear-gradient(160deg,#0e1130,#1a1d4d 60%,#241a4d);min-height:100vh;
 font-family:"Segoe UI","Noto Sans Thai","Sarabun",system-ui,sans-serif;color:#1c2235;padding:36px 20px 80px}}
.page{{max-width:1100px;margin:0 auto}}
header.top{{color:#fff;margin-bottom:26px}}
header.top h1{{margin:0;font-size:30px}}
header.top p{{margin:6px 0 0;opacity:.85}}
.series{{background:#fff;border-radius:18px;padding:24px 28px;margin:0 0 22px;box-shadow:0 12px 34px rgba(10,14,50,.28)}}
.series h2{{margin:0 0 4px;font-size:22px;color:#222a44}}
.slug{{color:var(--muted);font-size:12.5px;font-family:Consolas,monospace}}
.logline{{color:#3b4366;font-size:14.5px;margin:10px 0 16px;line-height:1.65}}
.btns{{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px}}
.btn{{text-decoration:none;font-size:13.5px;padding:8px 15px;border-radius:10px;border:1px solid var(--line);
 color:#fff;background:linear-gradient(135deg,var(--sap),var(--violet))}}
.btn.ghost{{background:var(--soft);color:#2a2f52}}
.btn.disabled{{opacity:.45;pointer-events:none}}
.eps{{border-top:1px solid var(--line);padding-top:14px}}
.ep{{display:flex;align-items:center;gap:13px;padding:9px 10px;border-radius:12px;text-decoration:none;color:#222a44}}
.ep:hover{{background:var(--soft)}}
.ep .cov{{flex:0 0 64px;width:64px;height:44px;border-radius:8px;object-fit:cover;border:1px solid var(--line);background:#eef1fb}}
.ep .cov.ph{{display:flex;align-items:center;justify-content:center;font-size:20px;color:#aab4d8}}
.ep .meta{{flex:1;min-width:0}}
.ep .row1{{display:flex;align-items:center;gap:12px}}
.ep .n{{font-weight:700;color:var(--sap-d);font-family:Consolas,monospace;min-width:54px}}
.ep .t{{flex:1;font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.ep .s{{font-size:12px;color:var(--muted);white-space:nowrap}}
.ep .prog{{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}}
.ep .pip{{font-size:10.5px;padding:1px 8px;border-radius:20px;background:#eef1fb;color:#9aa3c0;border:1px solid var(--line)}}
.ep .pip.on{{background:rgba(31,157,107,.12);color:var(--ok);border-color:rgba(31,157,107,.35)}}
.ep.none{{pointer-events:none}}
.ep.none .t{{color:#aab}}
.count{{display:inline-block;background:var(--sap);color:#fff;font-size:11.5px;padding:2px 10px;border-radius:20px;margin-left:8px}}
.empty{{color:var(--muted);font-size:13.5px;padding:6px 0}}
footer{{color:#aab2d5;font-size:12.5px;text-align:center;margin-top:28px}}
</style></head><body><div class="page">
<header class="top"><h1>🎬 Webtoon Dashboard</h1><p>ติดตามทุกเรื่อง · กดเข้าไปดูไบเบิลและแต่ละตอนได้</p></header>
{cards}
<footer>generated by scripts.dashboard · กดการ์ดเพื่อเปิดไบเบิล/ตอน (self-contained HTML)</footer>
</div></body></html>
"""


def _rel(target, root):
    return target.resolve().relative_to(root.resolve()).as_posix()


def _card(s, root):
    bible = f'<a class="btn" href="{_rel(s["dir"] / "review.html", root)}">📖 ไบเบิลซีรีส์</a>' if s["has_bible"] \
        else '<span class="btn disabled">📖 ไบเบิล (ยังไม่มี)</span>'
    summ = f'<a class="btn ghost" href="{_rel(s["summary"], root)}">📄 สรุปงาน</a>' if s["summary"] else ""
    rows = []
    for e in s["episodes"]:
        cls = "ep" if e["review"] else "ep none"
        href = f'href="{_rel(e["review"], root)}"' if e["review"] else ""
        cover = f'<img class="cov" src="{e["cover"]}" alt="">' if e.get("cover") \
            else '<span class="cov ph">🎬</span>'
        pips = "".join(
            f'<span class="pip {"on" if done else ""}">{_html.escape(lbl)}</span>'
            for lbl, done in e.get("progress", [])
        )
        rows.append(
            f'<a class="{cls}" {href}>{cover}'
            f'<span class="meta"><span class="row1"><span class="n">{_html.escape(e["name"])}</span>'
            f'<span class="t">{_html.escape(e["title"])}</span>'
            f'<span class="s">{e["emo"]} {_html.escape(e["label"])}</span></span>'
            f'<span class="prog">{pips}</span></span></a>'
        )
    eps_html = "".join(rows) if rows else '<div class="empty">ยังไม่มีตอน</div>'
    return (
        f'<div class="series"><h2>{_html.escape(s["title"])}'
        f'<span class="count">{len(s["episodes"])} ตอน</span></h2>'
        f'<div class="slug">{_html.escape(s["slug"])}</div>'
        f'<div class="logline">{_html.escape(s["logline"])}</div>'
        f'<div class="btns">{bible}{summ}</div>'
        f'<div class="eps">{eps_html}</div></div>'
    )


def build_dashboard(root=".", config=None):
    config = config or load_config()
    root = Path(root)
    sroot = root / config["paths"]["series_root"]
    series = []
    if sroot.exists():
        for sdir in sorted(p for p in sroot.iterdir() if p.is_dir()):
            series.append(_collect_series(sdir))
    cards = "\n".join(_card(s, root) for s in series) or '<div class="series"><div class="empty">ยังไม่มีซีรีส์ — รัน series-setup ก่อน</div></div>'
    out = root / "index.html"
    out.write_text(_PAGE.format(cards=cards), encoding="utf-8")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Build the top-level webtoon dashboard (index.html)")
    p.add_argument("--root", default=".")
    a = p.parse_args(argv)
    print(build_dashboard(root=a.root))


if __name__ == "__main__":
    main(sys.argv[1:])
