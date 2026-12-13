# Press kit sources

The website build writes `dist/press/` after sealing the offline library. Only the explicit entries in `scripts/press.py` go into the press archive. The generated page and downloaded notes use the same copy. The language files are readable as plain Markdown. The studio mailbox comes from the existing site notices.

## Source of each fact

| Item | Source |
| --- | --- |
| Kinds and unique public records | Built library.json |
| Scenario count | Built index.json |
| Repository, remote endpoint and MCP version | server.json |
| General studio contact | static/legal/index.html |
| Press descriptions | copy.json |
| Screen captions, revision and date | screens.json |

## Artwork provenance

The capture revision is [53270b4](https://github.com/sipyourdrink-ltd/yople/tree/53270b4db7b76847c6252ff5bd0ee32ca46d0de5).

- The wordmark is the site's existing masthead link in Layout.astro. Chromium rendered it at desktop width with the bundled Source Serif 4 at weight 650, 33.6 CSS pixels and the existing 32px symbol. Export bounds are 158 by 62 CSS pixels including clear space. The PNG uses six pixels per CSS pixel on white. The SVG is a vector print export through pdftocairo with the white page removed and the viewBox cropped to those bounds. It contains no external font reference.
- The small symbol is the exact site favicon. The reversed symbol is a square view of the white mark and rust background in ui/social.svg. The build extracts the existing geometry.
- Desktop shows the complete Harvest Network graph at 1440 × 1280. Mobile shows the home page at 390 × 820 and 2× density. Both are lossless WebP exports of the built site with no browser chrome. Keep the original capture revision and snapshot until the screenshots are replaced.
- The mobile screen includes [the Tenniel illustration](../docs/artwork.md). Refer permission questions to the studio and keep current attribution and notices intact.

## Staging checks

Use the main build instructions, then run `npm test` and `python3 scripts/verify_dist.py`. Open `/press/` with `npm run preview`. Exercise both language links, the two source examples and the download. Check the archive against its detached digest, then check the extracted files with `sha256sum -c SHA256SUMS`. The site Worker handles the trailing slash and legacy aliases. Its route change is a separate deployment step from Pages.
