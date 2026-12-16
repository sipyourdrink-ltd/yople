# Agent governance

An agent has a permit and a signed request to move a crate. The response never arrives. The destination ledger shows a move to the right bay for the right crate, with a different operation ID. What can the examiner say about the original request?

Start with [the disputed move](https://yople.org/workflows/disputed-crate-commit). Change the ID in the ledger and write down which conclusion changes. The local rule keeps retries frozen in both cases. Neither a permit nor an entry in a ledger establishes physical arrival.

This set has 24 paired cases. Each pair varies one field. A reviewer can compare the original and changed finding without running a tool or contacting a service.

| Decision | Starting point |
| --- | --- |
| Determine which model and policy were observed together | [Runtime pair](https://yople.org/workflows/runtime-pair-check) |
| Check whose authority an agent is using | [Participant map](https://yople.org/workflows/principal-seat-map) |
| Revisit a decision that crossed a policy change | [Queued work](https://yople.org/workflows/policy-cutover-queue) |
| Decide what a receipt covers | [Destination field](https://yople.org/workflows/receipt-field-boundary) |
| Identify two reports from a single observer | [Mirrored reports](https://yople.org/workflows/mirror-origin-test) |
| Close a retired agent's scheduled work | [Residual jobs](https://yople.org/workflows/agent-exit-schedule) |

## Rehearsal

In the [offline archive](https://yople.org/yople.zip), pick a pair in `governance/inputs.json`, write the finding and the remaining uncertainty for each variant, then compare with `answers/<id>.json`. Run `python3 check_governance.py` from the extracted Yople directory to check all fixture statuses. Use Python 3.12 or later. The checker is limited to the supplied fictional inputs and does not appraise real signatures, identities, models or systems. A review result sends a finding to a second reader. Neither result authorizes an action.

## Scope of the references

These original fictional exercises use local rules. The RFC links on each workflow identify background concepts. The exercise-specific deadlines, exceptions, mappings and thresholds have no standards status.

- [RFC 9334](https://www.rfc-editor.org/rfc/rfc9334.html#section-10) describes several ways to evaluate freshness. A challenge is one option. An appraisal can cover a subset of components.
- [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) separates the current actor from historical participants. A local record of who requested work is a separate source of evidence.
- [RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html#section-4) discusses caching status. [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1) addresses revocation. Queue and job records still need reconciliation.
- [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html#section-2) allows authorization details with type-specific meaning. [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.3) discusses limiting privileges and intended receivers.
- [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html#section-2.1) explains signature components. The log exercises use [RFC 9162](https://www.rfc-editor.org/rfc/rfc9162.html#section-2.1.4) as an analogy for consistency between checkpoints. Inclusion alone cannot rule out unrecorded activity.
- [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) discusses idempotence and retries. The warehouse chooses a stricter local rule.
