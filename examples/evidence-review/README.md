# Review a decision with incomplete evidence

Use these fictional examples to practice reviewing evidence offline. Choose a
case, write the smallest claim the evidence supports, then change one fact
and review it again. Each record ends at a human decision.

| Portable Record v1 | First observation | Change one fact |
| --- | --- | --- |
| [Consolidated copies](consolidated-copy-review.json) | The school still prints from card A. Removing B would affect a shared copy outside the decision. Keep both. | The queue now reads H4 and a test print succeeds. Submit A alone for owner review. Keep B. |
| [Interrupted import](interrupted-import-review.json) | Page two conflicts with a saved slip. Keep the first page and the previous checkpoint. | The current reader replays the corrected batch. Three distinct slips survive. |
| [Pinned consumer](pinned-consumer-retirement.json) | A clean install fails on a nested dependency. Keep the source available. | Move every consumer to the verified replacement. Test installation with an empty cache and prove rollback. Submit the resulting inventory for review. |
| [Contribution after a squash](patch-retention-review.json) | A later branch contains an unmatched change. Preserve that head. | Locate the change at a fixed upstream revision, verify all heads in a fresh restore and record which hosting settings would be lost. |
| [Scope of a receipt](receipt-claim-scope.json) | The reader observed inclusion of a record. Correctness is still unknown. | Supply an independent replay on the same revision with a known result. The replay supports that one result. It cannot establish every policy claim. |
| [Service window](service-window-reconciliation.json) | Seven confirmed minutes and five unobserved minutes give a range of 7–12. An allowance of eight lies inside it. | Complete the observation with no additional failure. Seven minutes fit the allowance. At a limit of six, the original evidence already proves an overrun. |

## Check one original at a time

A school coordinator can use the [lesson card case](consolidated-copy-review.json)
to compare a reader's dependency with the scope of a decision. Assume the
retention review is complete, the recovery copy is independent and the
inventory lists every affected copy. A reference in an old meeting note
is historical. A print queue fetching the same name is a live dependency.

A theatre archivist faces a different problem. A prompt book reproduces
cue C7 as printed text. The production needs its handwritten timing marks.
An isolated restore from the combined volume loses those marks. Keep C7
even if the director signed off on the printed edition. If the archivist
recovers the exact annotated page from an independent collection, a second
reader must verify that it opens with all marks visible. Check the live
references and affected copies again before asking the owner to review C7.

For each source, record the following in a separate row.

| Original and version | Retained edition | Restore and readers | Effect of the proposed action | Finding and handoff |
| --- | --- | --- | --- | --- |
| A, revision 2 | H4 | Restored. Queue uses H4 after the test. | Local copy only | Send the local retirement proposal to the school coordinator. |
| B, revision 1 | H4 | Restored. No remaining readers. | Local and shared copies | Keep B. The owner considered only the local copy. |
| C7, annotated page | Prompt book 3 | Timing marks missing | Local copy only | Keep C7. Ask the archivist for the annotated page. |

Suppose the coordinator approves retiring only local A revision 2 in favor
of H4. Record that match for A alone. If H5 replaces H4 before review, ask
for another comparison and decision.

A reviewer may record that a decision matches only when the named original,
version, surviving edition, action and full set of affected copies still
agree. A changed edition reopens the review. No result authorizes removal.

## What will the next backup contain?

Change one fact in the [school case](consolidated-copy-review.json).
The queue prints from H4, but a second reader exists. The school office
backs up the lesson cards every Friday. On Tuesday the job is idle. Its
timer is waiting for Friday and the saved job still selects loose cards.
Last Friday's backup restores A revision 2. Will next Friday's?

Ask the job owner to rehearse the scheduled configuration on a fictional
copy with H4 present and loose A absent. Record the trigger, input rule,
run ID and recovery point. For an incremental backup, include the base
and every required increment. Have a second reader recover A revision 2
from that point and compare it with the frozen inventory.

| Observation | Finding for A |
| --- | --- |
| The job succeeds but the recovered folder contains only B. | Keep A. The job skipped it without failing. |
| An earlier recovery point contains A. The new point lacks a required increment. | Keep A. Ask the job owner for the complete chain. |
| The scheduled rule now includes H4. An isolated replay of that rule restores A revision 2 from H4 with all required features. | Send A alone for owner review if the other checks still pass. |

The same test works on paper. A theatre's weekly packing list still
names the loose cue sheet C7. Have the touring crew pack a rehearsal kit
using the list without access to C7. If the kit lacks the handwritten
marks, keep C7 even when the archive holds an exact copy. Once the list
names the annotated volume and a second reader finds every mark in the
packed kit, give the result to the archivist for review.

## How much space could the school recover?

The school needs 50 MiB. A reviewer adds up four entries in the lesson
folder and gets 132 MiB. Use this inventory to check the proposal. Each row
names a regular file on a conventional filesystem. The last column gives
the allocated space for the underlying file, in MiB.

| Proposed name | Device | Inode | Total hard links | Allocated MiB |
| --- | --- | --- | --- | --- |
| lessons/audio | 1 | 11 | 2 | 96 |
| lessons/chart | 1 | 12 | 2 | 16 |
| lessons/chart-copy | 1 | 12 | 2 | 16 |
| lessons/index | 1 | 13 | 1 | 4 |

Group entries by device and inode. The audio has another name outside
the folder. Both names for the chart appear here, so count its 16 MiB
once. With the index, the estimate is **20 MiB**, short of the target.
Keep the proposal on hold. If the second chart name must stay, only
**4 MiB** qualify.

Run `python3 -B examples/evidence-review/reclaim.py` to check the first
calculation. The [calculator](reclaim.py) uses only the sample rows.
Assume a complete inventory of distinct entries with stable link counts.
Open files, retained snapshots and shared extents can delay or reduce
the actual gain. Check available space separately after any approved
action. Verify recovery separately by restoring the required copy.

## Which slips survive an interrupted import?

Use the [depot case](interrupted-import-review.json) with two sheets of
paper. On one, list the slips saved so far. On the other, record who owns
the import. Each handoff gives the new reader a fresh revision number.
The checkpoint marks the last **complete batch**, even when individual
pages from the next batch have already been saved.

Start with an empty ledger and checkpoint C0. Each depot numbers its own
slips. A page must pass every check before any of its rows can be added.

| Observation | Ledger after review | Checkpoint |
| --- | --- | --- |
| A, revision 4, saves North 7 and South 7 for one crate each. | Two slips, two crates. The numbers are local to each depot. | C0 |
| Page two lists North 8 for one crate, then North 7 for two. | Still two. Hold the whole page and ask North to resolve the conflict. | C0 |
| B takes revision 5 at the same displayed time. A sends a late success. | Keep both slips. Ignore A's result. A late failure also leaves B's status alone. | C0 |
| B replays page one. North corrects page two to North 8 and North 7 for one crate each. B confirms this is the last page. | Three slips, three crates. Only North 8 is new. | Propose C1 for review. |

A second reader should obtain the same three slips after replaying both
corrected pages again. If the handoff sheet lacks the current revision,
keep C0 and ask the import owner to establish who can finish the batch.

A gallery can use the same procedure for a paper loan register. Two
lenders each send a box labelled 7. Keep both lender names with their
box numbers. If a replacement registrar takes the ledger, a tally from
the previous registrar cannot close it. Check the signed handoff and
every sheet before the current registrar proposes a final count.

## Read one case

From the checkout root, use the normal import command.

```sh
python3 -B import_record.py examples/evidence-review/receipt-claim-scope.json --adapter portable-json@1
python3 -B -m unittest discover -s tests -p test_evidence_examples.py
```

Inspect `record.data.brief`, the ordered `ir.steps` and the final role's
approval gates. Publication stays disabled. The importer reads one local
file and produces a review report. There is no automatic change to a service,
a repository or an invoice.

The JSON files here are standalone envelopes. Their URL fields describe
candidate IDs. They are outside the hosted catalog. The [raw records](workflows/)
use compact sorted UTF-8 JSON with a final newline. Each `sha256` covers the
raw file. The example snapshot hashes the compact, sorted JSON mapping from
ID to file digest without a final newline. A digest verifies consistency
within this set. It establishes no independent endorsement of an outcome.
