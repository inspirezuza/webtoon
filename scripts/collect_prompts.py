import argparse
import sys
from pathlib import Path


def collect_prompts(episode_dir, out_name="prompts.md"):
    episode_dir = Path(episode_dir)
    files = sorted(episode_dir.rglob("*.prompt.md"))
    lines = [f"# Prompts — {episode_dir.name}", ""]
    current = None
    for f in files:
        group = f.parent.relative_to(episode_dir).as_posix() or "."
        if group != current:
            lines += [f"## {group}", ""]
            current = group
        lines += [f"### {f.stem}", "", "```", f.read_text(encoding="utf-8").strip(), "```", ""]
    out = episode_dir / out_name
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Aggregate *.prompt.md into prompts.md")
    p.add_argument("episode_dir")
    a = p.parse_args(argv)
    print(collect_prompts(a.episode_dir))


if __name__ == "__main__":
    main(sys.argv[1:])
