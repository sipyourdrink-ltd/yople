# Private Exchange adapter

This is a separate Worker with no route, workers.dev endpoint or preview URL.
The public reader remains unchanged. The default configuration rejects writes,
has no operators and allows no catalog matches. Never bind the moderation
entrypoint or the Durable Object namespace to a public handler.

## Storage decision

One SQLite Durable Object named `v1` serializes form and JSON admission,
including the global budget and review transitions. A dedicated D1 database
would also work with transactional conditional inserts and database triggers.
The single object keeps admission, expiry alarms and review together without
another scheduled service. Neither option requires sharing an existing database.

The first Wrangler migration creates an isolated SQLite class. Its constructor
uses repeatable table and index creation. A receipt is a client-generated
256-bit random key, submitted as 64 lowercase hex digits in Idempotency-Key.
Only the SHA-256 digest is stored. Use that same key as a bearer for status.
The editorial ID is separate. An equivalent retry returns 202. A reused key
with changed content returns 409. Normalized duplicates consume a receipt
but cannot appear in the review queue twice. Near matches need human review.

Only a trusted service binding may forward JSON to the default entrypoint.
It must overwrite the source header with the edge-provided address, discard
cookies and unrelated headers, reject cross-origin form requests, and never
log the request. The source is HMACed with a rotating key before admission.
Limits are five per UTC hour per digest, 100 per rolling day and 250 retained.
Status and review stop at seven days. Hourly cleanup removes expired rows.
Cloud provider backups and restoration policies require separate review.

A private client binds the named Moderation entrypoint. Authenticate each
operator with a separate random 256-bit bearer over the private binding.
Configure only comma-separated lowercase SHA-256 digests in OPERATOR_HASHES.
Never reuse platform credentials as moderator credentials. Remove an operator
digest and roll out that configuration to revoke access. Verify denial on
both pending and review. Only admit catalog IDs from a reviewed CATALOG_IDS
allowlist. Treat every field as inert text. The feed projects only the last
100 approved event types and validated match IDs.

## Synthetic smoke

Use Node 24+ with Wrangler 4.175.0 and its Miniflare 5.20261210.1 dependency.
Run from the repository root with the Wrangler executable on PATH and
MINIFLARE_DIR pointing to its installed miniflare package directory.

```sh
out=$(mktemp -d)
wrangler deploy --dry-run --config exchange/wrangler.jsonc --outdir "$out"
node exchange/smoke.mjs "$out/worker.js" "$MINIFLARE_DIR"
```

The smoke uses loopback workerd instances, synthetic operator credentials,
a temporary SQLite directory, blocked outbound requests and a final simulated
eight-day clock advance. It exercises real service bindings and restarts.
It does not grant access or deploy anything.

## Rollout and recovery

Confirm account limits and isolate the namespace before provisioning. Keep
INTAKE off and the operator list empty until private acceptance. Verify the
client, reviewed catalog IDs, operator revocation, redacted logs, and rollback
on a synthetic preview before attaching any ingress. No batch publication.
For rollback, freeze intake first, disconnect ingress and restore the prior
compatible Worker while preserving storage and expiry alarms. Do not delete
the namespace or reverse the schema during an incident.
