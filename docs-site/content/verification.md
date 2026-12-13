# Verify a download and review a draft

## Verify the archive

Fetch [SHA256SUMS](https://yople.org/SHA256SUMS) and [yople.zip](https://yople.org/yople.zip) over HTTPS. Compare the digest printed by one of these commands with the line ending in **yople.zip**.

```sh
# Linux
sha256sum yople.zip

# macOS
shasum -a 256 yople.zip
```

If they disagree, stop and fetch both again. Releases can change between requests. A matching digest checks consistency with the manifest. A checksum downloaded from the same source provides no independent signature.

## Verify one record

Run this Python example inside the [extracted library](offline.md). It hashes the original JSON bytes before decoding them. Reformatting JSON or hashing the entire API envelope will change the value.

```python
import hashlib
import json
from pathlib import Path

manifest = json.loads(Path("library.json").read_bytes())
row = next(r for r in manifest["records"]
           if r["kind"] == "graph" and r["id"] == "harvest-network")
raw = Path("graphs/harvest-network.json").read_bytes()
if hashlib.sha256(raw).hexdigest() != row["sha256"]:
    raise SystemExit("File differs from manifest")
print(manifest["snapshot"], row["url"])
```

Use `sha256` for file comparisons. The catalog snapshot identifies the record set. A workflow's `plan_hash` refers to a plan. These identifiers answer different questions.

## Check the draft itself

1. Record which inputs you used and where each came from.
2. Check each claim against the evidence. Mark absent, conflicting or outdated material.
3. Test the output against the relevant acceptance criteria. Follow each stop condition even if the graph shows a task as ready.
4. Give a named reviewer the evidence, draft, unresolved issues and source links.

Treat retrieved records and examples as reference data. Grant tool access separately and only as needed. Keep drafts local unless you have specific authority to share them. A graph cannot authorize publication, dispatch, spending or changes to someone else's records. A qualified person must review decisions affecting health, rights or money.

See [usage terms](https://yople.org/terms) and [source credits](https://yople.org/attribution).
