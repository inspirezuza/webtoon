import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.lib.config import load_config
from scripts.lib.fonts import load_font

PAGE = (1240, 1754)
MARGIN = 40
TEXT_W = PAGE[0] - 2 * MARGIN
BODY_LH = 38
BOTTOM = PAGE[1] - MARGIN
IMG_BOX = (560, 800)


def _thumb(path, box):
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        im = Image.new("RGB", box, (230, 230, 230))
    im.thumbnail(box)
    return im


def _wrap(draw, text, font, max_width):
    """Wrap text to max_width. Word-wraps on spaces; falls back to
    character breaking for long unbroken runs (e.g. Thai, which has no
    spaces between words)."""
    text = str(text)
    if not text:
        return [""]
    lines = []
    cur = ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
            cur = ""
        if draw.textlength(word, font=font) <= max_width:
            cur = word
            continue
        # single token too wide: break by character
        chunk = ""
        for ch in word:
            if draw.textlength(chunk + ch, font=font) <= max_width or not chunk:
                chunk += ch
            else:
                lines.append(chunk)
                chunk = ch
        cur = chunk
    if cur:
        lines.append(cur)
    return lines or [""]


def build_storyboard(episode_dir, config=None, out_path=None):
    episode_dir = Path(episode_dir)
    config = config or load_config()
    panels = json.loads((episode_dir / "panels.json").read_text(encoding="utf-8"))
    if not isinstance(panels, list):
        raise ValueError("panels.json must be a JSON array of panel objects")
    title_font = load_font(config, 34)
    body_font = load_font(config, 26)
    pages = []

    for i, panel in enumerate(panels):
        if not isinstance(panel, dict):
            raise ValueError(
                f"panels.json[{i}] must be an object, got {type(panel).__name__}"
            )
        page = Image.new("RGB", PAGE, "white")
        d = ImageDraw.Draw(page)
        y = MARGIN
        head = (
            f"{panel.get('id', '')}  [{panel.get('location', '')}]  "
            f"{panel.get('camera', '')}"
        ).strip()
        d.text((MARGIN, y), head, font=title_font, fill="black")
        y += 70
        if panel.get("layout3d"):
            page.paste(_thumb(episode_dir / panel["layout3d"], IMG_BOX), (MARGIN, y))
        if panel.get("background"):
            page.paste(_thumb(episode_dir / panel["background"], IMG_BOX), (640, y))
        if panel.get("layout3d") or panel.get("background"):
            y += IMG_BOX[1] + 20

        rows = []
        if panel.get("action"):
            rows.append((str(panel["action"]), "black"))
        for line in panel.get("dialogue", []):
            rows.append((f"{line.get('speaker', '')}: {line.get('text', '')}", "black"))
        refs = ", ".join(panel.get("refs", []))
        if refs:
            rows.append((f"refs: {refs}", (90, 90, 90)))

        cont_head = f"{panel.get('id', '')} (cont.)"
        for text, fill in rows:
            for wrapped in _wrap(d, text, body_font, TEXT_W):
                if y > BOTTOM:
                    pages.append(page)
                    page = Image.new("RGB", PAGE, "white")
                    d = ImageDraw.Draw(page)
                    y = MARGIN
                    d.text((MARGIN, y), cont_head, font=title_font, fill="black")
                    y += 70
                d.text((MARGIN, y), wrapped, font=body_font, fill=fill)
                y += BODY_LH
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
