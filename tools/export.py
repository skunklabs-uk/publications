"""Export a single approved Markdown article into a new Pages directory."""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from html import escape, unescape
from pathlib import Path

from build import BASE, ROOT, article_details, build, metadata


def export(source, record):
    slug, *_ = metadata(record)
    catalog = ROOT / "publications.json"
    previous = catalog.read_text(encoding="utf-8")
    records = json.loads(previous)
    target = ROOT / slug
    if target.exists() or any(item["slug"] == slug for item in records):
        raise ValueError(f"{slug} already exists. Edit its metadata or choose a new slug.")
    if source.suffix.lower() != ".md" or not source.is_file():
        raise ValueError("Select one approved Markdown file")
    raw = source.read_text(encoding="utf-8-sig")
    if "<!--" in raw or raw.lstrip().startswith("---"):
        raise ValueError("Remove editorial comments and front matter before export")
    body = subprocess.run(
        ["pandoc", "--from=gfm-raw_html", "--to=html5", "--wrap=none", "--no-highlight"],
        input=raw, encoding="utf-8", capture_output=True, check=True,
    ).stdout
    if body.count("<h1") != 1 or not re.match(
        r'^<h1\b.*?</h1>\s*(?:<p><em>.*?</em></p>\s*)?<p><img ', body
    ):
        raise ValueError("Start with one H1, an optional italic subtitle, then the cover")
    # Keep headings adjacent to their next block. Never collapse whitespace inside code.
    body = re.sub(r"(</h[1-6]>)\s+(?=<)", r"\1", body)
    images = [unescape(src) for src in re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)]
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        staging = Path(temp) / slug
        staging.mkdir()
        for name in set(images):
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*\.(?:png|jpe?g|webp)", name, re.I):
                raise ValueError(f"Only adjacent PNG, JPEG or WebP images are supported: {name}")
            path = source.parent / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Missing image or symbolic link: {name}")
            shutil.copyfile(path, staging / name)
        page = staging / "index.html"
        title, cover = article_details(staging, body)
        if shutil.which("magick") and not (staging / "preview.webp").exists():
            subprocess.run(["magick", str(staging / cover), "-strip", "-resize", "1230x>",
                            "-quality", "88", str(staging / "preview.webp")], check=True)
        url = f"{BASE}{slug}/"
        page.write_text(f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{url}">
  <link rel="icon" href="../assets/skunklabs.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../assets/archive.css?v=12">
  <link rel="stylesheet" href="../assets/article.css?v=2">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:image" content="{url}{escape(cover)}">
</head>
<body><main><article>{body}</article></main></body>
</html>
''', encoding="utf-8")
        staging.rename(target)
    try:
        catalog.write_text(json.dumps([record, *records], ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
        build()
    except Exception:
        catalog.write_text(previous, encoding="utf-8")
        shutil.rmtree(target)
        raise
    print(f"Prepared {slug}/, publications.json, index.html and feed.xml. Review before committing.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--slug", required=True)
    cli.add_argument("--date", required=True)
    cli.add_argument("--platform", default="SkunkLabs")
    cli.add_argument("--url")
    opts = cli.parse_args()
    record = dict(slug=opts.slug, date=opts.date, platform=opts.platform)
    if opts.url:
        record["url"] = opts.url
    try:
        export(opts.source, record)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        cli.error(getattr(error, "stderr", None) or str(error))
