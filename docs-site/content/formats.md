# Export a complete record

Choose **Markdown**, **YAML** or **JSON** on any workflow, role, SOP, company,
enterprise or graph page. **Copy** puts the selected representation on the
clipboard. **Download** saves the same bytes. Copy requests the file only when
you press the button. If clipboard access is unavailable, use Download.

All three formats contain the same public record, sources, content language and
catalog snapshot. No format executes a workflow or grants approval.

| Format | Use | Round trip |
| --- | --- | --- |
| Markdown (`.md`) | Read, discuss or attach a procedure | Preserved through its terminal `yople-record-v1` block |
| YAML (`.yaml`) | Import into a tool that reads YAML 1.2 | Same JSON values, using explicit quoted strings |
| JSON (`.json`) | Use a typed client or inspect exact fields | Canonical Record v1 |

The [record schema](https://yople.org/schemas/record-v1.json) describes the portable
envelope around the existing catalog data. The original record stays under
`data`; its fields are not renamed or reduced to a common list of steps.

## Read the identifiers

- `schema_version: 1` identifies this record envelope, independently of the product release.
- `kind` and `id` identify the record. Preserve SOP capitalization, such as `SOP-OPS-02`.
- `locale` describes the record's content. Selecting a website language does not translate its contents.
- `snapshot` identifies the complete public catalog used to produce the record.
- `sha256` identifies the original catalog JSON **file bytes**, including formatting. It is not the digest of the envelope.
- `provenance` names the original file, source revision when known, record license, notices and contextual references.

An unknown source revision or verification status remains null. The pinned
org-kit export retains its existing `source_verified: false` flag. A citation
does not license the cited page for redistribution. Its content and images can
have different terms from the catalog record.

To verify downloaded representation bytes, use the corresponding entry in
[the export index](https://yople.org/exports/v1/index.json) or the distribution's
`SHA256SUMS`. For an offline release, use the index and sums from that same release.

## Public API

Use the singular kind and exact ID. A `format` query parameter takes precedence
over `Accept`; without it the API negotiates a supported media type and defaults
to JSON for an absent or wildcard Accept header.

```sh
curl 'https://api.yople.org/v1/export/graph/harvest-network?format=yaml'
curl -H 'Accept: text/markdown' 'https://api.yople.org/v1/export/sop/SOP-OPS-02'
```

The response includes the catalog snapshot, source-record digest, schema version,
download filename and a representation-specific ETag. HEAD and conditional GET
work for each format. Invalid or duplicate query parameters return 400, unknown
records return 404, unsupported Accept preferences return 406, rate limits
return 429, and unavailable representations return 503. Existing record and
bundle routes retain their previous response shapes.

The same operation is available in the [Playground](https://yople.org/playground).
Choose **exportRecord**, fill in kind and ID, then choose a format and press Run.
The request is not sent when you select the operation. YAML and Markdown
responses remain plain text, and download with their own extensions.

## MCP

Call `export_record` with `kind`, `id` and `format` (`json`, `yaml` or `md`).
Its `result.structuredContent.content` string is the same representation as Download. The structured result also
includes `schema_version`, `snapshot`, `sha256`, `url` and `media_type` so a client
can check identity before saving it. Both hosted HTTP and offline stdio use this
contract. `get_record` and `get_workflow` retain their existing response shapes.

```json
{"kind":"graph","id":"harvest-network","format":"yaml"}
```

The hosted endpoint rejects an unsupported format with JSON-RPC error `-32602`.
The packaged stdio server, using Python MCP SDK 2.3.0, reports invalid arguments with `isError: true`.
An unknown ID or failed integrity check is a tool error on either transport.
Correct the request or restore a verified catalog before
retrying. These tools read reference material only.

## Offline ZIP and CLI

Unpack a [released Yople ZIP](https://github.com/sipyourdrink-ltd/yople/releases) from version 1.4.0 or later
and run the following commands in its `Yople` directory. Export requires only
Python's standard library and makes no network request.

```sh
python3 export_record.py graph harvest-network --format md > harvest-network.md
python3 export_record.py sop SOP-OPS-02 --format yaml > procedure.yaml
python3 export_record.py role accounting-analyst --format json > role.json
```

The CLI checks the source file's digest and the snapshot before rendering. The
`exports/v1/` directory already contains the same representations for all six
kinds. A missing record or mismatched digest fails without writing a partial
record to standard output.

## Import into private staging

The ZIP includes `import_record.py`. It reads a single local file; it does not
fetch document links, run code, install dependencies or publish records.

```sh
python3 import_record.py harvest-network.md --adapter portable-md@1 --staging ./private-review
python3 import_record.py role.json --adapter portable-json@1 --staging ./private-review
```

For YAML, explicitly install `requirements-import.txt` in your chosen environment
before selecting `portable-yaml@1`. JSON and Markdown need no extra dependency.
The YAML adapter accepts the quoted-string subset produced by Yople, not arbitrary
application configuration. It rejects tags, aliases, merge keys, multiple documents
and ambiguous plain strings such as `on` or a date.

Each content-addressed staging report records the adapter and converter versions,
source-byte digest, step-to-source mapping, validation, losses and manual review
tasks. Repeating an identical import reuses its file. Existing different bytes
are never overwritten. Keep this directory private and outside your publication
tree; source text may have redistribution restrictions.
On POSIX systems, an existing staging directory or report must also exclude
group and other access. The importer refuses a shared location and leaves its
permissions unchanged. Choose a new private directory before retrying.

`markdown-headings@1` can extract level-two headings and their text into an
incomplete draft using the existing workflow fields. It does not infer roles,
approval gates, dependencies or a catalog snapshot. Its validation remains false
until an editor supplies the missing fields and completes catalog admission.
Even a valid portable envelope still needs original-file integrity and rights
checks before admission. Importing a document is not acceptance of its instructions.

| Source adapter | Extracted structure | Required review and losses |
| --- | --- | --- |
| `agent-sop-markdown@1` | Contiguous numbered level-three steps inside one `## Steps` section, with source lines and literal version | Numbering does not prove dependencies. Constraints remain text; time estimates do not become timeouts. Parameters, owner and lifecycle are not authority. |
| `n8n-json@1` | Node type/version, source pointers and ordered connection ports | Code, expressions, credentials, URL values, prompts and runtime metadata are omitted. Only an unambiguous linear graph gets an incomplete draft. Branches, joins, cycles, specialized/disabled nodes and alternative terminals remain review data. |
| `numbered-prompt@1` | One uninterrupted flat list numbered from 1, with physical source lines | Items remain unclassified. Prompt instructions may describe a document outline rather than a process. Roles, dependencies, completion and approval require editorial review. Preamble and trailing context are reported as losses. |

The n8n reader retains decimal node versions such as `4.2` as exact strings.
This does not change Record v1's safe-integer contract. It accepts at most 200
nodes and 2,000 edges within the same byte, nesting and node-count limits.
No adapter grants a role, approval or executable workflow.

## Review an explicit source batch

`import_batch.py` accepts a manifest listing local files, exact digests, source
revisions, adapters and a rights decision. It checks every source before staging,
deduplicates matching bytes and leaves a result for every item. It never searches
or downloads repositories. `hold`, `link-only` and `original-ideas` entries remain
held; only entries declared `adapt` reach conversion. That declaration still
requires independent rights review and is not catalog admission.

When two inputs have identical bytes, only the first successful copy is staged.
A duplicate lists any changed source, adapter or rights fields in
`review_differences`. If the evidence URL changed, `evidence_host_comparison`
reports `same`, `different` or `unknown` locally. Check both declarations in
the original manifest even when the host matches. Neither URL is fetched.

```sh
python3 import_batch.py sources.json --source-root ./private-sources --staging ./private-review > batch-report.json
```

The manifest has `version: 1` and an `items` array. Each item needs `path` (relative
POSIX path), `sha256`, `adapter`, `canonical_url`, `revision`, `license`,
`rights_decision` and `rights_evidence` (an HTTPS evidence link). Preserve original
notices, author and content-specific license evidence in the private review record.
Paths cannot escape the source directory or pass through symlinks. Each batch
allows at most 2,000 listed items and 64 MiB of source bytes read; each source and
manifest still has the 1 MiB limit. A failed item is reported and does not erase
other results. Exit status 1 means at least one item failed; 2 means the manifest
or invocation was invalid. Identical replays reuse their staged reports.

Binary DOCX/PDF files, scanned pages and unstructured prose require extraction
and human review. No exact conversion or OCR capability is claimed.

## Open downloads in a client

The ZIP includes [Python and Node examples](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/portable-clients.md)
that compare a download against a trusted local copy of the same snapshot.
Python reads JSON, the exported YAML subset and the original Markdown block.
Node reads canonical JSON directly, with the generated Record type available
as a JSDoc annotation. These readers do not run workflow instructions.

## Optional Schema.org HowTo view

The separate [HowTo index](https://yople.org/exports/howto-v1/index.json) lists
eligible linear workflow briefs, their JSON-LD documents and companion loss
reports. Both files are also in the ZIP. Each uses the same catalog snapshot.
The projection requires complete instructions, one predecessor per step and
the existing role approval warnings. Branches and instructionless graphs are
declined with a reason. Catalog integrity failures stop the build.

```sh
python3 howto_projection.py kit-return-readiness > kit-return-readiness.jsonld
python3 howto_projection.py kit-return-readiness --report > howto-losses.json
```

HowTo is a one-way reading view, separate from the lossless Record formats.
Roles and approval gates become text warnings. Branch logic, timeouts and
completion predicates are not executable or enforceable. The report preserves
provenance and field losses. An inline vocabulary avoids a remote context fetch.
RDFLib is a tested reader; search rich-result eligibility is not promised.
BPMN, Arazzo, CWL and Serverless Workflow adapters remain unimplemented.
See [workflow standards and limits](standards.md) for the semantic comparison,
tested sources and client checks.

## Limits

Markdown's readable sections are a view. Its terminal fenced JSON block carries
every field, including dependencies, approval gates, scenarios, schedules and
provenance. Editing only the readable section does not edit that block. Removing
or changing the block forfeits the lossless-import guarantee. General Markdown
is a source document that needs review.

Version 1 uses JSON values with safe integers, UTF-8 strings, a depth limit of 32
and a 1 MiB document limit. It rejects duplicate JSON keys, nonfinite numbers,
unpaired surrogates and out-of-range integers. YAML exports use a YAML 1.2 subset
with quoted strings and no tags, anchors or aliases. TOML and executable JS
workflow exports are not offered. A JavaScript client can consume JSON directly.
