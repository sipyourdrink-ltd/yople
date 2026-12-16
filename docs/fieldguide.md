# AI field guide

These 192 exercises ask you to check a specific AI recommendation. Each of the six collections contains 32 independent tasks. All facts and rules belong to the fictional case. You can solve it on paper, in a local document or with a second reviewer. No running services or account required.

Start with the case. Write the requested artifact and mark any condition that stops the work. Have a second person or agent reproduce the decision from the original inputs. Then open the answer and check the limit on the conclusion. A correct draft gives no authority to change a real system.

## Spreadsheet review

[Copy a rate calculation](https://yople.org/workflows/ai-sheet-fill-anchors) diagonally. Name the two cells that should supply the factors before multiplying them. In a [subtotal after a row insertion](https://yople.org/workflows/ai-sheet-inserted-tail), find where the live data ends before trusting the displayed total.

## Software maintenance

[Trace an existing call](https://yople.org/workflows/ai-positional-slot-insertion) through an edited parameter list. Record the value received by each parameter in both versions. An unchanged argument count can hide a change in meaning.

## Localization

[Assign menu shortcuts](https://yople.org/workflows/ai-locale-menu-mnemonics) after translation. A letter can appear in a label and still be reserved by the interface. Check the whole menu before changing any wording.

## Teaching

[Schedule two recall exercises](https://yople.org/workflows/ai-spaced-recall-calendar) around a closure. Try both dates for the first review and follow the consequences through the second. Keeping to the schedule says nothing about how much a learner remembers.

## Research methods

[Check an average over an observation period](https://yople.org/workflows/ai-observation-step-mean). Draw the intervals, mark the reading in effect during each and state the assumption that lets you give an interval that value.

## Logistics planning

[A print room has twenty minutes](https://yople.org/workflows/ai-print-run-changeovers). The proposed order visits the same color twice. Include the initial setup and the time to switch in each direction before recommending a schedule.

## Offline checks

In the [offline library](https://yople.org/yople.zip), open `workflows/<id>.json` and save your finding before reading `answers/<id>.json`. For a portable record use `exports/v1/workflows/<id>.json` or the adjacent Markdown file. The keys stay separate.

The ordered top three results for the two original local MCP query sets live in `fieldguide/stdio.json`. Run `python3 verify.py --mcp` with the verification dependencies installed to compare against the original pilot labels and both earlier search snapshots. These 48 queries check continuity on familiar tasks. They do not measure coverage of all six new topics.
