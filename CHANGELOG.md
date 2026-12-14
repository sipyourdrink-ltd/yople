# What’s new in Yople

## v1.3.1 · 14 December 2026

- **Find the same records online and offline.** The portable MCP `search_library` now follows the website and hosted API's search rules, including exact IDs, prefixes, language aliases and explicitly labeled fallback matches. Responses include the catalog snapshot. For example, a graph search for `harvest` selects Harvest Network consistently.
- **Keep the offline path self-contained.** The adapter continues to run with Python and the existing MCP dependency. Cross-runtime regression checks compare the actual offline adapter with the hosted search implementation. The separate legacy `search_workflows` ranking and its published regression examples retain their existing contract.

## v1.3.0 · 14 December 2026

- **Bring Yople into a compatible agent client.** The [portable Agent Plugins package](https://yople.org/yople-agent-plugin.zip) combines the existing read-only hosted MCP connection with a small skill: find a relevant workflow, read its sources and graph, then open or copy it. Installation does not run a workflow or start a second catalog service.
- **Choose a documented client path.** The [setup guide and client matrix](docs/agent-plugins.md) separate support in client documentation, account eligibility and actual installation/tool-call evidence. Existing API and offline ZIP/stdio access remain explicit fallbacks. Unsupported or untested clients are labeled.
- **Pin and verify the package.** Root manifests use the published Agent Plugins 1.0 schemas. Builds check the canonical skill, package boundaries, catalog snapshot and deterministic archive; release checksums and provenance include the plugin ZIP. The catalog snapshot, REST contract and MCP server versions are unchanged.

## v1.2.0 · 14 December 2026

- **Explore the API in one workspace.** The [Playground](https://api.yople.org/) starts with a ready-to-run search. Edit parameters, inspect records, bundles and parallel graph plans, or copy cURL, Python, JavaScript and Rust. Yople remains read-only and keyless.
- **Keep your working context.** Drafts, saved requests and bounded history stay in your browser. Undo/redo, cancellation, visible status, keyboard shortcuts and light/dark display preferences work on desktop and mobile in English, Russian, Simplified Chinese and Hindi. Credentials stay in tab memory; recognized secret fields use placeholders in persistence and exports.
- **Bring a request without running it.** Import one cURL command or an OpenAPI 3.0/3.1 document. External HTTPS requests run directly from the browser when the server permits CORS. Unsupported formats and size limits are explicit; Yople supplies no universal proxy.
- **Verify the delivered interface.** The build checks its generated Orval client against the Worker contract. Chromium scenarios and accessibility checks run in CI, and verified Worker modules are archived with their source revision and checksums. [Implementation and verification notes](docs/playground.md).
- Catalog snapshot and API/schema versions retain their independent lifecycles. This feature adds the hosted Playground; the portable ZIP remains the local catalog and MCP adapter.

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
