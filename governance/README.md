# Agent governance exercises

Use Python 3.12 or later. Run `python3 -B check_governance.py` in the extracted Yople archive or `python3 -B static/check_governance.py` in a source checkout. No service, account or network access is needed.

Choose a card from `workflows/` and the corresponding pair from `governance/inputs.json`. Use a separate preparer and reviewer. For each variant write the decisive fact, finding, uncertainty and stopping point. In the archive, compare with the corresponding key in `answers/` and the status in `answers/governance.json`. In source use `governance/keys.json` and `governance/expected.json`. A review status means the local note can advance to a human. A hold preserves the unresolved facts. Neither permits an operation.

The checker tests these exact fictional pairs and basic missing-input guards. It assumes the stated context and cannot validate real assertions, signatures, timestamps, identities or arbitrary inputs. Each case uses a local rule. The linked RFCs give technical context and do not prescribe the fictional rules.
