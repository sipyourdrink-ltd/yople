# Check the next task

A graph tells you what depends on what. Your own progress file tells the local planner which inputs have arrived. The planner prints a list of tasks without running them or sending any files.

## Supply evidence labels

From the [extracted library](offline.md), inspect the packaged graph.

```sh
python -B next_tasks.py graphs/harvest-network.json
```

Look in `needs_inputs` for missing evidence. Copy only the labels of the items you actually have into `available`. Keep your evidence files separate.

For this fictional exercise, save the following as `progress.json`.

```json
{
  "available": [
    "Lot events, pack conversions and recorded losses",
    "Timed bin counts, movement log and recount rules",
    "Packing list, masked transport forms, route and weight tolerances"
  ],
  "completed": [],
  "blocked": []
}
```

```sh
python -B next_tasks.py graphs/harvest-network.json progress.json
```

## Read the result

Two independent drafts should appear in `ready`. Give each analyst just the relevant inputs.

| ID | Draft | Stop condition to check |
| --- | --- | --- |
| `orchard-union:trace` | Lot lineage table | Missing receiving record or a loop in the lot history |
| `orchard-union:count` | Bin variance ledger | Movement outside the count window or an unresolved variance above the recount limit |

Check the actual drafts against the graph's `acceptance` and `stop_if` fields. Put a stalled task in `blocked`. Each of its dependents stays in `waiting`.

## Stop for a person

For the exercise, assume both analysts have finished and checked their work. Keep the same available inputs and replace the empty `completed` array with `["orchard-union:trace", "orchard-union:count"]`. Run the command again.

Now `human_review` includes `orchard-union:manifest`. The logistics lead must reconcile counts, weights and destinations. Give the reviewer the drafts and unresolved questions. A missing packing list still prevents review.

The planner rejects an attempt to mark a review complete or insert a company's internal output into `available`. After an independent review, the recipient can start a separate company graph with the reviewed artifact as an external input. Custom compositions remain plans. The progress checker accepts packaged graphs only.

For a general schedule without local state, request the [graph plan over HTTP](api.md).
