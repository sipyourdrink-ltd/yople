# One search field for Yople

Design only · 13 December 2026 · No runtime change

**What do you want to do?**

Example input · “Trace a split lot” · **Search**

Try **Trace a split lot** · **Find a harvest team** · **Plan a food donation**

Filter by **All three** · **Workflow** · **Company** · **Graph**. Keep the department filter for workflows. Retain its value when switching types but label it inactive while another type is selected.

### Example results across three types

| Type | Result | Why it fits | Single action |
| --- | --- | --- | --- |
| Workflow | A lot was split, repacked and shipped through multiple sites | Reconciles a split lot against the original quantity and recorded losses. | [Open workflow](https://yople.org/workflows/lot-trace-reconstruction) |
| Company | Orchard Union | Brings bin counts, lot lineage and shipping records into one reviewed manifest. | [View company](https://yople.org/companies/orchard-union) |
| Graph | Harvest Network | Shows which two drafts can start together and where the buyer must wait for review. | [Inspect graph](https://yople.org/graphs/harvest-network) |

Illustrative copy. On mobile stack the type, title, reason and action. Keep one focusable link per card. Derive reasons from the matched record's title, topics, mission, deliverable or dependency. Show the matching field when a more specific reason cannot be supported.

### Acceptance sketch

1. Search replaces the directory's existing box. Each example populates the same editable field. Enter and the search button update results and announce the count through a polite live region. Neither opens the first result. Ignore Enter during text composition.
2. A zero-result state echoes the query and active filters. Keep focus, text and filters. Offer an explicit **Clear filters** that preserves the query. Back from a card restores results and focus. Keep private text out of URLs, analytics and remote calls.
3. Use one public snapshot and a deterministic index for local UI, HTTP and MCP. Map kind + ID to the canonical URL and digest, never ID alone. Apply identical tokenization, aliases, filters and tie-breaking. Exact ID wins. Keep all six kinds available to API clients. For comparisons request a single kind and limit 5 on both interfaces.
4. Fail the parity check if the API snapshot differs from `library.json` or any returned MCP row has a different digest. MCP currently returns rows without a snapshot field. Compare ordered kind/ID pairs separately from content. Require identical top five for every fixture before shipping. Include a zero-result case and an ID shared by a company and graph.
5. Keep retrieval local in the browser. No chat, model calls, credentials, embedding service or automatic task execution in this proposal.

### Baseline before redesign

On snapshot `4382ab0764a4588b3762eb7ce13fc61c14c7829302f0585a11f397a157aeebf4` (retested after PR #7) all returned hashes matched the manifest. Three of seven hand-picked probes gave identical ordered results, the same proportion as on the previous 257-record snapshot. This checks consistency only.

| Kind | Query | Observed HTTP vs MCP |
| --- | --- | --- |
| graph | harvest-network | Same first hit, MCP adds Orchard Union |
| company | orchard-union | Same |
| workflow | lot-trace-reconstruction | Same first hit, MCP adds four results |
| graph | harvest | Same two IDs in reverse order |
| company | trace harvest | Same |
| workflow | trace a split lot | Same first hit, MCP adds four results |
| graph | zz-no-such-record-9107 | Both empty |
