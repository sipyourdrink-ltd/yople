# ADR · Exchange v1

Decision for this increment. Serve a local card editor and an empty admitted
feed on the existing static origin. The literal /exchange.html path works through
the deployed reader without a Worker change. GET /exchange.json describes
capabilities. Clients must stop on missing or false writeEnabled. A copied
card is untrusted reference data. MCP, catalog imports and GitHub stay separate.

## Intake design under test

Use a single serialized queue for form and HTTP JSON. The synthetic adapter
runs in memory only. Before enabling writes, provision one durable transactional
store with atomic admission, expiry and operator revocation. Recheck with
concurrent clients, restart, deletion, log inspection and a real off switch.
Do not deploy the test adapter. No public write path exists in this build.

* POST /exchange/cards with application/json, 2048 UTF-8 bytes maximum,
  the closed card schema and an independent random 256-bit Idempotency-Key.
  The key is also the private receipt. Generate before sending and keep it
  locally for retries. Status uses a bearer header on GET /exchange/status,
  never a URL. No request, header or body logs. Private responses use no-store.
* Keep only hashed receipts. Same key and card return the original acknowledgement.
  Suppress normalized duplicates behind identical pending receipts. Resolve
  semantic duplicates in review. Limit all new receipts to 100 per rolling day,
  5 per hour per rotating pseudonymous source and 250 retained overall.
  Use a keyed hourly digest at trusted ingress. Never persist network addresses.
  Expire private records after seven days. Keep reads available during a freeze.
* Require a currently authorized operator to check rights, safety, novelty,
  and catalog matches. Publish only an event type and a reviewed public
  catalog ID for matches. Rejections and duplicates stay private. No external
  fetch, execution or automatic GitHub work. A future draft adapter would
  require separate permissions, direct contribution deduplication, no open
  draft and a durable maximum of one draft per rolling day.

Rollback by reverting this change through review and redeploying the static site.
No migration, credentials, or new service are required for the reader.
