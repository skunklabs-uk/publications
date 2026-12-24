# SkunkLabs Publications

[Article archive](https://skunklabs-uk.github.io/publications/) · [RSS](https://skunklabs-uk.github.io/publications/feed.xml)

GitHub Pages serves the root of `main`. This repository is public. Only add material approved for public release.

## Update the archive

Each article lives at `<slug>/index.html`. Use one H1 and a local cover image in the same folder. The first image is the cover. An optional `preview.webp` is used on the home page instead of the full size image.

In `publications.json`, add the article slug, publication date (YYYY-MM-DD), platform name and optional HTTPS link. Use the date on that platform. Before an external publication, use the Pages date and "SkunkLabs" without a URL. After publication, update that record with the confirmed details.

Run `python3 tools/build.py` with Python 3.9 or later. It reads only listed articles, orders them newest first and rebuilds the article section in `index.html` and the RSS feed. Edit the surrounding page outside the entry markers. Run `python3 tools/build.py --check` to detect stale outputs. Preview with `python3 -m http.server 8000` and open [the layout review](tools/preview.html) through the server to check narrow screens. Commit the generated files with the article and metadata.

The site uses local [Inter fonts](assets/fonts/OFL.txt) and requires no client-side JavaScript.
