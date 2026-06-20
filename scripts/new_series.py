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
