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
