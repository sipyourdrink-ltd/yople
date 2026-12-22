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

## Challenge a central claim

Apply this exercise before locking a high-impact comparison, then again when the manuscript makes a material inference. For a routine metadata correction, compare the changed field in every reader copy and recheck its approval scope. Escalate if the correction changes meaning.

Freeze a packet with a candidate hash, a verbatim claim and locator, allowed evidence, primary comparison, decision rule and a falsifier. Remove the authors' defense. Identify the editor and a separate retester. Use only material each reviewer may inspect. Log missing access. A restricted source may justify a narrower review.

| Lens | Question the reviewer must answer |
|---|---|
| Claim scope | Which population, comparator, time period and quantifier survive a literal reading? |
| Construct and workload | Did the task actually require the behavior in the claim? Find a case that succeeds without it. |
| Design and confounds | Could order, leakage, task difficulty, time budget or a second change explain the difference? |
| Inference and precision | What is the independent unit? Recompute paired discordance, uncertainty and exclusions. Which effects remain plausible? |
| Counterevidence | Find a failure stratum, withdrawn result or adverse example. Does the limitation reach the headline? |
| Prior art and novelty | Read the closest competing result and its exceptions. What precise contribution remains? |
| Provenance and independence | Which sources share data, a generator, implementation or assumptions? What independent check could fail differently? |
| Evaluated configuration | Which revision, options and defaults produced the result? Can the published recipe recreate them? |
| Reproducibility and access | Can a permitted recipient start from the distributed bundle and recover the table without local caches? |
| Reader-facing consistency | Does a changed number or qualification reach every title, abstract, caption, export and submission field? |

### Four passes

For the extended panel, give each lens one separate assignment per pass. This yields 10 supporting reads, 10 opposing reads, 10 critiques and 10 explanations. Keep the two initial groups blind to each other. An assignment can return insufficient evidence. A small team can cover multiple lenses, disclosing shared readers and methods. Record actual people or sessions, model families, inputs and dependencies. Forty assignments do not establish forty independent observations.

1. **Support.** Derive the strongest defensible statement from exact evidence. State the narrowest assumptions and the observation that would defeat it.
2. **Oppose.** Build the strongest fair counterexample. Find the exact passage at risk. Check whether the paper already concedes the point wherever the claim appears.
3. **Critique both.** After both records are sealed, try to refute each. Check arithmetic from inputs and inspect the actual source passage. Reject a misquotation even when the criticism sounds plausible. Collapse copies of one observation under one origin.
4. **Explain.** Compare definitions, samples, settings, measurements and inference. Identify the smallest discriminating check, its predicted outcomes and the observation obtained. Where both sides agree, test their strongest shared assumption. Preserve dissent and mark unavailable tests open.

Use one row per lens and claim. Keep the first two cells in separate files until both are complete.

```text
round | candidate hash | claim ID and locator | lens | supporting evidence | opposing evidence
critic and checks of both | common origin | cause or shared assumption | deciding test and result
severity | disposition | editor and diff | affected outputs | new hash | fresh retester and evidence | residual dissent
```

### Correct and recheck

Correct the canonical source, rebut with a verifiable locator, narrow the inference or keep it open. Save the diff and rebuild all dependent files. A reader who did not make the edit must repeat the deciding test against the revised hash. Reopen dependent claims after a change to inputs, scoring or settings. Preserve the earlier record. Precommit a limit, for example three rounds, and stop early when no material defect remains and changed outputs pass. At the limit, missing evidence or a material dispute means **hold**. More votes cannot resolve it. Only the responsible human decides what may leave the team.

**Worked example.** A fictional study says “the new index improves search for every department.” Its overall result is 14 versus 12 successes in 20 pairs. Two tasks regressed. Does either fact settle the department claim? Neither group has a department breakdown. The critic rejects both the universal claim and the argument that two task losses prove a department declined. The deciding test needs department labels and per-department paired counts. If those labels were never collected, replace the sentence with “In these 20 tasks, 14 searches succeeded with the new index and 12 with the baseline. Four improved and two regressed.” Remove the department claim from the abstract and slide caption. A fresh reader recomputes the totals from the frozen rows and checks the new files. Department effects remain unknown.

**Further reading.** [Registered Reports](https://www.cos.io/initiatives/registered-reports) illustrates protocol review before data collection. The [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist) separates claim scope from empirical support. [ACM SIGSIM's evaluation guide](https://sigsim.acm.org/conf/pads/2026/blog/artifact-evaluation/) distinguishes access from reproduction. [Du and colleagues](https://arxiv.org/abs/2305.14325) and [Debate or Vote](https://proceedings.neurips.cc/paper_files/paper/2025/hash/934252acd87f254d5d4672fbde283bd2-Abstract-Conference.html) use different comparison conditions. Neither establishes an optimal panel size for manuscript review. The four passes above are a practice design.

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
