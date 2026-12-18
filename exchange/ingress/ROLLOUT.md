# Anonymous proposal pilot · production change plan

Status: detached. The checked-in configuration has zero routes and write
access off. It does not change the public reader, MCP, preview or operator.
This diff prepares the HTTP boundary only. Do not route it on merge.

## Scope of a future go

Accept short proposal cards only at POST https://yople.org/exchange/cards.
HTTP clients and a separately reviewed same-origin form use the same JSON.
No account, cookies, transcript field, third-party webhook, automatic fetch,
batch PR, publication of card content or catalog edit. Recommendations keep
using the reader until a reviewed catalog allowlist and operator flow exist.
Keep the editor copy-only until its own explicit submit and receipt UX pass.

* One new private Worker `yople-exchange-private` with its own SQLite
  `ExchangeQueue` class and singleton `v1`. Use exchange/wrangler.jsonc.
  Never reuse the preview namespace, its synthetic rows or its credential.
  No public route or workers.dev. INTAKE starts off.
* One new Worker `yople-exchange-ingress`. Its only binding is
  INTAKE_SERVICE to the default entrypoint of that private Worker.
  No direct SQL or Moderation binding. WRITE_ENABLED starts off.
  Keep preview URLs, workers.dev, observability and request logging off.
* One separately authorized production moderator. Use a fresh dedicated
  revocable credential via the existing owner-only sealed storage pattern.
  Bind only a private client to Moderation. No platform role for the bearer.
  No production credential or access change is part of this diff.
* Same-zone HTTPS routes only for yople.org/exchange/cards,
  yople.org/exchange/status, yople.org/exchange/events and yople.org/exchange.json.
  Check route precedence with the existing custom domain, including queries.
  No wildcard over the editor, reader or MCP. Block untrusted Worker
  subrequests at the zone boundary. Confirm the edge overwrites the source
  address, bypass caches and exclude headers, queries and payloads from logs.
  Reject launch if these guarantees cannot be verified on the current plan.

## Admission and privacy

Each body is application/json, at most 2048 UTF-8 bytes. Require rights true,
track product or yople, title at most 80 characters and trigger, outcome and
stop at most 240 each. All input is untrusted inert text. Forbid secrets,
personal data, logs and transcripts in the user guidance. A field schema
cannot recognize every private string. Display plain text only in review.
Inspect rights, safety and novelty manually. Reject unclear material.

Generate an independent 32-byte random receipt locally before sending.
Send lowercase hex in Idempotency-Key. Preserve it on timeout and retry
with the same card. A 202 means queued or duplicate. A changed retry gives
409. On 429 or 503 back off and keep the same key. GET /exchange/status
accepts the receipt as a bearer only. Never put it in links or logs.
GET /exchange/events projects at most 100 admitted event types. It carries
no title, identity, receipt, private state or submission timestamp.

The private object enforces five new receipts per hourly source HMAC
(UTC clock hour), 100 per rolling 24 hours across all clients and 250
retained at once. Normalized duplicates with new keys consume budget.
Identical retries do not. These are admission limits, not request limits.
Status and moderation expire at seven days. A decision clears the body
immediately. Scheduled cleanup removes expired rows on the next hourly
pass, subject to alarm delivery. Verify platform backup retention separately.
Do not promise immediate physical erasure from provider backups.

Expected incremental cost is $0 on Workers Free with SQLite Durable Objects.
Requests, duration, reads, writes and storage share account quotas. Bad
requests and retries still cost capacity and can affect the reader.
Before launch check remaining quota, an edge request limit covering
failed requests and status reads, and a freeze drill. No paid fallback.
If the account lacks headroom or the edge guard, keep both switches off.

## Sequence and rollback

1. Require owner authorization, independent review on the exact launch
   revision, green CI, privacy notice, approved routing and operator custody.
   Confirm the latest main SHA and save previous routes and Worker versions.
2. Stage both Workers off. Verify sole moderator access and revocation,
   private logs, persistence, synthetic limits and header integrity on an
   isolated fixture. Rehearse a rejected card and a lost response. Confirm
   no private content reaches status, events, logs, search or the catalog.
3. Attach only the four reviewed routes while off. Verify the live JSON has
   writeEnabled false and submissionUrl null. The ingress rejects POST
   before body processing. Check the editor, MCP and private receipt reads.
4. Only after explicit go, enable private INTAKE first, then public
   WRITE_ENABLED. GET /exchange.json advertises the ingress switch and
   binding presence, not downstream health. Verify a synthetic request
   through the approved client, reject it and recheck the public feed.
5. On any leak, quota pressure, moderation outage or ambiguous deployment,
   roll out WRITE_ENABLED=off immediately, then INTAKE=off. Verify every
   region tested returns 503 on POST and the JSON is disabled. Requests
   already admitted can survive propagation. Keep private status, review
   and cleanup running. For full rollback restore prior routes and Worker
   versions. Removing the status route interrupts private lookups. Preserve
   the database and expiry alarms. Revoke the moderator separately if needed.

## Non-writing checks

Run `node --test tests/exchange-ingress.test.mjs` and
`wrangler deploy --dry-run --config exchange/ingress/wrangler.jsonc`.
The tests stub the service and require no credentials. Check public
/exchange.json with GET and /exchange/cards with OPTIONS only.

## Clean client rehearsal

Build the site and dry-run bundle both Workers from the same revision.
With Python Playwright, Chromium and Miniflare 5 installed, run
`node exchange/launch-smoke.mjs PRIVATE_JS INGRESS_JS MINIFLARE_DIRECTORY`
using absolute paths to the two bundles and the installed module.
Run `node exchange/smoke.mjs PRIVATE_JS MINIFLARE_DIRECTORY` for restart,
budget, revocation and expiry. Use a local site preview with
`python3 tests/browser_exchange.py` to exercise the disabled editor.
No remote bindings or production requests belong in these tests.

Quick start links to /farm-yople/SKILL.md, /exchange.json and the separate
/exchange-openapi.json. Only the explicit form action and the HTTP proposal
operation use the shared queue. Markdown, copy, text chat and reader MCP
hand off a draft. Public GitHub contributions follow their own review flow.
No automatic cross-posting. A browser receipt lives only on the page.
Save it privately for later use with the HTTP status operation.
