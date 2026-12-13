# Read a catalog record

Start with the [library manifest](https://yople.org/library.json). For each entry keep its `kind`, `id`, canonical `url`, file `path` and `sha256`. Keep the manifest's `snapshot` when comparing several entries. The same ID can identify both a company and its graph.

## Six kinds of record

| Kind | API collection | What it tells you | Example |
| --- | --- | --- | --- |
| `workflow` | `workflows` | How a task progresses and where to stop | [Trace a split lot](https://yople.org/workflows/lot-trace-reconstruction) |
| `role` | `roles` | Who owns part of the work | [Business Intelligence Automations](https://yople.org/roles/bi-automations) |
| `sop` | `sops` | Which standard operating procedure governs the handoff | [Workflow contract](https://yople.org/sops/sop-ops-02) |
| `company` | `companies` | Which team produces one reviewed result | [Orchard Union](https://yople.org/companies/orchard-union) |
| `enterprise` | `enterprises` | Which companies exchange specific results | [Harvest Network](https://yople.org/enterprises/harvest-network) |
| `graph` | `graphs` | Which tasks depend on each other and require review | [Harvest Network graph](https://yople.org/graphs/harvest-network) |

Use the exact ID returned by search. For example, the workflow contract's [source JSON](https://yople.org/sops/SOP-OPS-02.json) uses `SOP-OPS-02` while its web page uses lowercase. Use the manifest's `path` for downloads and `url` for citations.

## Read a node

In the [graph JSON](https://yople.org/graphs/harvest-network.json), find `orchard-union:trace`. Its `workflow`, `role` and `sop` point to the first three examples above. Its `inputs` are the evidence to collect. Its `output` is the lot lineage table.

For each node, inspect `depends_on` before scheduling. A zero-length list only means that no earlier task is required. Confirm input availability separately. Then inspect `mode` and apply the acceptance and stop conditions. [Try the planner](readiness.md).

## Cite a result

Give the reader the canonical link, exact ID, snapshot and section or node used. Separate the public method from your own findings. A public graph explains how to reconcile quantities. Your records establish how many cases arrived.
