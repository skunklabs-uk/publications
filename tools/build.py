"""Generate the static archive and RSS feed from the explicit publication list."""
import argparse
import datetime as dt
import json
import re
from email.utils import format_datetime
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as xml

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://skunklabs-uk.github.io/publications/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def metadata(record):
    slug = record["slug"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in {"assets", "tools"}:
        raise ValueError(f"Invalid article path: {slug}")
    date = dt.date.fromisoformat(record["date"])
    platform = record["platform"].strip()
    url = record.get("url")
    if not platform or (url and (urlsplit(url).scheme != "https" or not urlsplit(url).hostname)):
        raise ValueError(f"Invalid platform or URL for {slug}")
    return slug, date, platform, url


def article_details(folder, html):
    heading = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.S)
    image = re.search(r'<img\b[^>]*\bsrc="([^"]+)"', html)
    if not heading or not image:
        raise ValueError(f"{folder.name} needs a title and a cover")
    title = unescape(re.sub(r"<[^>]+>", "", heading[1])).strip()
    cover = unescape(image[1])
    if not title or Path(cover).name != cover or not (folder / cover).is_file():
        raise ValueError(f"Missing title or local cover in {folder.name}")
    return title, cover


def byline(date, platform, url):
    css = "platform medium" if platform == "Medium" else "platform"
    label = '<span class="symbol" aria-hidden="true"></span>' + escape(platform)
    if url:
        label = f'<a class="{css}" href="{escape(url)}">{label}<span class="out" aria-hidden="true"></span></a>'
    else:
        label = f'<span class="{css}">{label}</span>'
    when = f"{date.day:02} {MONTHS[date.month-1]} {date.year}"
    return f'''<div class="meta"><time datetime="{date}">{when}</time>
            {label}
          </div>'''


def entry(slug, date, platform, url, title, preview, first):
    loading = 'fetchpriority="high"' if first else 'loading="lazy"'
    anchor = ' id="latest"' if first else ''
    return f'''        <li{anchor}>
        <a class="artwork" href="{slug}/" aria-label="{escape(title)}" tabindex="-1">
          <img alt="" src="{slug}/{escape(preview)}" {loading}>
        </a>
        <div class="info">
          {byline(date, platform, url)}
          <h2><a href="{slug}/">{escape(title)}</a></h2>
          <a class="read" href="{slug}/" aria-label="Read article: {escape(title)}">Read article <span class="arrow" aria-hidden="true"></span></a>
        </div>
        </li>'''


def render():
    records = json.loads((ROOT / "publications.json").read_text(encoding="utf-8"))
    rows = sorted(map(metadata, records), key=lambda r: r[1], reverse=True)
    if not rows or len(set(r[0] for r in rows)) != len(rows):
        raise ValueError("Provide at least one entry and use unique slugs")
    rss = xml.Element("rss", {"version": "2.0", "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = xml.SubElement(rss, "channel")
    xml.SubElement(channel, "title").text = "SkunkLabs Publications"
    xml.SubElement(channel, "link").text = BASE
    xml.SubElement(channel, "description").text = "Field notes on software, hardware and AI."
    xml.SubElement(channel, "atom:link", href=BASE + "feed.xml", rel="self", type="application/rss+xml")
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    index = re.sub(r"© [0-9]{4} SkunkLabs", f"© {rows[0][1].year} SkunkLabs", index)
    masthead = index[index.index('<div class="sheet">'):index.index('</header>') + len('</header>')]
    masthead = masthead.replace('src="assets/', 'src="../assets/').replace(
        'href="./"', 'href="../"').replace('href="feed.xml"', 'href="../feed.xml"')
    footer = index[index.index('<footer class="wrap">'):index.index('</footer>') + len('</footer>')]
    footer = re.sub(r'    <a href="#latest">.*?</a>\n', '', footer)
    pages = {}
    articles = []
    for slug, date, platform, url in rows:
        folder = ROOT / slug
        page = (folder / "index.html").read_text(encoding="utf-8")
        head = page[:page.index("<body")]
        article = page[page.index("<article>"):page.index("</article>") + len("</article>")]
        title, cover = article_details(folder, article)
        pages[f"{slug}/index.html"] = f'''{head}<body>
  {masthead}
  <main class="wrap" tabindex="0">
    <div class="index-label" id="top"><a href="../">Publications</a></div>
    {byline(date, platform, url)}
    {article}
  </main>
  {footer}
  </div>
</body>
</html>
'''
        preview = "preview.webp" if (folder / "preview.webp").is_file() else cover
        articles.append(entry(slug, date, platform, url, title, preview, not articles))
        item = xml.SubElement(channel, "item")
        xml.SubElement(item, "title").text = title
        xml.SubElement(item, "link").text = BASE + slug + "/"
        xml.SubElement(item, "guid").text = BASE + slug + "/"
        stamp = dt.datetime.combine(date, dt.time(), tzinfo=dt.timezone.utc)
        xml.SubElement(item, "pubDate").text = format_datetime(stamp, usegmt=True)
        xml.SubElement(item, "category").text = platform
    xml.indent(rss)
    feed = xml.tostring(rss, encoding="utf-8", xml_declaration=True).decode() + "\n"
    start, end = "      <!-- entries:start -->", "      <!-- entries:end -->"
    if index.count(start) != 1 or index.count(end) != 1 or index.index(start) >= index.index(end):
        raise ValueError("Missing or invalid archive markers")
    index = "\n".join([index.split(start)[0] + start, *articles, end + index.split(end)[1]])
    return {**pages, "index.html": index, "feed.xml": feed}


def build(check=False):
    for name, content in render().items():
        target = ROOT / name
        if check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise SystemExit(f"{name} needs regeneration. Run python3 tools/build.py")
        else:
            target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on stale outputs without writing")
    build(parser.parse_args().check)
