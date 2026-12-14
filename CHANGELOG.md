# What’s new in Yople

## v1.1.0 · 14 December 2026

- **Keep your place when browsing by keyboard.** Activating “Show more” moves focus to the first new workflow, including the last batch. Field borders are easier to see, and directory filters keep a visible focus indicator in forced colors.
- **Choose how to search.** The [privacy notice](https://yople.org/privacy) distinguishes local catalog searches from documentation result URLs and explains saved language and theme preferences.
- **Build the portable reader from a clean checkout.** The [README](README.md#build-the-portable-reader-separately) separates standard-library checks, optional MCP dependencies and hosted catalog tests.
- Update the SVG build dependency to the patched css-what 8.1.0. The generated catalog and API bytes are unchanged by this dependency correction.

- [Atlas](docs/atlas.md) adds 150 offline checks. Try a bus timetable, an audio edit or a rainfall report. Each example has a discrepancy, a comparison and an incomplete input that stops the check.

- [Separate fuzzy translations from missing messages](https://yople.org/workflows/fuzzy-translation-review) and [compare EPUB reading order with an editorial list](https://yople.org/workflows/epub-spine-resolution). Both checks run offline on fictional metadata.
- Check a [JSON export for undeclared fields](https://yople.org/workflows/review-export-field-boundary) before sending it for review, or [reconcile overlapping folder counts](https://yople.org/workflows/inventory-root-overlap) without opening a directory. The [current library](https://yople.org/yople.zip) has 378 workflows and 390 scenarios. Both exercises include fictional inputs, a control and a separate answer key.

## v1.0.0 · 13 December 2026

- **Download a specific version.** Every stable release includes checksums, an offline library, the skill, a press kit and a data-only npm package. [See the verification guide](docs/releases.md).

- **Find a workflow in Russian.** Longer questions can now get an extra suggestion when the catalog recognizes the task. Try “Проверить порядок книг на полке и найти нарушения” in [search](https://yople.org/ru/). Partial matches are labeled. [Search update](https://github.com/sipyourdrink-ltd/yople/pull/14)
- **Check a collection.** Try the new exercises for [shelf order](https://yople.org/workflows/shelf-order-breaks), [museum labels](https://yople.org/workflows/accession-label-reuse) and [archive filing codes](https://yople.org/workflows/archive-folder-filing). Each has fictional records and a separate answer key.
- **Practice as a small team.** The [offline library](https://yople.org/yople.zip) includes 30 more exercises for tasks such as [finding a cycle in Jira blockers](https://yople.org/workflows/jira-ticket-blocker-cycle). The catalog now has 224 workflows.
- **Suggest a workflow.** Use the link beside the directory on any of the four homepages. The suggestion goes to a public GitHub issue, so leave out private information.
- **Identify a site build.** The short code in the footer opens the exact GitHub commit behind that page. The adjacent link opens these notes as they were when the site was built.
