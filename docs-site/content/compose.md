# Compose a virtual enterprise

A virtual company groups roles, procedures and workflows around one deliverable. An enterprise joins companies that exchange a specific result. Each receiving team sets its own acceptance test.

## Follow the harvest

Open [Harvest Network](https://yople.org/enterprises/harvest-network). Follow each deliverable into the next team's inputs.

| Producer | Handoff | Recipient's checks |
| --- | --- | --- |
| [Orchard Union](https://yople.org/companies/orchard-union) | Reviewed harvest manifest | Market Desk checks revision, case units and destinations. |
| [Market Desk](https://yople.org/companies/market-desk) | Aggregate pantry receipts | Pantry Trust reconciles totals by reporting period and omits supplier and recipient details. |
| [Pantry Trust](https://yople.org/companies/pantry-trust) | Reviewed appeal evidence file | The person responsible for the appeal checks what the evidence supports before publication. |

The manifest belongs with the buyer. A charity reporting on aggregate deliveries only needs the receipts. Avoid sending the full chain of source documents to every team.

## Build a shorter chain

In the [enterprise composer](https://yople.org/enterprises#compose), choose Orchard Union and Market Desk. Inspect the matching input and the displayed acceptance check. Choose **Download plan JSON** to save it locally. You can edit the acceptance text in the downloaded file.

You can also save this example as `custom-enterprise.json` in the [extracted library](offline.md).

```json
{
  "members": ["orchard-union", "market-desk"],
  "handoffs": [{
    "from": "orchard-union",
    "to": "market-desk",
    "artifact": "Reviewed harvest manifest",
    "acceptance": "Check the revision, case counts and destination units."
  }]
}
```

```sh
python -B compose.py custom-enterprise.json
```

Check that the result ends in **Aggregate pantry receipts**. The planner preserves the logistics review before the buyer can rely on the manifest. To compare the full three-company chain, run `python -B compose.py enterprises/harvest-network.json`.

## Resolve a rejected handoff

Use the exact artifact label on both sides. Each receiving input has one producer. Check for cycles, missing companies and disconnected results. The final chain needs one deliverable. If two labels have different meanings or units, agree on a documented conversion before connecting the teams.

The composer validates the shape of a plan. Only people with the relevant evidence can confirm its contents. For a packaged graph, [check which drafts can start](readiness.md).

## Reuse the same studio

Compare [Night Sky Exhibition](https://yople.org/enterprises/night-sky-exhibition) and [Accessible Evidence Exhibition](https://yople.org/enterprises/accessible-evidence-exhibition). Both send a **Synthetic exhibit source packet** to Gallery Studio and a reviewed copy deck to Language Lab.

For the astronomy exhibit, Sky Archive needs reproducible counts for a simulated galaxy survey. For the medical exhibit, Evidence Office needs the limitations of fictional evidence to remain visible on teaching panels. The handoff label matches, but the reviewers need different evidence. Keep real patient information out of both plans.
