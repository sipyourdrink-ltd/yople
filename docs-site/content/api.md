# Read the public API

[Open the visual Playground](https://api.yople.org/): choose **Run** for the prefilled search, then open a record, bundle or graph plan. The Playground loads without sending an API query. **Cmd/Ctrl+Enter** runs the editor; **Cmd/Ctrl+K** opens optional quick actions.

[Open the API in a browser](https://api.yople.org/) for help or import the [OpenAPI description](https://api.yople.org/openapi.json). The service is read-only and requires no API key. Use public search terms and IDs. Keep project data on your own machine.

## Find a graph

```sh
curl -fsS 'https://api.yople.org/v1/search?q=harvest&kind=graph&limit=5&offset=0'
```

Choose the entry with ID `harvest-network`. Use its canonical `url` to cite the source. For a schedule, fetch the plan.

```sh
curl -fsS https://api.yople.org/v1/graphs/harvest-network/plan
```

Read `local_draft_waves` alongside `requires_review_or_waits`. The plan describes dependencies assuming required inputs are present. [Check actual readiness locally](readiness.md).

## Choose a response

| GET path | Result |
| --- | --- |
| `/` | Browser help or discovery with `Accept: application/json` |
| `/v1` | Versioned entry point |
| `/v1/health` | Service status |
| `/v1/search` | Search across the library with optional `kind` |
| `/v1/{collection}` | Browse a single collection |
| `/v1/{collection}/{id}` | One record with metadata, or Markdown on request |
| `/v1/{collection}/{id}/bundle` | Record with related material in one response |
| `/v1/graphs/{id}/plan` | Draft schedule, inputs, nodes and reviews |
| `/v1/export/{kind}/{id}?format=json` | [Portable record](formats.md) as JSON, YAML or Markdown |

Use a [singular kind and plural collection](records.md). To read a single card as text, request Markdown explicitly.

```sh
curl -fsS -H 'Accept: text/markdown' \
  https://api.yople.org/v1/workflows/lot-trace-reconstruction
```

## Fetch a complete example

This Python example requests the graph once and prints references to the material it uses.

```python
import json
from urllib.request import urlopen

url = "https://api.yople.org/v1/graphs/harvest-network/bundle"
with urlopen(url, timeout=15) as response:
    bundle = json.load(response)
print(bundle["snapshot"], bundle["url"])
for item in bundle["related"]:
    print(item["kind"], item["id"], item["url"])
```

JSON detail responses include `kind`, `id`, `data`, `url`, `sha256` and `snapshot`. The digest identifies the [underlying source file](verification.md). Preserve the source URL and snapshot when saving results.

## Page through results

List responses include `items`, `total`, `limit`, `offset`, `next_offset` and `snapshot`. Keep your filters fixed, follow `next_offset` until it is null and restart if the snapshot changes.

- Keep `q` to 120 characters or fewer.
- Request 1 to 25 items per page. The default is 10.
- Use an offset from 0 to 9999. Follow `next_offset` until it is null. For bulk access, [download the archive](offline.md).

## Handle limits

Use GET, HEAD or OPTIONS. For MCP requests, use the [separate connector](agents.md). Cache repeated reads locally. Plan for approximately 60 requests per minute per IP at each edge location. Clients on a shared network may share the limit.

On HTTP 429, wait for `Retry-After` before trying again. For a 400, check the query and bounds. For a 404, copy the ID and collection from the current catalog. Avoid repeated retries on persistent failures.

## Read these docs programmatically

Fetch the [page directory](https://docs.yople.org/llms.txt) or the [full manual](https://docs.yople.org/llms-full.txt) as plain text. Each page links to its original Markdown. Request a single guide directly if you only need one example.

```sh
curl -fsS -H 'Accept: text/markdown' https://docs.yople.org/readiness/
```

## Playground workspace

The operation list comes from this API’s OpenAPI 3.1 contract. Search, plan and bundle examples are ready to edit. The editor, response and request history stay on one page. You can copy the response or export cURL, Python, JavaScript and Rust without running the exported code.

Drafts, saved requests and bounded history stay in local browser storage; response bodies are not persisted. A Basic Auth username can be saved with the request. The tab keeps passwords, bearer tokens and API key values in memory for the selected origin and authentication settings. Running a request sends them to that origin. Reloading or changing the origin or authentication settings clears those values. Exported code uses placeholders for recognized credential fields. Review free text before sharing: arbitrary secret recognition is not guaranteed.

Import one cURL command, paste an OpenAPI document, choose a file or load an HTTPS OpenAPI URL. Imports prepare the editor; they do not run the described operation. Remote APIs must support CORS for your Playground origin. When a server blocks browser access, copy cURL or import a downloaded schema file. Browser security does not need to be disabled.

Yople is read-only. Imported methods that can change external data are labeled before explicit execution. Cancel stops the browser waiting; it cannot undo a request already received by a server. Graph plans are displayed for review, never executed.
