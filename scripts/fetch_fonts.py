import argparse
import sys
import urllib.request
from pathlib import Path

FONT_URL = (
    "https://github.com/google/fonts/raw/main/ofl/notosansthai/"
    "NotoSansThai%5Bwdth%2Cwght%5D.ttf"
)
DEST = Path("assets/fonts/NotoSansThai-Regular.ttf")


def fetch(url=FONT_URL, dest=DEST):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"downloaded {dest}")
        return dest
    except Exception as exc:  # offline / blocked
        print(f"could not download font ({exc}).")
        print(f"manual: download Noto Sans Thai and save to {dest}")
        return None


def main(argv=None):
    p = argparse.ArgumentParser(description="Download Noto Sans Thai (best effort)")
    p.add_argument("--url", default=FONT_URL)
    p.add_argument("--dest", default=str(DEST))
    a = p.parse_args(argv)
    fetch(a.url, a.dest)


if __name__ == "__main__":
    main(sys.argv[1:])
