# SkunkLabs Publications

[Article archive](https://skunklabs-uk.github.io/publications/) · [RSS](https://skunklabs-uk.github.io/publications/feed.xml)

GitHub Pages serves the root of `main`. This repository and its Git history are public. Only add material authorized for public release. Public-review drafts have a separate, limited authorization below; they are not approved publications.

The repository owner authorized a standing [RFC-0001 §8 exception](https://github.com/skunklabs-uk/agent-os/blob/main/rfcs/POLICY-github-actions-costs.md) on 2026-12-24 for the native `pages-build-deployment` workflow on `ubuntu-latest` only. GitHub manages the runner for automatic publication from `main`. The exception applies only while `skunklabs-uk/publications` is public and standard runner minutes are free. It does not authorize automatic retries or other workflows.

## Update the archive

Each article lives at `<slug>/index.html`. Edit the content inside `<article>`; the build regenerates the surrounding page body using the archive header, drafting desk and footer. Use one H1 and a local cover image in the same folder. The first image inside the article is the cover. An optional `preview.webp` is used on the home page instead of the full size image.

In `publications.json`, add the article slug, publication date (YYYY-MM-DD), platform name and optional HTTPS link. Use the date on that platform. Before an external publication, use the Pages date and "SkunkLabs" without a URL. After publication, update that record with the confirmed details.

Run `python3 tools/build.py` with Python 3.9 or later. It reads only listed articles, orders them newest first and rebuilds the article section in `index.html` and the RSS feed. Edit the surrounding page outside the entry markers. Run `python3 tools/build.py --check` to detect stale outputs. Preview with `python3 -m http.server 8000` and open [the layout review](tools/preview.html) through the server to check narrow screens. Commit the generated files with the article and metadata.

The site uses local [Inter fonts](assets/fonts/OFL.txt) and requires no client-side JavaScript.

## Public review of new proposals

[Bozze in revisione](https://skunklabs-uk.github.io/publications/review/) is the single public-review area for new Medium and LinkedIn proposals. It is separate from the definitive archive, `publications.json` and RSS. An empty area is intentional: do not populate it with examples or historical proposals.

**Private intake:** T07 collects packages for both channels and sends them to the Director through private Orca. Include the channel (`Medium` or `LinkedIn`), one stable **public** ID, the exact version of the editorial text and its adjacent images, and explicit authorization to expose that version for public review. Internal task/run/session identifiers, private notes, research, review comments, logs, analytics and historical copies are not part of this package. The Director admits only the deliberately selected editorial text and images; never scan a private repository or historical drafts for candidates. Preserve the existing complete private delivery and the authoritative editorial registers.

For an admitted package:

1. Add its public ID and channel to the explicit array in `review/drafts.json`. Each record has exactly the fields `id` and `channel`. IDs use lowercase letters, digits and hyphens; choose a public label, not an internal identifier.
2. Put only its editorial `<article>…</article>` in `review/<id>/index.html`, with one H1 and a local cover. Copy only referenced, authorized PNG, JPEG or WebP images into that same directory. Use simple adjacent filenames. Strip embedded metadata before admission and visually inspect every image. Do not copy the full working draft with its brief, research or review sections.
3. Run `python3 tools/review.py`, `python3 tools/build.py --check` and `python3 tools/review.py --check`. Preview the home → review → draft route with the existing HTTP preview. For an update, replace the text/images under the same ID: `review/<id>/` remains unchanged. Remove obsolete images rather than retaining old versions.
4. Review the exact public diff and every outgoing commit before pushing the scoped PR. The generator rejects unlisted packages, extra files, symlinks, comments, active HTML, nonlocal images, local-file links and image metadata containers. These checks cannot decide whether prose, HTTPS links, image pixels or an ID are authorized for disclosure: the Director must check those against the private package. `noindex` is not access control. Everything committed, including superseded revisions, remains public in Git history.
5. Obtain independent review on the exact head and release authorization before merge. Use the existing `main` / root Pages release only, without workflow changes or automatic reruns. Verify the served home, review index and any admitted draft URL after deployment.

The review generator reuses the archive layout and article metadata parser without modifying the pinned `build.py` / `export.py` used by the definitive private release. Run both ordinary and review checks before each relevant release; neither command promotes a draft. Keep review IDs out of `publications.json` and published lists.

Every review page visibly says **«Bozza pubblica — non approvata»** and names its channel. Public review does not grant `Approved`, `Scheduled` or `Published` status, update the definitive archive or registers, or authorize publication on Medium/LinkedIn. Final publication still requires Ignazio's explicit approval of the exact final text and the existing final-release process. There is no automatic promotion from review.

## Export a new article from Markdown

Run the following command from a clean checkout of this repository. It requires Python 3.9+ and Pandoc. ImageMagick 7 is optional for generating a lighter cover preview.

```sh
python3 tools/export.py ../approved/article.md --slug article-slug --date 2026-12-24
python3 tools/build.py --check
```

Choose the real source, slug and publication date. Begin with a single H1, an optional italic subtitle and the cover image, each separated by a blank line. Keep image references to simple adjacent PNG, JPEG or WebP filenames. Review all links and images for public release. The command renders the selected file and copies its referenced images only. It refuses to overwrite an existing article.

For an article already published elsewhere, pass `--platform Medium --url https://...` with its actual platform and URL. Otherwise use the Pages URL to import the published copy into Medium, review headings, images, code and tables, then update the publication metadata as above. The exporter removes whitespace between headings and the following block for import testing.

The exporter changes local files only. Review and commit the new folder, index, feed and catalog together. The Pages workflow deploys changes to `main` automatically. Publishing on third-party platforms remains manual.
