# Verification exercises

Use this collection to determine how far specific evidence supports a proposed result. Original examples are fictional. Each workflow records the inputs, decision, repair and independent handoff, plus a discrepancy, a corrected control and a hold. Read the card and examples before the answer.

- [Workflow briefs](../data/verification.json)
- [Case, control and hold inputs](../verification/inputs.json)
- [Narrative keys](../verification/keys.json) and [expected structured outcomes](../verification/expected.json)
- [Reference register](../verification/references.json) with publisher and methodological scope
- [Two transfer contexts per workflow](../verification/transfer.json)

The examples and checks are original material under Apache-2.0. External references are cited for methodological context and remain subject to their own terms. The registers provide the context for individual decisions and their relation to existing catalog work.

Extract the offline Yople archive, open a workflow and its fictional input records, then run `python3 -B check_verification.py --show` to evaluate the executable cases without opening the expected results. Run `python3 -B check_verification.py` to compare the executable results with the separate keys. An executable match confirms the supplied exercise values. A qualified human must still assess the underlying source evidence.

## Decision boundaries

In data analysis, retain the exact input roster, multiplicity and support when comparing outputs. In release and preservation work, tie evidence to the precise artifact and ensure the reader can reproduce its use without undeclared inputs. In environmental and collection observations, preserve the time interval and qualified spatial or temporal support. A missing observation remains unsupported.

All work is limited to public methodological references and supplied synthetic evidence. No external service, installation, observation, publication or enforcement operation is performed by the supplied exercises.

## Study paths

The 73 workflows each have an executable fictional case, control and hold. The 11 core evidence-review exercises include three project-maintenance decisions. The 19 map representation, 15 aggregate measurement, seven archive and civil-time, and 21 tabular metadata exercises supply different input contracts and acceptance evidence.

| Path | Start with | Decision |
| --- | --- | --- |
| Export and comparison | [Export row multiplicity](https://yople.org/workflows/export-row-multiplicity) | Check selected members and multiplicity, then compare values under the declared contract. |
| Project release | [Distribution test binding](https://yople.org/workflows/distribution-test-binding) | Match candidate provenance, exact receipt bytes and artifact-specific execution. |
| Observation evidence | [Qualified zero observation](https://yople.org/workflows/qualified-zero-observation) | Establish observation coverage and readiness before including a reported zero. |
| Map representation | [Raster affine cell area](https://yople.org/workflows/geometry-raster-affine-cell-area) | Read the declared representation, compute its expected semantics and check the candidate. |
| Aggregate measurement | [Overall variance](https://yople.org/workflows/aggregate-overall-variance) | Preserve the denominator, membership and sufficient statistics when combining groups. |
| Archive integrity | [Archive replica fixity](https://yople.org/workflows/archive-replica-fixity) | Compare version-specific fixity against independent replica receipts. |
| Time normalization | [Normalized instant order](https://yople.org/workflows/normalized-instant-order) | Interpret documented offsets to reconstruct an order and retain ties. |
| Tabular metadata | [Typed composite primary key](https://yople.org/workflows/table-typed-composite-primary-key) | Decode semantic cell values under the declared schema before checking constraints. |

## Reporting aggregate values

The offline checker rejects nonfinite numbers and decimal tokens whose value
changes when read as binary64 and written back in its shortest decimal form.
For example, `0.12500` is accepted. Both `1e-400` and `0.12500000000000001`
stop the file check before an exercise can silently change their values.

Aggregate exercises use exact fractions of the supplied decimal values until
the final output. Report whole numbers as integers. For a non-integral result,
compare the finite binary64 number shown in the answer, with no additional
rounding or tolerance. For example, an annual change of 25/3 percent appears
as 8.333333333333334. A nonzero fraction too small to display as a nonzero
number requires a hold. The display-precision exercise uses its stated
decimal increment and rounds once, with ties to even.

For the temperature and tile examples, keep temperature differences at the
supplied precision. Add 273.15 for an on-scale Celsius reading only. Compute
the nominal tile resolution from the declared ratio. Both conversions use
the supplied decimal values and one conversion to a finite JSON number.
Do not round to a fixed number of places. Stop if a positive resolution
cannot be represented as a positive number.
