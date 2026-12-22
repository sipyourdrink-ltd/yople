# Check a portable record against a local catalog

Use these examples to compare a download with a trusted copy of the same
catalog snapshot. Each example reads one UTF-8 record from standard input,
returns the complete record to calling code and prints only its kind, ID,
content locale, snapshot and original file SHA-256 on the command line.
A failed check exits with status 2 and no record on standard output.

To practice without a catalog, download the five
[evidence review examples from GitHub](https://github.com/sipyourdrink-ltd/yople/tree/main/examples/evidence-review)
before going offline.

## Try it offline

From the repository root, run `python3 -B scripts/build.py` to create the
catalog and set `catalog=dist`. Inside an unpacked release's `Yople` directory,
set `catalog=.` and skip the build. Run the following in that same shell.

```sh
exports="$catalog/exports/v1"
python3 -B -m examples.portable.read "$catalog" json < "$exports/roles/accounting-analyst.json"
python3 -B -m examples.portable.read "$catalog" md < "$exports/workflows/kit-return-readiness.md"
node examples/portable/read.mjs "$catalog" < "$exports/workflows/kit-handoff-review.json"
```

Python JSON and Markdown import use only the standard library. The Node
example accepts canonical JSON and uses only Node built-ins and the bundled
renderer. For YAML, explicitly install `requirements-import.txt` in a Python
virtual environment if needed, then use that environment's Python.

```sh
python3 -B -m examples.portable.read "$catalog" yaml < "$exports/sops/SOP-ENG-01.yaml"
```

Keep the exact ID and capitalization. To check a separate download, change
the input after `<`. Pick the format explicitly. Neither command installs
packages, follows source links, requests credentials or runs workflow steps.

## What the comparison covers

- [Python](../examples/portable/read.py) selects a versioned portable adapter
  in `import_record.convert`. It compares the result with `portable_record.load_record`.
  For an envelope check without a local catalog, use `import_record.py` with
  the appropriate portable adapter instead.
- [Node](../examples/portable/read.mjs) uses `JSON.parse` and the generated
  `PortableRecord` JSDoc return type. Runtime verification compares the full
  input with the shared renderer's JSON for the trusted catalog entry.
  This catches duplicate keys even when both copies have the same value.
- Both check the original catalog file's SHA-256, snapshot, kind, ID,
  locale, provenance and complete `data`. The `sha256` field covers the raw
  catalog file. For the digest of a download, see `exports/v1/index.json`.
  The local catalog must already be trusted. A match establishes no new
  source verification, rights or approval.

The examples limit input to 1 MiB. JSON and YAML must match the exact
export bytes, including the final newline. This also prevents a JSON file
from silently passing as YAML. The Python Markdown importer reads the one
closed, terminal `yople-record-v1` block in the original text. Keep it intact.
Edits to the readable section do not change the imported data. Rendered
HTML is a view and cannot substitute for that block. Treat HTML from
untrusted Markdown as untrusted content.

## Reproduce the client checks

The repository tests cover workflows, roles, SOPs, companies, enterprises
and graphs, including workflows originally written in Russian and Simplified Chinese. They use
Python 3.12.16 with PyYAML 6.0.4, Python-Markdown 3.11.4 with `fenced_code`,
and Node 24.24.0 with `yaml` 2.9.1. The Node YAML check opens the generated
YAML 1.2 files with the project dependency. The Node example itself reads
JSON only.

From a source checkout, build the catalog first. If dependencies are missing,
provision the Python environment with `python3 -m pip install -r requirements-import.txt -r docs-site/requirements.txt`
and the project dependencies with `ASTRO_TELEMETRY_DISABLED=1 npm ci --ignore-scripts`.
Installation may require network access. The checks run offline.

```sh
python3 -B -c 'import markdown, yaml; print(markdown.__version__, yaml.__version__)'
python3 -B -m unittest discover -s tests -p test_portable_clients.py -v
node --test tests/portable-clients.test.mjs
```

Without the documentation dependencies, the Python suite reports a skipped
rendering test. Markdown record import still works. These checks cover file
consumption and rendering only.

For large export catalogs, read the [manifest](https://yople.org/exports/v1/parts.json)
and the files under `exports/v1/parts/` in manifest order. Each filename
is the part’s SHA-256 plus `.json`. Pin the expected catalog snapshot first.
In an extracted offline copy, call `portable_record.read_export_index(root,
snapshot)` with the Yople directory as a Path. The result has the same shape
as the bulk download. The 1 MiB per-document import cap remains in force.

The offline reader recomputes the library snapshot and checks all export
identities in order. Verify the archive against the release checksums
before trusting individual format hashes.
