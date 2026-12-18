# Review a decision with incomplete evidence

Four original, fictional examples for a reviewer working offline. Choose a
case, write the smallest claim the evidence supports, then change one fact
and review it again. Each record ends at a human decision.

| Portable Record v1 | First observation | Change one fact |
| --- | --- | --- |
| [Pinned consumer](pinned-consumer-retirement.json) | A clean install fails on a nested dependency. Keep the source available. | Move every consumer to the verified replacement. Test installation with an empty cache and prove rollback. Submit the resulting inventory for review. |
| [Contribution after a squash](patch-retention-review.json) | A later branch contains an unmatched change. Preserve that head. | Locate the change at a fixed upstream revision, verify all heads in a fresh restore and record which hosting settings would be lost. |
| [Scope of a receipt](receipt-claim-scope.json) | The reader observed inclusion of a record. Correctness is still unknown. | Supply an independent replay on the same revision with a known result. The replay supports that one result. It cannot establish every policy claim. |
| [Service window](service-window-reconciliation.json) | Seven confirmed minutes and five unobserved minutes give a range of 7–12. An allowance of eight lies inside it. | Complete the observation with no additional failure. Seven minutes fit the allowance. At a limit of six, the original evidence already proves an overrun. |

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

The four JSON files here are standalone envelopes. Their URL fields describe
candidate IDs. They are outside the hosted catalog. The [raw records](workflows/)
use compact sorted UTF-8 JSON with a final newline. Each `sha256` covers the
raw file. The example snapshot hashes the compact, sorted JSON mapping from
ID to file digest without a final newline. A digest verifies consistency
within this set. It establishes no independent endorsement of an outcome.
