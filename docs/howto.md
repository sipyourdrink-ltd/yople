# Read a workflow as Schema.org HowTo

Use this one-way view to display a short, ordered brief in a reader or inspect it with an RDF client. Keep the full portable Record v1 for provenance, review and reuse. The HowTo has no execution or approval authority. It cannot be imported as a portable Record.

Built snapshots include separate pairs under `exports/howto-v1/`. Its index records
eligible IDs, both file digests, the shared snapshot and declined IDs with reasons.
The builder skips only unsupported workflows; an integrity error fails the build.
The converter's report says `publication: disabled` because conversion never
publishes a source. The normal catalog release process publishes these checked views.

## Try a local catalog

From a repository checkout, build the offline catalog once. Run both commands against the same build. The converter uses only the Python standard library and writes to stdout.

```sh
python3 -B scripts/build.py
python3 -B howto_projection.py --catalog dist kit-loan-window > loan.jsonld
python3 -B howto_projection.py --catalog dist kit-loan-window --report > loan.report.json
```

The catalog defaults to the directory containing the script. To get both results together, call `document, report = project(root, key)` from `howto_projection`. Each value is UTF-8 JSON bytes including a final line feed. Keep the report with the document. Compare its `projection_sha256` against the exact bytes before displaying the result.

Try `kit-return-readiness` for a return inspection, `kit-handoff-review` for a witnessed pickup or `agent-failure-regression` for five steps. A branch in `term-bank-reconciliation` and missing instructions in the graph `document-review` prevent projection. The CLI exits with status 2, explains the reason on stderr and emits no document. In a batch, catch only `IneligibleWorkflow` to skip an unsupported workflow. Stop on catalog or integrity errors.

## What survives

- The standalone `application/ld+json` document has a fixed inline `@vocab` of `https://schema.org/`. No context download is needed. The HowTo uses the catalog URL with `#howto` appended. Its `url` identifies the catalog entry and `isBasedOn` links to the complete portable JSON envelope.
- The scenario title, content locale, inputs, intended output and stop condition come from the record. The labels and approval reminders are in English. Each step retains the original instruction, stage ID, role and every approval warning. Read these as text. Human reviewers must check the gates.
- Each step IRI ends in `#howto-step-` followed by the stage ID. Sort by unique integer `position` from 1 through the step count. [JSON-LD arrays do not guarantee RDF order](https://www.w3.org/TR/2020/REC-json-ld11-20200716/#sets-and-lists).
- The `howto@1` report includes the catalog snapshot, full record provenance and SHA-256 digests of the original file, the JSON envelope and the projected document. Check the downloaded catalog separately. Matching local digests alone cannot establish upstream authenticity. Retain the license, notices and references with any redistribution.
- Each loss identifies a source path. Dependencies become positions. Roles, approvals and stopping rules become prose. The view omits completion logic, timeout limits, the example case, plan hash and comparison or search metadata. It infers no durations or supplies. The converter sets `round_trip` to false and leaves publication disabled.

## Eligibility and checks

The source must be a public, reference-only v1 workflow brief from a checked local catalog. The converter checks the catalog snapshot, exact workflow and role file digests, and the exported JSON envelope. It requires one matching titled scenario, a complete brief, distinct stage IDs and instructions, positive integer timeouts, known roles and all required gates. The first stage has no dependencies. Every later stage depends only on its immediate predecessor in the supplied order. The last stage is the only completion node. Unsupported control fields, private rehearsal answers, invalid UTF-8, excess nesting and files over 1 MiB fail closed. Each output must also fit within 1 MiB.

## Check the reader

With the catalog built, install the test client explicitly in a virtual environment.

```sh
python3 -m pip install -r requirements-howto-test.txt
python3 -B -m unittest discover -s tests -p 'test_howto_projection.py' -v
```

The vocabulary reference is [Schema.org 30.1 at revision 5f2d8cd](https://github.com/schemaorg/schemaorg/blob/5f2d8cdec99b7329459ef6584e94b6a840f88471/data/releases/30.1/schemaorg-current-https.jsonld). See the [Schema.org terms](https://schema.org/docs/terms.html). The tests use [RDFLib 7.6.0](https://pypi.org/project/rdflib/7.6.0/) to read the generated JSON-LD with network access blocked and check the same graph after reversing the array. This tests a specific reader. It establishes neither Schema.org conformance nor search result eligibility.
