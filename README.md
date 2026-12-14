# garp-website

Source of https://www.garp.co.in, the website of G A R P & Associates, Chartered Accountants.

- `content/` holds the text of every page (Markdown); `tools/build.py` builds `public/` from it. How to add an
  insight or an opening: `docs/EDITING.md`.
- `public/` is exactly what is published.
- A merge into `main` publishes it to AWS S3 + CloudFront through the "Publish website" action.
- The one-time move off webhostbox: `docs/MOVE_TO_AWS.md`. Guide for changes: `CLAUDE.md`.
