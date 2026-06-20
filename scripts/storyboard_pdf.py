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
