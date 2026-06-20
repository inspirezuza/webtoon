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
