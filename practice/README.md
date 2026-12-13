# Yople practice collection 2

Ten workflows come with fictional records, a contrasting control for each case and two extra examples that require a hold. A match means these functions reproduce the worked examples, including the expected discrepancies.

## Replay offline

Extract the complete archive and run either command in the extracted Yople directory. The checker uses only the Python standard library.

```sh
python3 check_practice.py --show
python3 check_practice.py
```

Both commands read the workflow list in `index.json` and the records in `practice/inputs.json`. The first prints the computed results without opening the answer key. The second compares all 22 outcomes with `answers/practice.json` and exits with an error if a result differs. Each group must contain its original case, control and any required hold. Duplicate JSON keys are rejected.

For a classroom exercise, distribute the input and task description separately from the checker and answer key. These public examples are unsuitable for a blind evaluation.

## What the fixtures measure

| Fixture | Data and scope |
|---|---|
| invoice-alias-collision | Rows contain vendor, unique reference, service period, synthetic bill label, amount and currency. Only preverified aliases and full reversals with known references are modeled. Potential excess requires review. |
| identifier-roundtrip-loss | Independent row keys join two text snapshots. A changed suffix after 15 identical digits is flagged as suspect. The check cannot establish how a spreadsheet changed a value. |
| agent-stop-reason-replay | Messages contain sender, message kind, text and delivered artifact IDs. Ignore any recorded tail after the first terminal condition. Exact reviewer verdict and complete artifact labels are required in this toy protocol. No content assessment occurs. |
| form-error-routing | The fixture models error destinations and direct edits independently. It never submits a form or tests browser focus. |
| judge-order-swap | Labels use one-based positions in AB, BA, then AB again. The swap denominator excludes ties, abstentions and incomplete observations. Each comparison uses a frozen fictional pair. No inference about human or model bias follows. |
| reflow-breakpoint-loss | Manually supplied visibility states sample the two failing edges and passing neighbors. No assertion covers unsampled widths. The map is a local exception in this fixture. Live zoom and keyboard checks remain pending. |
| service-calendar-exceptions | One shared validity interval, ISO weekdays and explicit additions or removals model a fictional Monday holiday. Only dates in the approved test schedule are compared. This is a small service-set example, without GTFS ingestion or routing. |
| table-header-paths | Each cell contains a value, ordered explicit header IDs and intended labels. Real markup, implicit associations and assistive technology announcements require manual checks. |
| headline-risk-baseline | Each row holds lost bags, trips and duration in days. The event definition and population are assumed comparable. A zero baseline has no ratio. No causal claim is tested. |
| kitchen-loss-profile | Weighed service rows contain meals, spoilage kg, preparation kg and plate kg. Pool meals before normalizing. Unmatched notes are excluded, and a tie retains all largest categories. |

All inputs are small, well-formed examples. Keep real financial, employment, health and personal records outside this exercise. The check performs no external action, approval, certification or Yople runtime execution.
