from pathlib import Path


def ep_name(n):
    return f"ep{int(n):02d}"


def series_dir(config, slug=None, root="."):
    slug = slug or config["series_slug"]
    return Path(root) / config["paths"]["series_root"] / slug


def episode_dir(config, ep, slug=None, root="."):
    return series_dir(config, slug, root) / "episodes" / ep_name(ep)
