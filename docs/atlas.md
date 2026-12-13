# Atlas · local rehearsal

Use synthetic data only. Each example compares one declared quantity against a local rule. Positive values call for review. Zero is a match on that rule alone. Missing, extra or out-of-domain fields put the example on hold. The human reviewer must check the stated contextual stops before interpreting a number. This checker cannot determine whether a source is reliable or an action is authorized.

In the extracted Yople directory run `python3 check_atlas.py` with Python 3.10 or later. To try another example, copy a case from `atlas/inputs.json` and call `check_atlas.evaluate(workflow_id, record)` from Python. Keep `fictional` set to true. Use integers from 0 through 1000000000 in the named units. The brief uses Python notation. // rounds a quotient down, % takes the remainder, ** is exponentiation and abs returns magnitude.

Compare the three results against `answers/atlas.json` after the rehearsal. Save a draft with the workflow ID, input revision, units, arithmetic, status and any variance. Record the relevant assumption and the reviewer’s disposition outside the calculation. Never infer permission from a match.

The project references in `atlas/sources.json` establish topic context only. These examples, numeric rules, fixtures and answer keys are original Yople material. There is no external endorsement or measured adoption claim.
