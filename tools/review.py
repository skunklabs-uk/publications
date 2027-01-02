"""Build only explicitly admitted public-review packages; never promote publications."""
import argparse
import json
import re
import struct
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from build import BASE, ROOT, article_details

STATUS = "Bozza pubblica — non approvata"


class EditorialHTML(HTMLParser):
    """Accept static editorial markup, not embeds, comments or arbitrary files."""
    tags = set("article h1 h2 h3 h4 h5 h6 p em strong a img ul ol li blockquote pre code table thead tbody tr th td hr br del sup sub".split())
    void = {"img", "hr", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.images = set()
        self.cover_alt = ""
        self.headings = 0

    def handle_starttag(self, tag, attrs):
        allowed = {"a": {"href", "title"}, "img": {"src", "alt", "title"}}.get(tag, set())
        if tag not in self.tags or len(dict(attrs)) != len(attrs) or set(dict(attrs)) - allowed:
            raise ValueError("Use static editorial HTML only, without private or active attributes")
        values = dict(attrs)
        if any(value is None for value in values.values()):
            raise ValueError("Editorial attributes need values")
        if tag == "article" and self.stack or tag != "article" and not self.stack:
            raise ValueError("Keep all editorial content inside one article")
        if tag == "a":
            url = urlsplit(values.get("href", ""))
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError("Review links must be public HTTPS URLs without credentials")
        if tag == "img":
            name = values.get("src", "")
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*\.(?:png|jpe?g|webp)", name, re.I):
                raise ValueError("Review images must be adjacent PNG, JPEG or WebP filenames")
            if not self.images:
                self.cover_alt = values.get("alt", "")
            self.images.add(name)
        if tag == "h1":
            self.headings += 1
        if tag not in self.void:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise ValueError("Unbalanced editorial HTML")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.void:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if data.strip() and not self.stack:
            raise ValueError("Keep all editorial text inside the article")

    def handle_comment(self, data):
        raise ValueError("Remove private/editorial comments before public review")

    def handle_decl(self, decl):
        raise ValueError("Declarations are not editorial content")

    def handle_pi(self, data):
        raise ValueError("Processing instructions are not editorial content")

    def unknown_decl(self, data):
        raise ValueError("Declarations are not editorial content")


def check_image(path):
    """Reject non-raster files and metadata containers that may carry private data."""
    data = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
        offset = 8
        while offset + 12 <= len(data):
            size = int.from_bytes(data[offset:offset + 4], "big")
            kind = data[offset + 4:offset + 8]
            offset += size + 12
            if kind not in {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"sRGB", b"gAMA", b"cHRM", b"pHYs"}:
                raise ValueError("Strip image metadata before public review")
            if kind == b"IEND" and size == 0 and offset == len(data):
                return
    elif suffix == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        offset = 12
        while offset + 8 <= len(data):
            kind, size = struct.unpack_from("<4sI", data, offset)
            if kind not in {b"VP8 ", b"VP8L", b"VP8X", b"ALPH", b"ANIM", b"ANMF"}:
                raise ValueError("Strip image metadata before public review")
            offset += 8 + size + size % 2
        if offset == len(data) and int.from_bytes(data[4:8], "little") + 8 == len(data):
            return
    elif suffix in {".jpg", ".jpeg"} and data[:2] == b"\xff\xd8":
        offset = 2
        while offset < len(data):
            if data[offset] != 255:
                break
            offset += 1
            while offset < len(data) and data[offset] == 255:
                offset += 1
            if offset >= len(data):
                break
            marker = data[offset]
            offset += 1
            if marker == 217 and offset == len(data):
                return
            if offset + 2 > len(data):
                break
            size = int.from_bytes(data[offset:offset + 2], "big")
            if size < 2 or offset + size > len(data):
                break
            if marker == 254 or 224 <= marker <= 239:
                payload = data[offset + 2:offset + size]
                if marker != 224 or len(payload) != 14 or not payload.startswith(b"JFIF\0") or payload[-2:] != b"\0\0":
                    raise ValueError("Strip image metadata and thumbnails before public review")
            offset += size
            if marker == 218:
                # Entropy data uses stuffed FF00 bytes and restart markers.
                while offset < len(data):
                    if data[offset] == 255 and offset + 1 < len(data):
                        following = data[offset + 1]
                        if following == 0 or 208 <= following <= 215:
                            offset += 2
                            continue
                        break
                    offset += 1
    raise ValueError("Invalid or unsupported raster image")


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Review packages must contain regular files, never symbolic links")


def frame(index, title, relative, path, body):
    masthead = index[index.index('<div class="sheet">'):index.index('</header>') + len('</header>')]
    masthead = masthead.replace('src="assets/', f'src="{relative}assets/').replace(
        'href="./"', f'href="{relative}"').replace('href="feed.xml"', f'href="{relative}feed.xml"')
    footer = index[index.index('<footer class="wrap">'):index.index('</footer>') + len('</footer>')]
    footer = re.sub(r'    <a href="#latest">.*?</a>\n', '', footer)
    return f'''<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>{escape(title)} — SkunkLabs</title>
  <link rel="canonical" href="{BASE}{path}">
  <link rel="icon" href="{relative}assets/skunklabs.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{relative}assets/archive.css?v=12">
  <link rel="stylesheet" href="{relative}assets/article.css?v=2">
  <link rel="stylesheet" href="{relative}assets/review.css?v=2">
</head>
<body>
  {masthead}
  <main class="wrap" tabindex="0">
    {body}
  </main>
  {footer}
  </div>
</body>
</html>
'''


def render():
    area = ROOT / "review"
    if area.is_symlink() or not area.is_dir():
        raise ValueError("Use the explicit review directory, never a linked source")
    manifest = area / "drafts.json"
    regular(manifest)
    records = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Review metadata must be an explicit array of packages")
    ids = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"id", "channel"}:
            raise ValueError("Review metadata contains only a public id and channel")
        identity = record["id"]
        if not isinstance(identity, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identity) or identity in ids:
            raise ValueError("Use unique stable public review IDs")
        if record["channel"] not in ("Medium", "LinkedIn"):
            raise ValueError("Review channels are Medium and LinkedIn only")
        ids.add(identity)
    if {p.name for p in area.iterdir()} - {"drafts.json", "index.html", *ids}:
        raise ValueError("Unlisted files or packages in public review area")
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    pages = {}
    entries = []
    for record in records:
        identity, channel = record["id"], record["channel"]
        folder = area / identity
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Missing review package or symbolic link")
        source = folder / "index.html"
        regular(source)
        raw = source.read_text(encoding="utf-8")
        if raw.count("<article>") != 1 or raw.count("</article>") != 1:
            raise ValueError("Each package needs exactly one editorial article")
        article = raw[raw.index("<article>"):raw.index("</article>") + len("</article>")]
        parser = EditorialHTML()
        parser.feed(article)
        parser.close()
        if parser.stack or parser.headings != 1 or not parser.images:
            raise ValueError("Review articles need one H1, a cover and balanced HTML")
        if {p.name for p in folder.iterdir()} != {"index.html", *parser.images}:
            raise ValueError("Only the editorial page and referenced images belong in a package")
        for name in parser.images:
            image = folder / name
            regular(image)
            check_image(image)
        title, cover = article_details(folder, article)
        banner = f'<p class="review-status"><strong>{STATUS}</strong><br>Canale: {channel}</p>'
        body = f'<div class="index-label" id="top"><a href="../">Bozze in revisione</a></div>\n    {banner}\n    {article}'
        pages[f"review/{identity}/index.html"] = frame(index, title, "../../", f"review/{identity}/", body)
        entries.append(f'''<li>
      <a class="review-cover" href="{identity}/" tabindex="-1"><img src="{identity}/{escape(cover)}" alt="{escape(parser.cover_alt)}" loading="lazy"></a>
      <div><h2><a href="{identity}/">{escape(title)}</a></h2><p>{STATUS} · Canale: {channel}</p></div>
    </li>''')
    listing = '<ul class="review-list">' + "\n".join(entries) + '</ul>' if entries else '<p class="review-empty">Nessuna bozza in revisione.</p>'
    body = f'''<div class="index-label" id="top"><a href="../">Publications</a></div>
    <h1 class="review-heading">Bozze in revisione</h1>
    <p class="review-status"><strong>{STATUS}</strong></p>
    <p>Testi e immagini condivisi per review pubblica. Non sono pubblicazioni definitive né approvazioni.</p>
    {listing}'''
    pages["review/index.html"] = frame(index, "Bozze in revisione", "../", "review/", body)
    return pages


def build(check=False):
    # Validate every package before writing any output.
    for name, content in render().items():
        target = ROOT / name
        if check:
            regular(target)
            if target.read_text(encoding="utf-8") != content:
                raise SystemExit(f"{name} needs regeneration. Run python3 tools/review.py")
        else:
            if target.is_symlink():
                raise ValueError("Review output must not be a symbolic link")
            target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Validate packages and fail on stale outputs")
    try:
        build(cli.parse_args().check)
    except (ValueError, OSError) as error:
        cli.error(str(error))
