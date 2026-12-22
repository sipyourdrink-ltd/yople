# Academic Paper Lab

A library wants to know whether a new search aid helps readers solve technical problems. A report says four tasks improved and two regressed. Before printing a percentage, the editor asks how many matched tasks were planned and where the missing outcomes went.

Follow the [Academic Paper Lab graph](https://yople.org/graphs/academic-paper-lab) or try one of the exercises below. The cases are fictional. Each workflow has a supervised procedure, an example to decide and a separate comparison key. The exercises prepare a decision for a person. They have no access to research data or publishing accounts.

## Design the study

The [study design team](https://yople.org/companies/study-design) starts with a question and ends with a human decision on a specific protocol.

1. [Frame the question](https://yople.org/workflows/research-scope). Define success on the reader's task. A relevant search hit alone cannot show that the reader solved the problem.
2. [Read the closest prior study](https://yople.org/workflows/research-prior-art). Spot the same underlying experiment in a preprint and its later published version. Look for evidence against the proposed effect.
3. [Check use and coverage](https://yople.org/workflows/research-rights). A searchable title page can coexist with a missing final chapter. Record which uses each edition permits and which passages are actually accessible.
4. [Lock the comparison](https://yople.org/workflows/research-protocol). Specify matched tasks, the scoring rule, missing outcomes, costs and state resets before inspecting answers.
5. [Review the protocol](https://yople.org/workflows/research-design-review). Record the limits of the decision. Collecting observations is a separate activity.

## Audit the evidence

The [evidence team](https://yople.org/companies/evidence-audit) needs both a reviewed protocol and an observation package. A plan cannot supply its own observations.

- [Freeze the inventory](https://yople.org/workflows/evidence-freeze). Match planned IDs to observed IDs. Two runs for one item cannot fill a gap for a different item.
- [Recompute the comparison](https://yople.org/workflows/evidence-rerun). For a complete set of 20 fictional tasks, ten pass in both conditions, four fail in both, four improve and two regress. The baseline passes 12 and the candidate passes 14. The paired difference is 2/20, or 10 percentage points.
- [Check competing explanations](https://yople.org/workflows/evidence-reconcile). If one condition reused prior answers or received more time, state how that changes the comparison.
- [Decide what the archive supports](https://yople.org/workflows/evidence-review). Keep exclusions, uncertainty and known limitations next to the accepted results.

Try the [paired-count kit](https://yople.org/automations#evidence-rerun) with the same four cells but 21 planned tasks. The missing pair holds the estimate. Even a complete table needs an independent check of row identity, scoring and selection. The arithmetic alone cannot establish significance or generality.

## Review the paper

The [paper review team](https://yople.org/companies/paper-review) receives reviewed evidence and an article brief. It can prepare a candidate for human judgment.

1. [Map claims to evidence](https://yople.org/workflows/paper-claims). Trace a number to a field, version, formula and denominator. Record the strongest interpretation the data support.
2. [Draft from the result table](https://yople.org/workflows/paper-draft). Write the methods, results and limits. Then reconcile the title, abstract, captions and reader copy against the same source.
3. Ask two independent readers to [check the wording](https://yople.org/workflows/paper-text-review) and [reproduce the artifacts](https://yople.org/workflows/paper-repo-review). Give both the same revision. Keep their first reports separate.
4. [Reconcile the reports](https://yople.org/workflows/paper-reconcile). Match the objections to actual passages. Correct, rebut with a locator, narrow the claim or retain the open finding. Rebuild affected files.
5. [Review the candidate](https://yople.org/workflows/paper-human-review). A decision on one revision does not carry over to a changed reader copy. The graph stops here.

## Rehearse locally

From the extracted [offline catalog](https://yople.org/yople.zip), run the following commands. Save the JSON below as a separate local progress file named `study.json`.

```json
{
  "available": ["research-brief"],
  "completed": ["study-design:research-scope"],
  "blocked": []
}
```

```sh
python3 -B compose.py enterprises/academic-paper-lab.json
python3 -B next_tasks.py graphs/academic-paper-lab.json study.json
python3 -B export_record.py workflow research-scope --format md
```

The prior-art and rights checks can proceed in parallel. The protocol waits for both. The readiness tool cannot accept a human decision. When a reviewed artifact exists, use it as an input to the next team's standalone graph. Keep progress and real observations private.

## Transfer the exercise

A field team compares two sampling methods across fixed locations. It can use the same registration and matching rules. A duplicated sample from one site cannot substitute for the missing site. Record the missing pair, investigate the sampling conditions and narrow the report if the comparison remains incomplete.

These original exercises teach review practices. They do not establish institutional, legal or journal requirements.
