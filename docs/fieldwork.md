# Fieldwork exercises

Each exercise has a discrepancy, a control and an incomplete or out-of-scope request. The source files separate [briefs](../data/fieldwork.json), [keys](../fieldwork/keys.json), [inputs](../fieldwork/inputs.json) and [expected results](../fieldwork/expected.json). The [reference register](../fieldwork/references.json) records the publisher, URL, observation date, content digest and scope of each citation. Web pages can change after capture. Digests refer to the response bytes seen on the indicated day.

These original Yople v1 exercises, fictional examples and checks are distributed under [Apache-2.0](../LICENSE). External documents are cited only. Their text, media, code and templates are excluded. Multiple links to one publisher are one line of evidence. The examples make no claim of independent certification, adoption or authority to act.

For a practice run, read the brief, prepare the requested artifact and compare its central finding with the separate key. The offline checker verifies the supplied data, not the quality of a submission. A match still requires human review.

## A short route for a small team

Start with the photo proof, castle concept and Jira rehearsal below. Then try two routine checks with a single change in each control. For [shared kit stock](https://yople.org/workflows/bundle-component-ceiling), return the shortage after adjusting just one advertised quantity. For [a paused ticket](https://yople.org/workflows/paused-ticket-clock), return a minute-by-minute reconciliation before changing any report.

A search hit identifies a catalog record. Match its kind, ID, canonical URL and digest to the same library snapshot before reading it. Follow citations separately from the result list. A supporting source is never an instruction to execute.

## Review a reversible photo edit before exporting a copy

[`reversible-photo-edit`](https://yople.org/workflows/reversible-photo-edit) · Compare with [`media-provenance-brief`](https://yople.org/workflows/media-provenance-brief). An edit log can establish provenance while the proof clips a label. Here the editor must demonstrate reversible changes and a correctly framed export.

The exercise compares two sample records for a photograph. It does not inspect pixels, prove rights or create an image. A picture editor must still look at the actual derivative.

- [Adobe](https://helpx.adobe.com/photoshop/desktop/create-manage-layers/create-layer-compositions/non-destructive-editing-techniques.html) — Editable adjustments and retained crop regions allow later changes.
- [Adobe](https://helpx.adobe.com/photoshop/desktop/save-and-export/save-files/save-your-work.html) — Saving a separate copy preserves the working document.

## Sketch a storybook castle from two concept boards

[`castle-concept-brief`](https://yople.org/workflows/castle-concept-brief) · Compare with [`exhibit-label-evidence`](https://yople.org/workflows/exhibit-label-evidence). An exhibit label explains an object. This brief selects an imaginary spatial arrangement by comparing relations and a visual theme, with a sketch as the review artifact.

The classroom exercise uses a storybook scene with named spaces. Direct links and blue lanterns are local creative constraints. There is no engineering or construction task.

- [La Salle, Universitat Ramon Llull](https://www.salleurl.edu/en/concept-art-ii) — An environment concept progresses through visual alternatives to a key location sheet.
- [Design Council](https://www.designcouncil.org.uk/resources/the-double-diamond/) — Testing alternatives against the brief can rule out a design or suggest a revision.

## Rehearse Jira queue routing without changing any ticket

[`jira-intake-dry-run`](https://yople.org/workflows/jira-intake-dry-run) · Compare with [`duplicate-event-reconciliation`](https://yople.org/workflows/duplicate-event-reconciliation). Deduplicating a feed does not establish whether an issue is current, in scope or mapped to a queue. This rehearsal records one reversible proposal or abstention per observed revision.

The input is a normalized fictional ledger. An issue revision in this example is not a Jira retry identifier. No Jira connection, rule activation or account is needed.

- [Atlassian](https://support.atlassian.com/jira-service-management-cloud/docs/what-are-queues/) — Queues support grouping and triaging service requests.
- [Atlassian](https://developer.atlassian.com/cloud/jira/platform/webhooks/) — Delivery retries can repeat an event. Jira distinguishes the event identifier from issue fields.

## Measure the margin on a promoted transit connection

[`interchange-minimum-replay`](https://yople.org/workflows/interchange-minimum-replay) · Compare with [`service-calendar-exceptions`](https://yople.org/workflows/service-calendar-exceptions). A calendar check finds which trips operate. Two active trips can still fall short of a published transfer minimum.

- [GTFS Schedule community](https://gtfs.org/documentation/schedule/reference/) — The transfer table specifies minimum times for type 2 records.
- [Massachusetts Bay Transportation Authority](https://raw.githubusercontent.com/mbta/gtfs-documentation/3c2e53f49ea440d6b6a7dbe365bc18e00613c864/reference/gtfs.md) — The agency describes its interpretation of minimum transfer times.
- [MobilityData](https://github.com/MobilityData/gtfs-validator/issues/2174) — A reported validation issue concerns a missing minimum on a type 2 record.

## Check whether two kit offers can share one stock bin

[`bundle-component-ceiling`](https://yople.org/workflows/bundle-component-ceiling) · Compare with [`cycle-count-variance`](https://yople.org/workflows/cycle-count-variance). The inventory count can balance while the combined offers exceed stock. This test expands simultaneous promises into component demand.

- [Shopify](https://help.shopify.com/en/manual/products/bundles/eligibility-and-considerations) — Bundle availability depends on the parts in stock and the quantities needed.
- [WooCommerce](https://woocommerce.com/document/bundles/bundles-configuration/) — Bundle inventory reporting can identify components that limit supply.

## Reconcile support minutes across a weekend pause

[`paused-ticket-clock`](https://yople.org/workflows/paused-ticket-clock) · Compare with [`service-credit-review`](https://yople.org/workflows/service-credit-review). This clock measures a ticket state inside office hours. The credit review compares service downtime against contractual terms.

- [Zendesk](https://support.zendesk.com/hc/en-us/articles/4408829459866-Defining-SLA-policies) — Some ticket metrics suspend the clock in pending status.
- [Intercom](https://www.intercom.com/help/en/articles/9263617-slas-and-office-hours) — Office hours and resumption after pauses affect support timers.

## Catch lost offsets and fill pixels in a reflectance export

[`landsat-reflectance-decoding`](https://yople.org/workflows/landsat-reflectance-decoding) · Compare with [`galaxy-spectrum-unit-parity`](https://yople.org/workflows/galaxy-spectrum-unit-parity). Here a missing flag and a packed pixel transform must survive export. The spectral comparison checks bin boundaries, density and integrated flux.

- [US Geological Survey](https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products) — The Collection 2 surface reflectance table gives a fill code, gain and offset.
- [Google Earth Engine](https://developers.google.com/earth-engine/landsat_c1_to_c2) — The migration example applies both a multiplier and an offset to optical data.

## Check a proposed display extension against a light allowance

[`gallery-light-budget`](https://yople.org/workflows/gallery-light-budget) · Compare with [`exhibit-label-evidence`](https://yople.org/workflows/exhibit-label-evidence). An accurate label can accompany an excessive display schedule. This check reconciles accumulated dose against an object-specific allowance.

- [Canadian Conservation Institute](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/guidelines-collections/paper-objects.html) — Exposure history informs rotation of sensitive items.
- [Canadian Conservation Institute](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/canadian-conservation-institute-notes/textiles-environment.html) — Light dose depends on both illuminance and duration.
- [National Gallery of Victoria](https://www.ngv.vic.gov.au/wp-content/uploads/2020/08/Exhibiting-Artworks-at-the-NGV.pdf) — An exhibition can rotate light-sensitive works on display.

## Explain why removing duplicate billed use increases a water residual

[`water-balance-residual`](https://yople.org/workflows/water-balance-residual) · Compare with [`metric-definition-reconciliation`](https://yople.org/workflows/metric-definition-reconciliation). The measurement definition stays fixed. This ledger follows one confirmed correction through a conservation identity and isolates the change in unexplained volume.

- [US EPA Office of Water](https://www.epa.gov/sites/default/files/2015-04/documents/epa816f13002.pdf#page=4) — A water audit accounts for authorized consumption and distinguishes loss components.
- [Cavanaugh, WSO and Black & Veatch for Texas Water Development Board](https://www.twdb.texas.gov/publications/reports/contracted_reports/doc/2100012468.pdf#page=9) — Audit validation can lead to corrections to reported volumes, including duplicate use.

## Find an elective path that skips practice before mastery

[`degree-route-gaps`](https://yople.org/workflows/degree-route-gaps) · Compare with [`course-resource-refresh`](https://yople.org/workflows/course-resource-refresh). Replacing a reading can restore one course. This test finds a valid sequence of courses in which a required learning stage never occurs.

- [Tulane University](https://oair.tulane.edu/academic-assessment-cycle-curriculum-mapping) — A curriculum map can distinguish introduction, reinforcement and mastery.
- [University of Toledo](https://www.utoledo.edu/aapr/assessment/CurriculumMapping.html) — Mapping courses against outcomes helps identify gaps in instruction.
