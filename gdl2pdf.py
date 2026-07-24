#!/usr/bin/env python3
"""
gdl2pdf — download an image gallery via gallery-dl and combine it into a single PDF.

Intended for personal archival of content you already have legitimate access to
(public posts, or private/group content you can view with your own account).
See README.md for scope and limitations.
"""
import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image, UnidentifiedImageError
except ImportError:
    print("error: Pillow not installed. run: pip install Pillow --break-system-packages", file=sys.stderr)
    sys.exit(1)

CONFIG_DIR = Path.home() / ".config" / "gdl2pdf"
CONFIG_FILE = CONFIG_DIR / "gallery-dl.conf"
COOKIES_FILE = CONFIG_DIR / "cookies.txt"


def check_setup():
    problems = []
    if not CONFIG_DIR.exists():
        problems.append(f"config dir missing: {CONFIG_DIR}")
    if not CONFIG_FILE.exists():
        problems.append(f"config file missing: {CONFIG_FILE}")
    if subprocess.run(["which", "gallery-dl"], capture_output=True).returncode != 0:
        problems.append("gallery-dl not found in PATH. install: pip install gallery-dl --break-system-packages")
    if problems:
        print("setup incomplete:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        sys.exit(1)
    if not COOKIES_FILE.exists():
        print("note: no cookies file found, proceeding without authentication (public content only)")


def resolve_facebook_url(url):
    """Convert Facebook share-links and multi_permalinks URLs into the
    permalink format gallery-dl's extractor requires."""
    if "/share/p/" in url or "/share/r/" in url:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                url = resp.geturl()
        except urllib.error.URLError as e:
            print(f"error: could not resolve share link redirect: {e}", file=sys.stderr)
            print("open the link in a browser and pass the resolved post URL instead", file=sys.stderr)
            sys.exit(1)

    m = re.search(r"multi_permalinks=(\d+)", url)
    if m:
        group_m = re.search(r"/groups/(\d+)", url)
        if group_m:
            return f"https://www.facebook.com/groups/{group_m.group(1)}/permalink/{m.group(1)}/"

    if "/share/p/" in url or "/share/r/" in url:
        print("error: link is still an unresolved share link, gallery-dl cannot parse this format", file=sys.stderr)
        print("use the post permalink instead ('copy link' on the post, or a multi_permalinks URL)", file=sys.stderr)
        sys.exit(1)

    return url


def resolve_url(url):
    if "facebook.com" in url:
        return resolve_facebook_url(url)
    return url


def slugify(text, max_len=50):
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:max_len].strip("-") or "gallery"


def load_cookie_header():
    try:
        lines = COOKIES_FILE.read_text().splitlines()
    except OSError:
        return ""
    pairs = []
    for line in lines:
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            pairs.append(f"{parts[5]}={parts[6]}")
    return "; ".join(pairs)


def fetch_title(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0",
        "Cookie": load_cookie_header(),
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read(200_000).decode("utf-8", errors="ignore")
    except (urllib.error.URLError, TimeoutError):
        return None

    m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
    if not m:
        m = re.search(r"<title>([^<]+)</title>", html)
    if m:
        return m.group(1).strip()
    return None


def download(url, out_dir):
    out_path = Path(out_dir)
    try:
        out_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"error: cannot create output directory {out_dir}: {e}", file=sys.stderr)
        sys.exit(1)

    cmd = ["gallery-dl", "--config", str(CONFIG_FILE)]
    if COOKIES_FILE.exists():
        cmd += ["-o", f"cookies={COOKIES_FILE}"]
    cmd += [url, "-D", str(out_path)]
    try:
        result = subprocess.run(cmd)
    except FileNotFoundError:
        print("error: gallery-dl executable not found", file=sys.stderr)
        sys.exit(1)

    if result.returncode != 0:
        print(f"error: gallery-dl exited with code {result.returncode}", file=sys.stderr)
        print("common causes: expired/missing cookie, rate limit or checkpoint, unsupported url format", file=sys.stderr)
        sys.exit(1)

    files = list(out_path.iterdir())
    if not files:
        print(f"error: gallery-dl reported success but {out_dir} is empty", file=sys.stderr)
        sys.exit(1)


def natural_key(path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.name)]


def combine(input_dir, output_pdf):
    input_dir = Path(input_dir)
    exts = {".jpg", ".jpeg", ".png", ".webp"}
    files = sorted([p for p in input_dir.iterdir() if p.suffix.lower() in exts], key=natural_key)

    if not files:
        print(f"error: no image files found in {input_dir}", file=sys.stderr)
        sys.exit(1)

    images = []
    skipped = []
    for f in files:
        try:
            img = Image.open(f)
            img.load()
            images.append(img.convert("RGB"))
        except (UnidentifiedImageError, OSError) as e:
            skipped.append((f.name, str(e)))

    if skipped:
        print(f"warning: skipped {len(skipped)} unreadable file(s):", file=sys.stderr)
        for name, err in skipped:
            print(f"  - {name}: {err}", file=sys.stderr)

    if not images:
        print("error: no valid images to combine after filtering", file=sys.stderr)
        sys.exit(1)

    try:
        images[0].save(output_pdf, save_all=True, append_images=images[1:])
    except OSError as e:
        print(f"error: failed to write PDF {output_pdf}: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"combined {len(images)} images into {output_pdf}")
    if skipped:
        print(f"({len(skipped)} file(s) skipped, see warnings above)")


def main():
    parser = argparse.ArgumentParser(
        prog="gdl2pdf",
        description="download an image gallery via gallery-dl and combine it into a single pdf"
    )
    parser.add_argument("url", help="gallery/post URL (any site gallery-dl supports)")
    parser.add_argument("-d", "--dir", default=None, help="directory to download images into (default: auto-named from page title)")
    parser.add_argument("-o", "--output", default=None, help="output pdf filename (default: auto-named from page title)")
    args = parser.parse_args()

    check_setup()
    resolved = resolve_url(args.url)
    if resolved != args.url:
        print(f"resolved url: {resolved}")

    if args.dir is None or args.output is None:
        title = fetch_title(resolved)
        if title:
            slug = slugify(title)
            print(f"detected title: {title!r} -> using slug '{slug}'")
        else:
            slug = "gallery"
            print("could not detect page title, using generic name 'gallery'")

    out_dir = args.dir or f"{slug}_images"
    out_pdf = args.output or f"{slug}.pdf"

    download(resolved, out_dir)
    combine(out_dir, out_pdf)


if __name__ == "__main__":
    main()
