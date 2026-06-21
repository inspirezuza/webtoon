"""Optional image generator — turn an episode's *.prompt.md files into PNGs, so
the user doesn't paste prompts by hand. Pluggable backends:

  - pollinations (DEFAULT): free, NO API key, no signup. Good for the base layers
      this pipeline auto-generates (backgrounds + 3D blocking) which the user draws
      over anyway, so character consistency doesn't matter here.
  - gemini: Gemini image API (Nano Banana). Needs a free key (GEMINI_API_KEY).
      Use when you want character-consistent panels.

This is OPT-IN automation. The default pipeline never calls an image API; this
script only runs when the user invokes it.

Usage:
  python -m scripts.gen_images episode 1 --slug sapphire-heirs
  python -m scripts.gen_images episode 1 --slug sapphire-heirs --backend gemini
  python -m scripts.gen_images episode 1 --slug sapphire-heirs --only backgrounds --dry-run
  python -m scripts.gen_images dir <folder_with_prompt_files>

For each `<name>.prompt.md` it writes a sibling `<name>.png`. Existing PNGs are
skipped unless --force. Output paths line up with panels.json (layout3d /
background) and scripts.review_html embeds the PNGs automatically.
"""

import argparse
import base64
import os
import sys
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from scripts.lib.config import load_config
from scripts.lib.paths import episode_dir

DEFAULT_SUBDIRS = ["backgrounds", "layouts3d"]
ALL_SUBDIRS = ["backgrounds", "layouts3d", "02_fishbone", "refs"]

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1/models/{model}:generateContent"
DEFAULT_MODELS = {"pollinations": "flux", "gemini": "gemini-2.5-flash-image"}

GEMINI_SETUP_HELP = (
    "backend=gemini ต้องมี GEMINI_API_KEY\n"
    "  1) ขอ key ฟรีที่ https://aistudio.google.com/apikey\n"
    "  2) PowerShell: $env:GEMINI_API_KEY=\"<key>\"  |  bash: export GEMINI_API_KEY=<key>\n"
    "  (หรือ --api-key <key>) · หรือใช้ค่าเริ่มต้น --backend pollinations ที่ไม่ต้อง key"
)


class RateLimited(Exception):
    pass


# --------------------------------------------------------------------------- #
# prompt file helpers
# --------------------------------------------------------------------------- #
def prompt_text(path):
    """Prompt body sent to the model — drop the human-only 'attach refs:' line."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    kept = [ln for ln in lines if not ln.strip().lower().startswith("attach refs:")]
    return "\n".join(kept).strip()


def out_png_for(prompt_path):
    """foo.prompt.md -> foo.png (same directory)."""
    p = Path(prompt_path)
    name = p.name
    base = name[:-len(".prompt.md")] if name.endswith(".prompt.md") else p.stem
    return p.with_name(base + ".png")


def find_prompts(base_dir, subdirs=None):
    base_dir = Path(base_dir)
    if subdirs is None:
        return sorted(base_dir.rglob("*.prompt.md"))
    files = []
    for sub in subdirs:
        d = base_dir / sub
        if d.exists():
            files.extend(sorted(d.glob("*.prompt.md")))
    return files


def parse_size(text):
    w, _, h = str(text).lower().partition("x")
    return int(w), int(h)


# --------------------------------------------------------------------------- #
# backends: each returns raw image bytes for a prompt
# --------------------------------------------------------------------------- #
def _encode_prompt(prompt):
    # safe='' so that '/' (e.g. "framing/flow") is encoded as %2F instead of
    # being treated as a path separator — otherwise Pollinations 404s.
    return quote(prompt, safe="")


def gen_pollinations(prompt, size=(1024, 1024), model="flux", seed=None,
                     nologo=False, timeout=180):
    import requests  # lazy so --dry-run needs no deps

    w, h = size
    params = {"width": w, "height": h, "model": model or "flux",
              "referrer": "webtoon-pipeline", "nofeed": "true"}
    if seed is not None:
        params["seed"] = seed
    if nologo:
        params["nologo"] = "true"
    resp = requests.get(POLLINATIONS_URL.format(prompt=_encode_prompt(prompt)),
                        params=params, timeout=timeout)
    if resp.status_code == 429:
        raise RateLimited(resp.text[:200])
    resp.raise_for_status()
    return resp.content


def _extract_gemini_image(data):
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"])
    return None


def gen_gemini(prompt, api_key, model="gemini-2.5-flash-image", size=None, timeout=180):
    import requests

    resp = requests.post(
        GEMINI_URL.format(model=model),
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=timeout,
    )
    if resp.status_code == 429:
        raise RateLimited(resp.text[:200])
    resp.raise_for_status()
    return _extract_gemini_image(resp.json())


def make_backend(name, size, model=None, api_key=None, seed=None, nologo=False):
    """Return a callable prompt->bytes for the chosen backend."""
    model = model or DEFAULT_MODELS.get(name)
    if name == "pollinations":
        return lambda p: gen_pollinations(p, size=size, model=model, seed=seed, nologo=nologo)
    if name == "gemini":
        if not api_key:
            raise ValueError("missing GEMINI_API_KEY")
        return lambda p: gen_gemini(p, api_key=api_key, model=model, size=size)
    raise ValueError(f"unknown backend: {name}")


# --------------------------------------------------------------------------- #
# run loop
# --------------------------------------------------------------------------- #
def _save_png(img_bytes, out_path):
    from PIL import Image

    im = Image.open(BytesIO(img_bytes))  # raises on non-image (e.g. error HTML)
    im.save(out_path, "PNG")


def run(base_dir, generate=None, subdirs=None, force=False, dry_run=False,
        sleep=1.0, max_retries=3, log=print):
    base_dir = Path(base_dir)
    prompts = find_prompts(base_dir, subdirs)
    res = {"generated": [], "skipped": [], "failed": [], "planned": []}

    for pf in prompts:
        out = out_png_for(pf)
        rel = out.relative_to(base_dir).as_posix()
        if out.exists() and not force:
            res["skipped"].append(rel)
            continue
        if dry_run:
            res["planned"].append(rel)
            log(f"[dry-run] would generate {rel}")
            continue

        ok = False
        for attempt in range(max_retries):
            try:
                img = generate(prompt_text(pf))
                if not img:
                    raise RuntimeError("ไม่มีรูปใน response (อาจโดน safety block / quota หมด)")
                out.parent.mkdir(parents=True, exist_ok=True)
                _save_png(img, out)
                res["generated"].append(rel)
                log(f"[ok]  {rel}")
                ok = True
                break
            except RateLimited:
                wait = sleep * (attempt + 1) * 5
                log(f"[429] rate limited — รอ {wait:.0f}s ({attempt + 1}/{max_retries})")
                time.sleep(wait)
            except Exception as e:  # noqa: BLE001 — report and continue
                log(f"[err] {rel}: {e}")
                break
        if not ok:
            res["failed"].append(rel)
        time.sleep(sleep)

    log(f"\nสรุป: gen {len(res['generated'])} · ข้าม {len(res['skipped'])} "
        f"· ล้มเหลว {len(res['failed'])} · (dry-run {len(res['planned'])})")
    return res


def _resolve_subdirs(only_arg, want_all):
    if want_all:
        return ALL_SUBDIRS
    if only_arg:
        return [s.strip() for s in only_arg.split(",") if s.strip()]
    return DEFAULT_SUBDIRS


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate panel images from *.prompt.md (opt-in). Default backend: pollinations (free, no key).")
    sub = p.add_subparsers(dest="kind", required=True)

    pe = sub.add_parser("episode")
    pe.add_argument("ep", type=int)
    pe.add_argument("--slug", default=None)
    pe.add_argument("--root", default=".")

    pd = sub.add_parser("dir")
    pd.add_argument("path")

    for sp in (pe, pd):
        sp.add_argument("--backend", choices=["pollinations", "gemini"], default="pollinations")
        sp.add_argument("--model", default=None, help="override backend model (pollinations: flux/turbo; gemini: gemini-2.5-flash-image)")
        sp.add_argument("--size", default=None, help="WxH (default from config image_defaults.panel)")
        sp.add_argument("--seed", type=int, default=None, help="pollinations: fixed seed for reproducibility")
        sp.add_argument("--nologo", action="store_true", help="pollinations: request no watermark (needs account)")
        sp.add_argument("--only", default=None, help="comma list of subdirs (default: backgrounds,layouts3d)")
        sp.add_argument("--all", action="store_true", help="include 02_fishbone and refs too")
        sp.add_argument("--force", action="store_true")
        sp.add_argument("--dry-run", action="store_true")
        sp.add_argument("--sleep", type=float, default=1.0)
        sp.add_argument("--api-key", default=None, help="gemini only (else env GEMINI_API_KEY)")

    a = p.parse_args(argv)
    # Windows consoles default to a legacy codepage (e.g. cp874) that can't encode
    # '·' or some Unicode — force UTF-8 so logging never crashes.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    config = load_config()

    if a.kind == "episode":
        base = episode_dir(config, a.ep, a.slug, a.root)
        subdirs = _resolve_subdirs(a.only, a.all)
    else:
        base = Path(a.path)
        subdirs = _resolve_subdirs(a.only, a.all) if (a.only or a.all) else None

    size = parse_size(a.size) if a.size else parse_size(config["image_defaults"]["panel"])
    api_key = a.api_key or os.environ.get("GEMINI_API_KEY")

    if a.backend == "gemini" and not a.dry_run and not api_key:
        print(GEMINI_SETUP_HELP, file=sys.stderr)
        return 2

    generate = None if a.dry_run else make_backend(
        a.backend, size=size, model=a.model, api_key=api_key, seed=a.seed, nologo=a.nologo)
    log = print
    log(f"backend={a.backend} · size={size[0]}x{size[1]} · subdirs={subdirs or 'ALL (recursive)'}")
    run(base, generate=generate, subdirs=subdirs, force=a.force,
        dry_run=a.dry_run, sleep=a.sleep)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
