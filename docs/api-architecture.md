# Public API selection and release

## Reuse decision · 2026-12-13

A GitHub search across Workers routing, Hono, itty-router and OpenAPI/Zod returned 51 hits, 49 unique repositories. We compared the following five upstream projects and their published packages. This is a shortlist of implementation options. It measures neither usage nor relative throughput.

| Project | Package reviewed | License | Fit for Yople |
| --- | --- | --- | --- |
| [itty-router](https://github.com/kwhitley/itty-router) | 5.0.24 | MIT | Selected. Fetch-style routing for one ES module, with request validation kept next to the limits. |
| [Hono](https://github.com/honojs/hono) | 5.0.2 | MIT | Consider for shared middleware if the API grows beyond catalog reads. |
| [Chanfana](https://github.com/cloudflare/chanfana) | 3.7.0 | MIT | OpenAPI generation and runtime validation are useful for more complex request bodies. |
| [Winterspec](https://github.com/tscircuit/winterspec) | 0.0.114 | MIT | Typed file routes would require changing our build and route organization. |
| [zod-to-openapi](https://github.com/asteasolutions/zod-to-openapi) | 9.2.0 | MIT | A good fit for projects already maintaining Zod models. Our inputs are short query strings and IDs. |

Yople uses the installed router, includes its license in the module and generates concrete OpenAPI paths from one collection map. The tests run the bundled artifact and cover every public record, each advertised operation, related references, limits, invalid inputs and representation negotiation.

## Operating envelope

- Only records named in the generated public library are packaged. Build-time SHA-256 checks bind each record to its source bytes. The API reads an in-memory snapshot. No external calls, database, model, writable store, credentials or private origin are required. Answer keys remain separate.
- GET and HEAD retrieve reference data. OPTIONS supports CORS. The search has a finite index and accepts literal terms. The bundle traverses direct references only. The plan returns existing schedule metadata. No endpoint starts a task.
- Use the [Cloudflare rate limiting binding](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/) on the public API. The 60 per minute allowance is approximate per address per location. Shared addresses can see throttling. A distributed flood can consume Worker requests despite the limiter. Monitor zone traffic and Worker usage separately. Quota exhaustion can interrupt service. A binding failure returns 503. Leave Worker logs, preview URLs and workers.dev disabled.
- For a busy shared network, cache responses using ETags and use the offline ZIP for bulk work. Never send case inputs as search queries. A new representation with unchanged data should bump the ETag format version.

## Release and rollback

1. Refresh main. Build and test the same revision as Pages using the README commands. The manual is built under `dist/manual/`. The independent API module is `build/api.mjs`.
2. Compare the new manifest snapshot against the active API. If it changed, publish the matching API module alongside the Pages release. Use the reviewed `api/wrangler.jsonc` with Wrangler or equivalent module upload and the RATE binding. Record the previous Worker version and confirm the domain belongs to this project first.
3. The documentation uses Material for MkDocs. GitHub Pages hosts the exact verified files behind `edge/docs.mjs`. Deploy with `edge/docs.wrangler.jsonc` when routes change. Add new manual slugs to the route allowlist and navigation. The repository also includes a Read the Docs configuration. Review the theme's support window before May 2027.
4. Verify the public homepage, the manual search index, Markdown and /v1/health. Compare the live snapshot to https://yople.org/library.json and fetch a graph bundle. Match its file hash to the manifest. Check HTML and JSON at the API root. If results diverge, check cache age and whether a concurrent catalog release landed.
5. Restore the last compatible Worker version for a regression. Roll back Pages separately through a reviewed revert when needed. On first deployment remove only the newly attached custom domain if recovery is required. Keep other hosts serving.
