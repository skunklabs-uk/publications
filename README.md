# SkunkLabs Publications

[Article archive](https://skunklabs-uk.github.io/publications/) · [RSS](https://skunklabs-uk.github.io/publications/feed.xml)

GitHub Pages serves the root of `main`. This repository is public. Only add material approved for public release.

The repository owner authorized a standing [RFC-0001 §8 exception](https://github.com/skunklabs-uk/agent-os/blob/main/rfcs/POLICY-github-actions-costs.md) on 2026-12-24 for the native `pages-build-deployment` workflow on `ubuntu-latest` only. GitHub manages the runner for automatic publication from `main`. The exception applies only while `skunklabs-uk/publications` is public and standard runner minutes are free. It does not authorize automatic retries or other workflows.

## Update the archive

Each article lives at `<slug>/index.html`. Edit the content inside `<article>`; the build regenerates the surrounding page body using the archive header, drafting desk and footer. Use one H1 and a local cover image in the same folder. The first image inside the article is the cover. An optional `preview.webp` is used on the home page instead of the full size image.

In `publications.json`, add the article slug, publication date (YYYY-MM-DD), platform name and optional HTTPS link. Use the date on that platform. Before an external publication, use the Pages date and "SkunkLabs" without a URL. After publication, update that record with the confirmed details.

Run `python3 tools/build.py` with Python 3.9 or later. It reads only listed articles, orders them newest first and rebuilds the article section in `index.html` and the RSS feed. Edit the surrounding page outside the entry markers. Run `python3 tools/build.py --check` to detect stale outputs. Preview with `python3 -m http.server 8000` and open [the layout review](tools/preview.html) through the server to check narrow screens. Commit the generated files with the article and metadata.

The site uses local [Inter fonts](assets/fonts/OFL.txt) and requires no client-side JavaScript.

## Export a new article from Markdown

Run the following command from a clean checkout of this repository. It requires Python 3.9+ and Pandoc. ImageMagick 7 is optional for generating a lighter cover preview.

```sh
python3 tools/export.py ../approved/article.md --slug article-slug --date 2026-12-24
python3 tools/build.py --check
```

Choose the real source, slug and publication date. Begin with a single H1, an optional italic subtitle and the cover image, each separated by a blank line. Keep image references to simple adjacent PNG, JPEG or WebP filenames. Review all links and images for public release. The command renders the selected file and copies its referenced images only. It refuses to overwrite an existing article.

For an article already published elsewhere, pass `--platform Medium --url https://...` with its actual platform and URL. Otherwise use the Pages URL to import the published copy into Medium, review headings, images, code and tables, then update the publication metadata as above. The exporter removes whitespace between headings and the following block for import testing.

The exporter changes local files only. Review and commit the new folder, index, feed and catalog together. The Pages workflow deploys changes to `main` automatically. Publishing on third-party platforms remains manual.
