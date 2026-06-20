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
