# Run a multilingual newsroom exercise

[Open the dependency graph](https://yople.org/graphs/multilingual-newsroom) · [Build an enterprise](https://yople.org/enterprises#compose) · [Download the offline catalog](https://yople.org/yople.zip)

A project issues a notice about a preview feature. A partner repeats the notice. A second language edition appears the next morning. Then the project changes one limit. Which records belong to the first event, and what must the desk check again?

Start with the [assignment desk](https://yople.org/companies/newsroom-intake). Use fictional records. The exercises prepare decisions for people and have no access to a publishing system.

## Follow one report through three desks

| Desk | Work the team can prepare | Decision reserved for a person |
| --- | --- | --- |
| [Story assignment](https://yople.org/graphs/newsroom-intake) | Inspect the primary record. Group syndicated copies and check the scope of reuse in parallel. | A rights reviewer resolves uncertain uses. A different editor accepts the question, evidence cutoff and reviewer assignment. |
| [Bilingual edition](https://yople.org/graphs/newsroom-edition) | Prepare the claims, spending allowance and schedule. Match each translation to the reported facts. | An independent reader checks both revisions. The release manager compares the manifest with the decisions. |
| [Corrections and delivery](https://yople.org/graphs/newsroom-verification) | Compare the supplied public captures with the manifest and trace a reported error across versions. | Review the recovery options. The incoming lead states what remains open and accepts the handoff. |

The first handoff carries a reviewed story assignment. The second carries a reviewed bilingual edition manifest. A separate operator would have to provide the actual delivery observations. The two records serve different purposes.

## Try three decisions

1. **The versions have identical claim IDs.** The original says customers *can enable* the feature. The translation says it *is enabled*. The [language coverage kit](https://yople.org/automations#newsroom-bilingual-review) checks identifiers and revisions. A bilingual reader must still detect the change in meaning. [Open the translation exercise](https://yople.org/workflows/newsroom-bilingual-review).
2. **One receipt has never arrived.** The [spending kit](https://yople.org/automations#newsroom-spend-reserve) uses integer millionths of a US dollar. It keeps pending amounts at their maximum and returns a hold on any pending item. In the [budget exercise](https://yople.org/workflows/newsroom-spend-reserve), calculate what would fit if a separate decision allowed unrelated work alongside a reserve. The arithmetic cannot release a charge or authorize a request.
3. **A slot appears empty.** The [slot kit](https://yople.org/automations#newsroom-slot-recovery) takes elapsed UTC slots. A partial pair remains unresolved. Count each event once and exclude future slots. Preserve the original target time and record the actual delivery time separately. [Open the recovery exercise](https://yople.org/workflows/newsroom-slot-recovery).

All three kits contain synthetic examples. Inspect their local outputs before use. The adapters carry no active connections. Import into an external workspace has not been verified.

## Reproduce the handoffs offline

From the extracted `Yople` directory, run these commands with Python 3.12.

```sh
python -B verify.py
python -B compose.py enterprises/multilingual-newsroom.json
python -B next_tasks.py graphs/multilingual-newsroom.json
```

The first command checks the packaged data. The second rebuilds the plan from the two exact handoffs. The third lists missing inputs. To see a handoff block a later task, save this fictional file as `progress.json` outside the archive.

```json
{
  "available": ["Candidate releases", "Prior event ledger", "Asset permissions"],
  "completed": ["newsroom-intake:source"],
  "blocked": []
}
```

Run `python -B next_tasks.py graphs/multilingual-newsroom.json /path/to/progress.json` with the actual path. The event grouping step is ready. The rights check needs a person. The assignment waits for both, even if the next team has spare time. Marking the human check as completed in the progress file is rejected.

## Find an exercise by role

| Procedure | Workflows |
| --- | --- |
| [Assignment and rights](https://yople.org/sops/sop-desk-01) | [Admit a source](https://yople.org/workflows/newsroom-source-admission), [group copies](https://yople.org/workflows/newsroom-event-deduplication), [check individual assets](https://yople.org/workflows/newsroom-rights-review), [commission the story](https://yople.org/workflows/newsroom-assignment-brief) |
| [Evidence and independent review](https://yople.org/sops/sop-desk-02) | [Trace claims](https://yople.org/workflows/newsroom-claim-ledger), [compare languages](https://yople.org/workflows/newsroom-bilingual-review), [review the pair](https://yople.org/workflows/newsroom-independent-review) |
| [Scheduling and release](https://yople.org/sops/sop-desk-03) | [Retain unresolved amounts](https://yople.org/workflows/newsroom-spend-reserve), [recover slots](https://yople.org/workflows/newsroom-slot-recovery), [check the manifest](https://yople.org/workflows/newsroom-edition-approval) |
| [Delivery and correction](https://yople.org/sops/sop-desk-04) | [Verify pages and feeds](https://yople.org/workflows/newsroom-feed-readback), [trace a correction](https://yople.org/workflows/newsroom-correction-triage), [compare rollback options](https://yople.org/workflows/newsroom-rollback-review), [hand off an incident](https://yople.org/workflows/newsroom-incident-handoff) |

## Sources and maintenance

These are original fictional exercises. The [AP principles](https://www.ap.org/about/news-values-and-principles/) and [Reuters standards](https://reutersagency.com/about/standards-values/) offer background on verification and editorial independence. See the [RSS specification](https://www.rssboard.org/rss-specification), [W3C language guidance](https://www.w3.org/International/questions/qa-html-language-declarations) and [incident management chapter](https://sre.google/sre-book/managing-incidents/) for technical context. Local thresholds, examples and handoffs belong to this exercise.

The [workflow definitions](../data/newsroom.json), [roles, procedures and organizations](../newsroom/records.json) and [answer keys](../newsroom/keys.json) are separate. New records extend the staged catalog while preserving the upstream files. After changing calculation definitions or metadata, run `python -B scripts/newsroom_kits.py` and inspect the generated downloads. Build the offline catalog before running the newsroom tests.
