# Twelve workflow pilots

These are original Yople practice cases. They supplement the 161 workflows in the imported snapshot. The references describe related professional work. They do not validate the exercises, endorse Yople, establish market demand or supply permissions. Existing SOPs govern the review boundary. Any invented threshold, template or local rule in a case applies only to that exercise.

## Why these are separate

The comparison uses the nearest existing task in the imported catalog at [1372f00](https://github.com/sipyourdrink-ltd/yople/tree/1372f00eb5aacbb092cdfacf65f5ee30050f9410/data/workflows). Check the trigger, decision, deliverable and acceptance condition before adding a variant. This is an editorial comparison, with no claim of exhaustive semantic matching.

| Pilot | Existing task | Distinction | Public reference |
| --- | --- | --- | --- |
| [AI Use-Case Risk Intake](https://yople.org/workflows/ai-use-case-risk-intake) | [ai-governance-review](../data/workflows/ai-governance-review.json) | Before a system exists, map changed decisions to people and review owners. The existing review checks controls on registered systems. | [NIST AI RMF Playbook, Map 1](https://airc.nist.gov/airmf-resources/playbook/map/) |
| [AI Tender Requirement Matrix](https://yople.org/workflows/ai-tender-requirement-matrix) | [bid-scope-comparison](../data/workflows/bid-scope-comparison.json) | Before bids arrive, turn buyer needs into testable evidence requests. A bid comparison normalizes scope and prices after offers arrive. | [UK Government, Guidelines for AI procurement](https://www.gov.uk/government/publications/guidelines-for-ai-procurement/guidelines-for-ai-procurement) |
| [WCAG Release Gate](https://yople.org/workflows/wcag-release-gate) | [keyboard-focus-recovery](../data/workflows/keyboard-focus-recovery.json) | A release-wide evidence register covers complete user journeys and multiple criteria, including failures and recovery. The earlier workflow follows focus through a dialog. | [W3C evaluation methodology](https://www.w3.org/TR/WCAG-EM/) and [WCAG 2.2](https://www.w3.org/TR/WCAG22/) |
| [Clinical Data Interoperability Preflight](https://yople.org/workflows/clinical-data-interoperability-preflight) | [consumer-contract-replay](../data/workflows/consumer-contract-replay.json) | Check a synthetic FHIR handoff against a named receiving profile and reference rules before exchange. A generic API replay compares observed consumer behavior. | [HL7 FHIR R5, validation](https://hl7.org/fhir/validation.html) |
| [Digital Ingest Risk Triage](https://yople.org/workflows/digital-ingest-risk-triage) | [preservation-transfer-check](../data/workflows/preservation-transfer-check.json) | After transfer, inspect format versions and dependencies to queue preservation work. Matching file counts and digests alone establishes receipt. | [NARA Digital Preservation Framework](https://www.archives.gov/preservation/digital-preservation/risk) |
| [Scope 3 Data Quality Triage](https://yople.org/workflows/scope-3-data-quality-triage) | [dataset-impact-lineage](../data/workflows/dataset-impact-lineage.json) | Check how well supplier activity and proxy factors represent a reporting boundary. Field lineage by itself can leave material representativeness gaps hidden. | [GHG Protocol, Scope 3 Standard, table 7.6](https://ghgprotocol.org/sites/default/files/standards/Corporate-Value-Chain-Accounting-Reporing-Standard_041613_2.pdf#page=78) |
| [AI Workload Energy Baseline](https://yople.org/workflows/ai-workload-energy-baseline) | [finops-spend-audit](../data/workflows/finops-spend-audit.json) | Normalize measured energy to accepted work under a fixed measurement boundary. Spend and token counts alone cannot establish this baseline. | [Green Software Foundation, SCI energy and functional units](https://sci.greensoftware.foundation/) |
| [Situation Report Evidence Assembly](https://yople.org/workflows/situation-report-evidence-assembly) | [grant-outcome-report](../data/workflows/grant-outcome-report.json) | Reconcile rolling partner updates at an incident cutoff and prevent double counting across corrections. A grant report tracks periodic performance against funded targets. | [OCHA, Situation Report](https://knowledge.base.unocha.org/wiki/spaces/imtoolbox/pages/42047193) |
| [Agent Tool Permission Review](https://yople.org/workflows/agent-tool-permission-review) | [agent-delegation-boundaries](../data/workflows/agent-delegation-boundaries.json) | Compare a single task with declared tool operations and approval requirements, even when there are no child agents. Delegation review checks scope along a parent chain. | [Claude Code, permissions](https://code.claude.com/docs/en/permissions) |
| [Data Story Reproducibility Pack](https://yople.org/workflows/data-story-reproducibility-pack) | [figure-data-reconciliation](../data/workflows/figure-data-reconciliation.json) | Rebuild every quantitative claim in a story from a pinned extract, including filters and prose qualifiers. The existing figure check reconciles plotted values to cells. | [UK Government Analysis Function, reproducible analysis](https://analysisfunction.civilservice.gov.uk/support/reproducible-analytical-pipelines/) |
| [Investigate a radio audience drop](https://yople.org/workflows/radio-listener-disconnects) | [incident-postmortem](../data/workflows/incident-postmortem.json) | Separate a possible interruption from an audio defect before assigning a cause. Compare route counts only when they refer to the same instant and the route totals do not overlap. | [Icecast server statistics](https://icecast.org/docs/icecast-2.4.1/server-stats.html) and [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) |
| [Verify scheduled job recovery after a manual rerun](https://yople.org/workflows/scheduled-run-recovery) | [data-freshness-triage](../data/workflows/data-freshness-triage.json) | Check which launch produced a correct result before reporting automatic recovery. | [Distributed Periodic Scheduling with Cron](https://sre.google/sre-book/distributed-periodic-scheduling/) and [Data Processing Pipelines](https://sre.google/sre-book/data-processing-pipelines/) |

The energy exercise covers the energy numerator per accepted task only. A complete carbon intensity calculation requires other inputs. The clinical exercise uses a fictitious local profile for a nonpatient directory. The tool review compares an owner-supplied list on paper. It does not inspect a live environment.

## Another scheduled run to review

A fictional seed bank archives a daily inventory. On Monday the automatic
export fails and a curator creates a verified copy by hand. On Tuesday the
scheduler launches job S4. Its log reports success, but the archive still
lists Monday's copy. The curator should keep Tuesday open and ask the archive
operator to trace S4. If the operator finds a readable inventory from S4
covering Tuesday's expected batches, the reviewer can confirm Tuesday's run.
This check leaves Monday's automatic failure on the record.

## Paired controls for maintainers

These public test vectors contain spoilers. Keep them out of the agent-facing task and any blind evaluation. The `problem` object isolates one failed check from each case. Shallow-merge `replace` over it to create the corrected fixture. Hold other evidence fixed and complete. The first fixture should raise the named discrepancy in the answer key. The second should clear that single discrepancy while preserving all remaining findings and human review requirements.

```json
[
  {
    "id": "ai-use-case-risk-intake",
    "problem": {
      "paths": [
        "main",
        "deferred"
      ],
      "review_owners": [
        "main"
      ]
    },
    "replace": {
      "review_owners": [
        "main",
        "deferred"
      ]
    },
    "expect": "All routing paths have a named reviewer and fallback."
  },
  {
    "id": "ai-tender-requirement-matrix",
    "problem": {
      "required": 100,
      "demonstrated": 80
    },
    "replace": {
      "demonstrated": 100
    },
    "expect": "Every required item is in the demonstration using the same scoring rule, irrespective of the eventual score."
  },
  {
    "id": "wcag-release-gate",
    "problem": {
      "candidate": 18,
      "success": 18,
      "error_recovery": 17
    },
    "replace": {
      "error_recovery": 18
    },
    "expect": "Both required routes have candidate-specific evidence in the prescribed environment."
  },
  {
    "id": "clinical-data-interoperability-preflight",
    "problem": {
      "required_identifiers": 1,
      "observed": 0,
      "profile_checked": false
    },
    "replace": {
      "observed": 1,
      "profile_checked": true
    },
    "expect": "The named fixture and receiver profile match, with an explicit result for the identifier requirement."
  },
  {
    "id": "digital-ingest-risk-triage",
    "problem": {
      "objects": 3,
      "version_guidance": 2,
      "dependencies_complete": 2
    },
    "replace": {
      "version_guidance": 3,
      "dependencies_complete": 3
    },
    "expect": "All three objects have version guidance and documented dependencies."
  },
  {
    "id": "scope-3-data-quality-triage",
    "problem": {
      "total": 1000,
      "covered_a": 600,
      "covered_b": 500,
      "shared": 200,
      "uncovered": 0
    },
    "replace": {
      "uncovered": 100
    },
    "expect": "The overlap-adjusted union plus the explicitly uncovered amount reconciles to total activity. The missing share remains open."
  },
  {
    "id": "ai-workload-energy-baseline",
    "problem": {
      "wh": [
        240,
        225
      ],
      "accepted": [
        80,
        60
      ],
      "reported_wh_per_accepted": [
        2.4,
        2.25
      ]
    },
    "replace": {
      "reported_wh_per_accepted": [
        3,
        3.75
      ]
    },
    "expect": "Both intensities recompute from the accepted task counts."
  },
  {
    "id": "situation-report-evidence-assembly",
    "problem": {
      "prior_households": 140,
      "revised_households": 125,
      "people": 30,
      "combined": 155
    },
    "replace": {
      "combined": null,
      "shown_households": 125,
      "shown_people": 30
    },
    "expect": "The revised figure supersedes its predecessor and the units remain distinct."
  },
  {
    "id": "agent-tool-permission-review",
    "problem": {
      "required": [
        "list",
        "read"
      ],
      "proposed": [
        "list",
        "read",
        "publish"
      ]
    },
    "replace": {
      "proposed": [
        "list",
        "read"
      ]
    },
    "expect": "All and only the declared reading tasks have proposed operations."
  },
  {
    "id": "data-story-reproducibility-pack",
    "problem": {
      "from_rate": 0.4,
      "to_rate": 0.5,
      "relative_percent": 10
    },
    "replace": {
      "relative_percent": 25
    },
    "expect": "The relative increase equals the change divided by the original rate."
  },
  {
    "id": "radio-listener-disconnects",
    "problem": {
      "east": 6,
      "west": 16,
      "total": 22,
      "reported": 44
    },
    "replace": {
      "reported": 22
    },
    "expect": "The total already covers both routes. Correcting the count leaves the cause unresolved."
  },
  {
    "id": "scheduled-run-recovery",
    "problem": {
      "expected_slot": "07:00",
      "launch_slot": "07:00",
      "trigger": "scheduled",
      "launch_id": "F3",
      "completed_id": "F3",
      "succeeded": true,
      "output_id": "F2",
      "output_checked": true
    },
    "replace": {
      "output_id": "F3"
    },
    "expect": "Even when two boards have identical departures, only the output traced to F3 completes the evidence for the scheduled 07:00 run."
  }
]
```

## How to evaluate usefulness

Start with five comparable synthetic cases per workflow. Freeze the input versions and assign the same acceptance checklist to a reviewer who cannot see which drafts used Yople. Alternate the order of assisted and unassisted runs, using different cases to reduce recall. Measure preparation time, missed issues, unnecessary stops and rounds of rework. Record sample sizes and uncertainty before extending to new domains.

For voluntary reuse measurement, count a second completed draft on a different case within 30 days. Exclude page views, crawler traffic, downloads and automated test repetitions. Keep any local study records separate from the public site. Never send confidential data to a public search or connector. No pilot results are claimed here.
