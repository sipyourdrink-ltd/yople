# Community decisions and review package

The lending and onboarding workflows distinguish evidence that often looks interchangeable:
returned versus complete, an open calendar versus an available kit, prepared
versus collected, and a requested alias versus a registered alias.

| Workflow | Content language | Decision and output |
| --- | --- | --- |
| `kit-return-readiness` | English | Match all pieces and the actual return event before calculating ready-at. |
| `kit-loan-window` | English | Compare physical readiness, separately staffed pickup and return events, and unchanged reservation buffers. |
| `kit-handoff-review` | English | Require the complete correct kit, matching request and due time, witnessed collection and a different reviewer. |
| `onboarding-alias-state-review` | English | Reconcile a synthetic reservation receipt, confirmation and approval without creating accounts or sending messages. |

The following groups add fictional decisions for independent review.
Each keeps its inputs, comparison case and expected output separate.

| Workflow | Content language | Decision and output |
| --- | --- | --- |
| `observed-feature-demand` | English | Compare exact observed and proposed issue IDs; equal totals can conceal a substitution. |
| `support-cumulative-deadline-capacity` | English | Check cumulative demand at every deadline, preserving an early deficit even when the final total fits. |
| `dashboard-replacement-quorum` | English | Require distinct successful receipts, mandatory feeds and a supplied minimum for one candidate; preserve the prior snapshot. |
| `copy-retention-completeness` | English | Match a fictional copy receipt to an explicitly exhausted inventory before calculating a supplied review date. |
| `protected-ripple-edit-review` | English | Check the full movement of every affected timeline clip against fixed protected ranges. |
| `volunteer-shift-reset-coverage` | English | Preserve prior duties, whole availability, eligibility and reset gaps while exposing uncovered work. |
| `reusable-session-packing` | English | Add each reusable item's simultaneous peak to all single-use supplies and compare the departure load with a tote limit. |
| `reminder-anchor-review` | English | Compare fixed and completion-based recurrence using matched evidence and an explicit lead time. |
| `trace-transcript-review` | English | Reconcile a declared tool call count with retries in a fictional TRACE transcript. |
| `trace-historical-window` | English | Compare every independent archive observation with the stated time bounds for one record. |
| `trace-outcome-brief` | English | Edit unsupported claims out of a partial appraisal, distinguishing missing and contradictory evidence. |

The package reuses the existing entity schemas. Its circulation role and lending
SOP define the handoffs. The Story Kit Library company produces a graph through
the existing organization builder. No new entity category or workflow executor
is introduced. Existing enterprise records remain usable with all export formats.

The company's two first drafts can be prepared independently. Matching consumes
the desk-capacity note and unit readiness table, plus the separately supplied
staffed events, request and reservations. The final review is held until the
proposed window and witnessed collection evidence agree. The proposed receipt
retains its request, kit and preparer IDs, pickup and due time. Both the reviewer
and the collection witness must differ from the preparer; the reviewer may also
be the witness, or may check a third person's witness record. Aggregate capacity
cannot substitute for actual staffed times.

## Photo restoration review

[`SOP-PHOTO-01`](https://yople.org/sops/sop-photo-01) adds one operating procedure
for a private, supervised restoration task. It reuses the existing
[`reversible-photo-edit`](https://yople.org/workflows/reversible-photo-edit) and
[`ai-edit-mask-spill`](https://yople.org/workflows/ai-edit-mask-spill) workflows,
and the heritage curator, visual editor and QA roles. No new workflow, role,
image processor or entity category is introduced.

The existing workflows check reversible exports and edit-region containment.
The additional procedure separates raw generated candidates, composites built
from the original and conventional deterministic derivatives. Each pass is
reviewed against the unchanged original. Rejected candidates cannot become the
next pass's source. Its handoff states which pixels were retained, which damage
remains and what cannot be inferred about the historical scene.

### Fictional transfer exercise

Use these supplied observations as a tabletop exercise with a second team.
There are no images to restore and no provider calls to make. The archive team
and a theater collection team apply the same rule to different fictional jobs.
The observations are assumed for this exercise; they are not measured evidence
about a real image. Review the procedure before reading the expected decision.

| Team and supplied evidence | Expected decision and next owner |
| --- | --- |
| Archive team: pass one removes a dust spot but alters the edge of a distant person's face. The prompt prohibited changes to people. | Reject the raw candidate. The visual editor starts any further permitted attempt from the unchanged original. The prompt supplies no evidence of preservation. |
| Archive team: a protection mask covers the foreground group but omits one distant person. Every checked mask pixel matches the baseline. | Hold the coverage claim. The curator completes the all-person review before the QA reviewer can assess preservation. Pixel equality within an incomplete mask is insufficient. |
| Theater collection team: two approved background dust cells change. The final lossless derivative keeps the original grid; every other decoded pixel matches the approved shared tone baseline. All people and semantic content are covered, the scene review finds no drift, and another reviewer has the exact output. A crease across a sleeve is retained and recorded. | Ready for the human picture editor's review, with a claim limited to the checked baseline and regions. Retain the crease; do not claim recovery of the sleeve's missing detail or permission to publish. |
| Theater collection team: a conventional deterministic fill changes pixels on a hand, while a face-similarity score remains high. | Reject the candidate. Determinism and facial similarity do not permit reconstruction of protected content. The visual editor returns to the original. |
| Archive team: a raw full-frame pass is rejected. Within the remaining pass budget, a fresh crop of the unchanged original yields a reviewed patch. A separate composite uses it only in one approved background defect region, retains the full source grid and independently passes all final checks. | Keep the rejected pass decision. Record the crop coordinates and candidate resampling. Present the composite as a separate GPT-derived draft for picture-editor review, with its source-pixel retention claim and retained damage. |
| Either team: wall mottling might be physical surface texture or photographic damage. | Leave the mottling unchanged and record the uncertainty. The curator must resolve its classification before that region becomes eligible for repair. |

These examples test decision transfer only. They do not validate an image
algorithm, establish complete coverage, prove identity or authorize release.
The catalog record contains the procedure and handoff checklist; this guide
contains the fictional comparisons so that the two do not duplicate each other.

## Provenance and rights

The three lending exercises, cases, role and SOP are original fictional Yople
material. Evergreen's [booking documentation](https://github.com/evergreen-library-system/Evergreen/blob/3b7ed019b16dc9b4ef770d3c5afee9d9dfeb51d6/docs/modules/circulation/pages/booking.adoc)
is contextual reading under its [CC BY-SA 3.0 documentation terms](https://github.com/evergreen-library-system/Evergreen/blob/3b7ed019b16dc9b4ef770d3c5afee9d9dfeb51d6/docs/modules/shared/pages/licensing.adoc).
Its prose, templates, screenshots and translations are not redistributed.

The alias exercise adapts the state distinctions in Amazon's
[employee onboarding SOP](https://github.com/aws-samples/sample-sop-mcp/blob/e012469e52180068f0ff3ad0d2ef3cd8bf499e8a/src/sop_mcp/resources/employee_onboarding_setup/employee_onboarding_setup.sop.md),
covered by the repository's [MIT-0 license](https://github.com/aws-samples/sample-sop-mcp/blob/e012469e52180068f0ff3ad0d2ef3cd8bf499e8a/LICENSE).
The adaptation uses synthetic IDs, omits requests for personal details, alias
registration, email and hardware selection, and adds request-bound receipts and independent
review. The original authors do not endorse this adaptation.

The additional exercises use topics from Othmane BLIAL's OpenClaw examples
(MIT), Valtteri Melkko's Benchmarks runbook (MIT), ZuyVladislav's copy-only
pattern (Apache-2.0), and Lune's revision request (CC BY 4.0 for material Lune
owns). Their procedures, calculations, cases and localized wording are newly
written. No prompt passage, form, media, real input or translation is included.
The original volunteer, packing and household prompts remain excluded from
raw import; their general topics do not authorize copying sensitive materials.
The [shared attribution](https://github.com/sipyourdrink-ltd/yople/blob/main/ATTRIBUTION.md#community-decision-references)
retains full MIT notices, author credits, pinned links and change descriptions
in the offline library, plugin and data package.

[`community/sources.json`](../community/sources.json) records the revisions,
file identity, terms and changes. The Yople records and original controls use
the repository's existing Apache-2.0 license. A linked reference does not change
its own license or supply permission to republish its contents.

The photo-restoration procedure and transfer cases are newly written generic
material. They include no photograph, private source identifiers or transcript.
The [OpenAI image guide](https://developers.openai.com/api/docs/guides/image-generation)
is cited for mask and consistency limitations. The
[FADGI Third Edition](https://www.digitizationguidelines.gov/guidelines/FADGITechnicalGuidelinesforDigitizingCulturalHeritageMaterials_ThirdEdition_05092023.pdf)
is cited for faithful reproduction and derivative-editing context. No source
prose, images or templates are reproduced, and no endorsement or conformance
claim is made. See the [source register](../community/sources.json).

### Reading a TRACE report

Start with the [fictional cases](../community/inputs.json). The first report
counts attempts. A request can have more than one. The archive case compares
the issue time with each independent observation of the same claim bytes.
The last case asks what a reviewer can write about a partially checked build.

These are separate exercises. A matching transcript cannot substitute for an
archive observation or an appraisal. None of the exercises verifies a signature,
accesses a registry, checks a real log or authorizes an action. A second person
reviews each draft. The supplied minutes, labels and decision rules belong to
these examples. See the [TRACE credits](../ATTRIBUTION.md#trace-documentation)
for the three guides and the [practice notes](../community/README.md) for input limits.

## Practice and limitations

The [case inputs](../community/inputs.json) and separate expected outputs support
local replay with `python3 static/check_community.py`. All names and events are
fictional. Minute-based lending and planning cases use one supplied day. The
TRACE archive exercise uses a common timeline that can span several days;
date and recurrence cases use their explicitly supplied bounds. No calendar, timezone, payments or real
inventory integration is claimed. A calculation cannot verify that physical
collection or account creation happened.

The supplemental checks trust the supplied evidence. They cannot authenticate
a reviewer, source snapshot, stock level, actual staffing, inventory bytes,
media permission or rollback. Capacity assumes divisible work available now
across interchangeable slots. Packing assumes immediate reuse and one slot
per unit. Copy review does not establish item identity, recoverability, legal
retention or permission to delete. Volunteer coverage is a local draft and
cannot provide the staffed-event evidence required by kit lending.

The individual case pairs are independent exercises. The separately specified
[`composition.json`](../community/composition.json) compares an actual fictional
readiness result with the proposed window and handoff receipt. It rejects a
different request or preparer even when the last receipt would pass by itself.
This is a receipt comparison, not an execution of the company graph.

Original-language terms and explicit English task terms are included in search.
The canonical workflow text and answer keys are in English. JSON, YAML and Markdown
exports preserve each record's `locale` and exact source-file digest.
