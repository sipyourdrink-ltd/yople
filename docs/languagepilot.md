# Language pilot desk

Ten fictional exercises for evaluating a proposed language capability locally. Independent review is required before use. No services are called.

| Workflow | Decision |
|---|---|
| `regional-evidence-denominators` | Compare regional evidence only within a shared denominator |
| `regional-forecast-backtest` | Check a regional projection against a held-out period |
| `language-corpus-permission-matrix` | Check permissions for each use of a language corpus |
| `multiscript-family-holdout` | Keep parallel scripts and scan derivatives in the same split |
| `multiscript-search-spans` | Trace a short query from a matched document to an exact source span |
| `ime-composition-no-edit` | Check whether a text assistant left unfinished composition alone |
| `offline-ocr-page-pair` | Score scanned pages without counting the original text layer |
| `compute-quota-reservation` | Check an accelerator allocation against an enforceable spending limit |
| `training-run-prerequisites` | Review whether a small model adaptation experiment is justified |
| `language-slice-release-check` | Decide a language pilot separately for each verified capability |

## Review the portable records

The [example package](../examples/language-pilot/) contains ten workflows, a company, and
its dependency graph as Portable Record v1 JSON. Their published snapshot and
catalog URLs refer to a candidate, so use the public catalog separately for live
lookups. The examples keep the current public catalog and Worker footprint stable.

Each workflow has two original fictional inputs. Read the workflow and compare its
case and control in [inputs.json](../examples/language-pilot/inputs.json) before
consulting [expected.json](../examples/language-pilot/expected.json). For technical
review, run the local importer from the source checkout.

```sh
python3 -B import_record.py examples/language-pilot/portable/workflows/ime-composition-no-edit.json --adapter portable-json@1
```

The [validation receipt](../examples/language-pilot/validation.json) lists hashes
for the portable files and their [raw records](../examples/language-pilot/raw/).
Check citations and limitations in the source record before using its review steps.
The graph separates parallel analysis from the final human review.
