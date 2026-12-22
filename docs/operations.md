# Publishing Yople

## Scope

The upstream catalog is a pinned export. The local extensions in data/pilot.json, data/practice.json, practice/, data/fieldwork.json, fieldwork/, data/teamwork.json, teamwork/, data/atlas.json, atlas/, data/community.json, community/, data/verification.json, verification/, data/inspection.json, data/methods.json, inspection/ and data/organizations.json are maintained separately. Preserve them during upstream refreshes. Review the data revision and converter in [the attribution file](../ATTRIBUTION.md) before updating. Replace the complete upstream snapshot together, preserve the original notices, check IDs and update counts, pilots and tests if the layout changes. Do not publish real user inputs, notes from reviews or local configuration.

## Release path

1. Start a pull request. Run the offline Python checks before the web build. Use npm ci --ignore-scripts and npm run build for the hosted site, then npm test. Run the remaining README checks, including both local MCP programs. Inspect the source, license and publication effects. Have an independent reviewer check the proposed tree. Verify CI on the revision to be merged.
2. The main workflow tests the build, compares two fresh builds, archives only verified files and publishes the same directory with GitHub Pages. The origin is `https://sipyourdrink-ltd.github.io/yople/`. Keep GitHub Pages on that address. A custom-domain redirect there would break the edge's origin fetches.
3. The Cloudflare Worker, named `yople`, serves `yople.org` and redirects `www.yople.org` to the apex. The Worker uses the fixed Pages origin. Static requests omit incoming query strings and client headers. MCP fetches public indexes and selected files from allowlisted catalog directories. Search keywords and local progress stay out of origin URLs. Keep the stateless endpoint out of cache. Read [the privacy review](legal-review.md) before changing data flows.
4. Each catalog update also needs a matching [public API snapshot](api-architecture.md). For Worker code changes, run `node edge/site-test.mjs` and `node edge/test.mjs dist`. Deploy the reviewed [Wrangler configuration](../wrangler.jsonc) from an authorized Cloudflare session or upload the single ES module produced by `node edge/bundle.mjs --origin > /tmp/yople.mjs`. Use the compatibility date in the configuration. Do not put credentials in this repository. Keep application logging off. Record the previous and current deployment IDs.
5. For an offline MCP mirror, omit `--origin` to freeze a checked snapshot into the module. Rebuild that variant on every data change. The static reader still uses Pages. Never mix a frozen mirror with a newer static index.

## Site build and release notes

For a reader-facing change, add a short entry to [the changelog](../CHANGELOG.md) in the same pull request. Put the latest date first. Group related changes and link to something the reader can try.

The hosted footer displays the package version and the first eight characters of the GitHub Actions commit. Both links use the full commit. See [stable releases](releases.md) for packaging and publication. The catalog snapshot and protocol versions have separate lifecycles. To reproduce a Pages build from the exact source revision outside Actions, set `GITHUB_REPOSITORY=sipyourdrink-ltd/yople` and `GITHUB_SHA` to that commit’s full lowercase SHA for both build and test. Without this metadata, local builds omit the row. Check both links on the live homepage after publication.

## Live check

After each publication CI runs `python3 -B -m scripts.check_live`. It requests the named pages, the main downloads, the manual, hosted MCP and the API. It compares them with the build that was just published and waits up to 15 minutes for caches. A failed line gives the address and the reason.

The API module is deployed separately. The check fails until the API has the same catalog as the site. Deploy the matching module, then rerun the failed job. A stable release needs a successful run.

Run the same command by hand at any time. To check a local build, start `npm run preview` and add `--site http://127.0.0.1:4321`. This leaves out the manual and the API.

## Acceptance and recovery

- Check the origin and apex separately. Verify HTTPS, the www redirect, the root, the directory, a workflow HTML page, its raw JSON digest, the sitemap, robots, agent guides and legal links. Request the API catalog with its linkset media type. Compare the ZIP to SHA256SUMS and check the extracted archive from its own directory.
- Run a client initialize or discovery request, list the five read-only tools, search for news and read the matching result. Use search_library and get_record for the harvest-network graph and SOP-OPS-02. Check export_record against the same record's downloaded JSON, YAML or Markdown. Verify a Markdown request and a conditional GET. Record any stale Pages content before retrying. Confirm the card has no practice answer. A browser GET to /mcp should return 405.
- If a deploy fails, check the matching Actions run and Pages deployment. Retry a transient failed job. Revert a broken source change through a reviewed pull request and rerun the gates. For an edge regression roll back the Worker version independently, then verify both hosts and the API again. The static origin can supply the downloadable copy during edge maintenance. Use the Worker for extensionless links. Verify both the static and Worker layers on every route change.
- If the custom host fails, check the authoritative name servers, zone activation, Worker bindings and certificate status. Avoid changing the registrar or reassigning an existing DNS record during application recovery.
- Record the source SHA, Actions URL, artifact digest, endpoints tested, timestamp, remaining limitations and recovery steps in the deployment log. A successful build alone does not establish public availability.

## Partitioned MCP catalog

The hosted build derives `summaries/parts.json` and its content-addressed
files from the same records and search terms as the bulk downloads.
The build and distribution verifier independently regenerate the layout.
The root is capped at 16 KiB. Each part, including its snapshot and position,
is capped at 256 KiB. At most 32 parts are allowed in total.

Hosted search reads complete tables in their original order and ranks
once. An exact lookup reads only parts whose ID bounds include the key.
The Worker computes paths from validated digests. It checks sizes, SHA-256,
snapshot, section, position and row counts before returning any result.
A directory checksum covers the ordered part descriptors, including their
ranges and counts. A missing part or invalid manifest stops the lookup.
The fixed Pages origin is trusted to serve the approved manifest. Its
checksum detects accidental truncation. It cannot authenticate a replacement
manifest and checksum supplied by a compromised origin. Verify releases
against the independent CI artifact and its attestation. Only a missing manifest
on the previous site revision uses the original bounded bulk reader.

For transition, first deploy the reviewed origin Worker with the current
bindings, verify the previous catalog, then ship the matching Pages and API
snapshot. Confirm the digest-addressed files and all five MCP tools. When
rolling back to a pre-partition deployment, restore the smaller catalog
before reverting the origin Worker. The optional single-file frozen mirror
uses no origin requests. Check both its compressed size (under 1,800,000
bytes) and raw module size (under 2 MiB).
