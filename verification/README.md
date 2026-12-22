# Verification practice

Each workflow has a fictional discrepancy, corrected control and incomplete or ambiguous case. Open the workflow before its keys, then review each variant in `verification/inputs.json`. Record the evidence, repair and limits of any conclusion.

Run `python3 -B check_verification.py --show` from the extracted Yople folder to compute the executable examples without opening the expected results, and `python3 -B check_verification.py` to compare them. The source guide lists where the decisions can transfer.

These exercises use synthetic evidence. The checker does not install software, read external resources, perform observations or establish independent review. A matching example supports the narrow decision in the fixture. Do not supply real private data or rely on a fixture to authorize a reader-facing or production change.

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
