# Check your first workflow

Try [WCAG Release Gate](https://yople.org/workflows/wcag-release-gate) with a fictional release. Your goal is to prepare an evidence register for the person reviewing accessibility.

## 1. Check the fit

Read **Inputs**, **Deliverable** and **Stop if**. This workflow covers several user journeys. If your only question is where keyboard focus returns when a dialog closes, start with [Keyboard focus recovery](https://yople.org/workflows/keyboard-focus-recovery) instead.

## 2. Gather evidence

Pick a build, a test environment, the user journeys and the accessibility criteria under review. Record the source of each check. Leave missing evidence visible.

A fictional registration form needs a receipt page and a way to recover from an expired invitation. Here is one row you could prepare.

| Field | Example |
| --- | --- |
| Journey and state | Register · expired invitation |
| Candidate | Build R52 |
| Environment | Keyboard only, desktop |
| Evidence | No recording or manual notes for R52 |
| Status | Awaiting retest |
| Owner | Accessibility reviewer |

## 3. Ask an assistant for a draft

Open **View prompt** on the workflow page, then **Copy prompt**. We recommend Claude. Paste it into Claude or another assistant with web access and add this fictional task.

```text
Build R52 has a passing keyboard test for the receipt page.
The expired invitation path has no recorded test.
Draft the evidence register, identify the retest owner and stop
before any release decision. Cite the source workflow.
```

Check each claim against your inputs. A passing receipt test leaves the error path unresolved. A missing result also tells you nothing about whether that path will eventually pass.

## 4. Compare the result

Open the practice case on the workflow page and write your own assessment before revealing the reference answer. The site uses fictional examples and publishes its answer keys. For a blind review, use a separate private example.

For a workflow that shows only dependencies, agree on the deliverable and acceptance test with your reviewer before drafting. [Compare record types](records.md).
