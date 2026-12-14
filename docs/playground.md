# API Playground

[Open the Playground](https://api.yople.org/). The initial search needs one **Run** click or **Cmd/Ctrl+Enter**. Nothing is sent on load. The same application is available from the main site at `/playground`, with explicit English, Russian, Simplified Chinese and Hindi routes.

## Implementation

The Astro pages hydrate one React island. Native Button and Input components adapted from shadcn/ui use Yople's fonts, colors and scoped styles; their pinned MIT source and attribution are in `src/components/playground/NOTICE.md` and the generated `THIRD-PARTY.txt`. No account, hosted builder or runtime design service is required.

`api/schema.mjs` is the source for the operation catalog, parameter constraints and response expectations. Orval 8.53.0 generates the Yople URL serializers. `npm run check:playground` compares fresh output with the committed client before each build. Run `npm run generate:playground` after an intentional contract change. The repository root `openapi.json` describes the separate static catalog, not this API.

The browser controller owns validation, cancellation, timeout, explicit execution, request history and origin-bound credentials. The generated client contributes URL serialization only. Imported APIs use the same validated request model and native Fetch with CORS, omitted cookies, no referrer and no redirects. No external operation runs during import, restore, editing or reload. Loading an OpenAPI URL fetches that description only.

The API Worker mirrors a fixed allowlist of this repository's Pages HTML and hashed assets for its browser landing page. It does not proxy imported requests. JSON API routes retain their existing CORS, cache behavior, read-only methods and 60 requests/minute/IP/location limiter. Frontend assets do not consume API request quota. Only Playground delivery routes receive the HTTPS `connect-src` policy needed for explicitly imported external APIs.

## Bounds and recovery

- OpenAPI 3.0.x and 3.1.x JSON/YAML: at most 512 KiB, 128 operations, 64 fields, bounded depth and node count. Only local `$ref` references are resolved; unsupported parameter serialization, OAuth flows and other unsupported structures are rejected explicitly.
- One literal cURL request: at most 64 KiB. The parser never invokes a shell or evaluates substitutions. Unsupported flags are errors rather than ignored instructions.
- Request bodies: 64 KiB. Responses: 1 MiB decoded, with a smaller rendered preview. Copy/download exposes the complete received body when it is within the receive limit. For larger responses, use the exported request in a local client.
- Timeout: 15 seconds. There are no automatic retries. `Retry-After` blocks the affected origin until the stated time; cancellation stops local waiting and does not promise server rollback.
- Up to 30 history entries, 25 saved requests and 30 undo frames; persisted state is capped at 1 MiB. Response bodies and imported descriptions are not persisted. After reload, an imported request remains editable as a custom request.
- Secrets are kept in memory for their exact origin and authentication binding. Saved, exported and undo state uses placeholders for recognized credential fields. Arbitrary free-text secret detection is not guaranteed. Forgetting a secret does not restore it through undo.

## Verification matrix

| Requirement | Implementation | Verification |
|---|---|---|
| All 22 Yople operations and exact constraints | Shared API contract + generated URLs | `playground-core.test.mjs`, `playground-codegen.test.mjs`, API tests |
| Search, record, plan, bundle, paging and snapshots | Semantic result viewer | Chromium Worker fixtures and explicit live smoke |
| Import, editor, four exports and undo/redo | One masked request model | Native unit tests, export syntax checks, browser scenarios |
| Secrets and state restoration | Separate in-memory vault; bounded persistence | Synthetic credentials, origin change, reload and quota tests |
| Cancellation, late replies and HTTP errors | AbortController + active-request identity | Synthetic error, timeout and delayed response tests |
| Desktop/mobile, keyboard and themes | Scoped CSS and native semantics | Chromium, axe, Lighthouse and manual keyboard/AX inspection |
| Existing routes and deployment contract | Fixed Pages mapping + route-specific CSP | Routing, hosted link inventory and reproducible build gates |

Run the existing checks first, then the browser suite:

```sh
npm ci --ignore-scripts
python3 -m pip install -r requirements-test.txt -r docs-site/requirements.txt
npm run build
npm test
python3 -m pip install playwright==1.62.0
python3 -m playwright install chromium
python3 -B tests/browser_playground.py
```

The browser suite launches its own local preview and bundled Worker fixture. It never loads an external API or executes a production mutation. Automated accessibility checks supplement keyboard and accessibility-tree inspection; they are not a WCAG certification or proof of native screen-reader speech output.
