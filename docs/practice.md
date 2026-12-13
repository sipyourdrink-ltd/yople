# Ten checks with contrasting cases

These exercises use invented records. Work offline and keep the answer key apart from the task when practicing. A control changes one or more inputs to test how the finding should change. Matching a supplied answer establishes only that the example was understood. It gives no authority to submit, publish, pay, modify a live system or accept someone else’s work.

The [collection source](../data/practice.json) contains the cases, stages, review stops and separate answers. At build time each answer belongs in its own record. The cases and controls are public teaching material. Use fresh examples for a blind evaluation.

## How the checks differ

We compared the proposed decisions and acceptance tests with the [imported workflows](../data/workflows/) and [first ten pilots](../data/pilot.json). A broad review can consume a narrower report. In the three accessibility exercises, a wrong destination, a hidden action and a stale header require different evidence and separate fixes.

The references below document professional practice, reported failures or research. They do not certify the exercises or measure demand for them. Multiple sources sometimes describe the same standard. The thresholds and sample records belong to the fictional cases.

## Find repeat payments across supplier aliases

`invoice-alias-collision`

The [purchase check](../data/workflows/procure-to-pay-3way.json) can pass twice when payment history is split across supplier accounts. This exercise starts with settled vouchers. A full reversal removes an open exposure while a genuine recurring bill stays separate. The first pilot’s [tender matrix](../data/pilot.json) concerns evidence required before choosing a supplier.

[Richmond audit, p. 24](https://www.rva.gov/sites/default/files/2024-04/2024-08%20Citywide%20Continuous%20Auditing%20%204.4.24.pdf#page=24) · [Fort Worth audit, p. 3](https://www.fortworthtexas.gov/files/assets/public/v/1/internal-audit/documents/fy2025/2025-08-08-fy2025-q3-data-analysis-report-2025.003.3.pdf#page=3)

## Find identifiers changed by a spreadsheet round trip

`identifier-roundtrip-loss`

The [event reconciliation](../data/workflows/duplicate-event-reconciliation.json) sorts repeated events. Here an unchanged row can belong to a new collision group. Even a structurally valid file can lose key distinctions, a different question from the [clinical exchange preflight](../data/pilot.json). A parser issue illustrates one report and cannot establish how often this occurs.

[Microsoft on numeric conversion](https://support.microsoft.com/en-gb/excel/keeping-leading-zeros-and-large-numbers) · [Qwen-Agent issue 1135](https://github.com/QwenLM/Qwen-Agent/issues/1135) · [UK guidance for CSV files](https://www.gov.uk/guidance/using-csv-file-format)

## Separate an agent stop from completed work

`agent-stop-reason-replay`

The [budget workflow](../data/workflows/agent-budget-exhaustion.json) plans around scarce calls. The [permission pilot](../data/pilot.json) checks allowed operations. A recorded stop can conceal an incomplete task even when the budget and permissions were adequate. It checks artifact identifiers alone. A human still needs to assess their contents.

[AutoGen termination conditions](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/tutorial/termination.html) · [Cemri et al. on multi-agent failures](https://arxiv.org/pdf/2503.13657)

## Trace each form error to the field that fixes it

`form-error-routing`

The [release gate](../data/pilot.json) asks whether journeys have review evidence. The [status workflow](../data/workflows/assistive-status-feedback.json) checks announcements. Here the message may be correct while its link points to a different date field. The exercise separates target identity from the effects of editing a field directly.

[GOV.UK error summary](https://design-system.service.gov.uk/components/error-summary/) · [W3C form notifications](https://www.w3.org/WAI/tutorials/forms/notifications/)

## Measure answer reversals after swapping display order

`judge-order-swap`

The [grader calibration](../data/workflows/grader-calibration.json) tests an evaluator upgrade. The [AI intake pilot](../data/pilot.json) inventories changed decisions. This exercise holds the evaluator fixed and tests whether candidate identity survives a display permutation. Repeated orders isolate an additional source of variation. Research findings depend on the benchmark.

[Shi et al. on position bias](https://arxiv.org/abs/2406.07791) · [Wang et al. on answer order](https://arxiv.org/abs/2305.17926)

## Locate actions lost at intermediate viewport widths

`reflow-breakpoint-loss`

The [release gate](../data/pilot.json) inventories criteria and journey coverage. The [keyboard workflow](../data/workflows/keyboard-focus-recovery.json) follows focus into and out of a dialog. This exercise brackets an action hidden by viewport width without assuming a dialog or a change in focus. Its samples cannot establish a continuous failure range.

[WebAIM reflow tests](https://webaim.org/techniques/reflow/) · [French RGAA, test 10.11.1](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/)

## Check which trips run on a replacement holiday schedule

`service-calendar-exceptions`

The [passenger announcement check](../data/workflows/mobility-announcement-parity.json) compares messages across channels. The [situation report pilot](../data/pilot.json) reconciles partner updates at a cutoff. This calendar exercise checks the trips implied by a dated override against a promised set, including a deliberately empty day. It models schedule rules without running a journey planner.

[GTFS schedule reference](https://gtfs.org/documentation/schedule/reference/) · [MBTA calendar implementation](https://raw.githubusercontent.com/mbta/gtfs-documentation/3c2e53f49ea440d6b6a7dbe365bc18e00613c864/reference/gtfs.md)

## Trace data cells to the correct group headers

`table-header-paths`

The [release gate](../data/pilot.json) gathers evidence across journeys. The [reading order test](../data/workflows/bidi-reading-order.json) checks script direction and navigation. Here a number may look identical in two versions while its referenced region changes. The exercise models explicit header references only. It cannot predict a screen reader’s speech.

[W3C multi-level headers](https://www.w3.org/WAI/tutorials/tables/multi-level/) · [WebAIM data tables](https://webaim.org/techniques/tables/data)

## Put a relative risk headline in absolute terms

`headline-risk-baseline`

The [data story pilot](../data/pilot.json) can reproduce every number in a headline that still lacks scale. The [poll check](../data/workflows/poll-reporting-check.json) addresses comparability and significance in survey waves. Here the output must retain an absolute difference when the baseline is zero and a relative ratio is undefined. The transport example makes no clinical claim.

[The Journalist’s Resource on risk reporting](https://journalistsresource.org/home/risks-public-health-safety/) · [Making Sense of Statistics, section 4](https://fullfact.org/files/making_sense_of_statistics.pdf)

## Compare kitchen waste per hundred meals

`kitchen-loss-profile`

The [stock count check](../data/workflows/cycle-count-variance.json) resolves inventory discrepancies. The [energy pilot](../data/pilot.json) normalizes work against an energy boundary. This exercise separates kitchen losses by stage, accounts for unweighed volumes and excludes unpaired meal counts. The two worksheets support the categories. The pooled calculation is a teaching example.

[US EPA and LeanPath waste log](https://www.epa.gov/sites/default/files/2015-08/documents/food-waste-log.pdf#page=2) · [New South Wales food waste review](https://www.lovefoodhatewaste.nsw.gov.au/sites/default/files/2021-02/Your%20Business%20is%20Food%20-%20Food%20waste%20review%20form.pdf#page=1)
