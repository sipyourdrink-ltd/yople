# Applied AI exercises

Pick a decision, write the requested artifact using the fictional facts and record where the evidence ends. A second person or agent can repeat the check before opening the answer. Each workflow has one case and a separate key. No account, model call or live system is required.

In the [offline catalog](https://yople.org/yople.zip), open `index.html` or read `workflows/<id>.json`. Check the result against `answers/<id>.json` only after recording a finding. For a second pass, vary a boundary, remove an input or change the order of events. Which part of the finding changes? Stop at the draft even when all checks pass.

These 400 original exercises use task-specific conventions and invented records. The groups below describe their scope. The [agent governance set](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/governance.md) adds 24 paired decisions with machine-readable controls.

## Agent coordination

Sixteen cases test plans and handoffs. Start with [a missing prerequisite](https://yople.org/workflows/ai-plan-hidden-prerequisite). Draw the earliest feasible order from the required inputs. In [the interrupted draft](https://yople.org/workflows/ai-interrupt-safe-boundary), compare artifact revisions before choosing a checkpoint.

## Human oversight

Sixty-four cases cover intake, exceptions, disclosure, review and retirement. In [the shared score](https://yople.org/workflows/ai-purpose-fork), distinguish how many decisions the score influences from how many places display it. Keep a separate note for any remedy that needs confirmation.

## Training data

Sixty-four cases examine sampling, annotation, feature preparation and model fitting. Start with [a constrained sample](https://yople.org/workflows/ai-sample-strata-floors). Keep the reserved counts separate from the allocation of remaining slots. For [a bridged split](https://yople.org/workflows/ai-fold-bridge-components), track relationships before assigning rows.

## Model evaluation

Sixty-four cases cover benchmark design, scoring, calibration and comparison. In [pair coverage](https://yople.org/workflows/ai-test-set-pair-coverage), mark which combinations actually appear. In [alternative averages](https://yople.org/workflows/ai-macro-micro-ranking), record the denominator with each result.

## Retrieval and grounding

Sixty-four cases cover index updates, passage boundaries, retrieval and citations. Try [an out-of-order removal](https://yople.org/workflows/ai-index-delete-marker). Check the revision before deciding what remains visible. In [a table split](https://yople.org/workflows/ai-chunk-table-header), preserve the context needed to interpret a row.

## Inference operations

Sixty-four cases examine scheduling, capacity, cost, rollout and incident decisions. In [the next prompt chunk](https://yople.org/workflows/ai-prefill-interleave), separate the time reserved for decoding from the time left for other work. Assumed rates apply only to the case.

## Multimodal review

Sixty-four cases examine visual, textual, audio and video outputs. In [overlapping detections](https://yople.org/workflows/ai-tile-box-merge), translate local coordinates before deciding whether to merge boxes. For [a chart with two scales](https://yople.org/workflows/ai-chart-dual-scale), identify which axis belongs to each series before comparing heights.

## Search checks

The local stdio tool `search_workflows` weighs exact task words more heavily than related terms and keeps an exact ID first. The larger catalog changes term frequencies. The ordered top three for the two original pilot query sets are recorded in `applied/stdio.json`. The original pilot labels and previous community snapshot remain separate. Run `python3 verify.py --mcp` in the extracted archive with the test dependencies installed. The check rejects the loss of a previous relevant hit. The browser and hosted search use the separate shared catalog search implementation.
