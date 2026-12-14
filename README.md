# garp-website

Source of https://www.garp.co.in, the website of G A R P & Associates, Chartered Accountants.

- `public/` is exactly what is published.
- A merge into `main` publishes it to AWS S3 + CloudFront through the "Publish website" action.
- The one-time move off webhostbox: `docs/MOVE_TO_AWS.md`. Guide for changes: `CLAUDE.md`.
