# Ecosystem link data

The catalog and API Playground use the ordered link data from
[sipyourdrink-ltd/design](https://github.com/sipyourdrink-ltd/design).
`design.lock.json` records the source revision, source path, local path, SHA-256
and Apache-2.0 attribution. The original data is copied without modification;
labels for Russian, Simplified Chinese and Hindi remain in `src/i18n`.

`npm run build` runs `npm run check:design` before changing generated output.
The check rejects changed bytes, unknown products, reordered or repeated rows,
unexpected fields and destinations outside the three approved HTTPS URLs.
It requires no network access. A failed source check leaves the previous build
in place. The shared Astro component excludes Yople and renders the two remaining
links in source order in both layouts. No browser script or cross-site request is
needed to display them.

To update, select a reviewed design commit, copy `v1/blocks/ecosystem.json` from
that exact revision, and update the revision and hash in the lock together.
Run the source check, build, `npm test`, and `python -B tests/browser_ecosystem.py`
with the repository's Python test dependencies and Playwright installed.
`scripts/notices.mjs` includes the pinned source and attribution in the served
`THIRD-PARTY.txt`; the distribution retains its Apache-2.0 license in `LICENSE`.
