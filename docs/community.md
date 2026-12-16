# Community decisions and review package

The lending and onboarding workflows distinguish evidence that often looks interchangeable:
returned versus complete, an open calendar versus an available kit, prepared
versus collected, and a requested alias versus a registered alias.

| Workflow | Content language | Decision and output |
| --- | --- | --- |
| `kit-return-readiness` | Russian | Match all pieces and the actual return event before calculating ready-at. |
| `kit-loan-window` | English | Compare physical readiness, separately staffed pickup and return events, and unchanged reservation buffers. |
| `kit-handoff-review` | Simplified Chinese | Require the complete correct kit, matching request and due time, witnessed collection and a different reviewer. |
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
| `reusable-session-packing` | Simplified Chinese | Add each reusable item's simultaneous peak to all single-use supplies and compare the departure load with a tote limit. |
| `reminder-anchor-review` | Russian | Compare fixed and completion-based recurrence using matched evidence and an explicit lead time. |
| `trace-transcript-review` | English | Reconcile a declared tool call count with retries in a fictional TRACE transcript. |
| `trace-historical-window` | Russian | Compare every independent archive observation with the stated time bounds for one record. |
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
Selecting a site language does not translate the record. JSON, YAML and Markdown
exports preserve each record's `locale` and exact source-file digest.
