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
