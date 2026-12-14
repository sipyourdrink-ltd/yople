# Small-team exercises

Use a fictional case, change the input shown in the control, then identify the evidence missing in the hold example. These comparisons describe mock data. No result authorizes a write, publication, booking or commercial commitment.

In the extracted Yople folder run `python3 check_teamwork.py` with Python 3.10 or later. It reads local inputs and their separate expected results. The checker reports **review** for a discrepancy, **match** when the stated comparison clears, and **hold** for an incomplete or unsupported example. The designated reviewer still decides what to do.

The examples are bounded. A graph check returns one example cycle. Totals do not establish geometric packing, source counts do not establish truth and a signed revision tag does not grant authorization. Use one nonempty data set per exercise. Do not supply personal or live data.

This collection cites the [O*NET® 31.0 Database](https://www.onetcenter.org/database.html) from the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O*NET® is a trademark of USDOL/ETA. Yople selected and grouped occupational references, then wrote the fictional cases, thresholds, procedures and checks independently. USDOL/ETA has not approved, endorsed or tested these changes. The [source register](https://github.com/sipyourdrink-ltd/yople/blob/main/teamwork/references.json) identifies task IDs, activity codes, source versions and supplementary credits. No source instructions or raw task lists are distributed here.

## Scope of evidence

The [task statements](https://www.onetcenter.org/dl_files/database/db_31_0_csv/task_statements.csv) and [task-to-activity links](https://www.onetcenter.org/dl_files/database/db_31_0_csv/tasks_to_dwas.csv) are keyed by occupation and task. DWA means Detailed Work Activity. An activity match identifies similar work. A theme match supports the occupational setting only. Neither demonstrates demand for this particular exercise or the validity of its algorithm.

| Exercise | Occupation / task | DWA | Evidence |
|---|---|---|---|
| [Find circular Jira blockers before sprint planning](https://yople.org/workflows/jira-ticket-blocker-cycle) | 13-1082.00 / 21464 | 4.A.4.b.1.a.3 | Theme |
| [Narrow a reported regression to a release interval](https://yople.org/workflows/ticket-reproduction-window) | 15-1211.00 / 3465 | 4.A.1.a.2.j.3, 4.A.1.b.2.h.3, 4.A.4.b.4.e.4 | Theme |
| [Identify which document sections need fresh sign-off](https://yople.org/workflows/section-review-expiry) | 27-3042.00 / 3967 | 4.A.3.b.6.h.9 | Theme |
| [Work backward from a fixed milestone](https://yople.org/workflows/milestone-slack) | 13-1082.00 / 21473 | 4.A.2.b.4.a.2, 4.A.4.b.4.i.7 | Activity |
| [Detect double-booked backup owners during an absence](https://yople.org/workflows/backup-owner-coverage) | 43-1011.00 / 9713 | 4.A.4.b.1.f.4 | Theme |
| [Separate conflicting edits from independent draft changes](https://yople.org/workflows/document-branch-conflict) | 27-3042.00 / 3968 | 4.A.2.b.1.g.1 | Theme |
| [Distinguish reopened customer threads from internal notes](https://yople.org/workflows/conversation-reopen) | 43-4051.00 / 2578 | 4.A.3.b.6.j.3 | Theme |
| [Find questions missed in a long reply chain](https://yople.org/workflows/correspondence-reply-chain) | 43-4021.00 / 11276 | 4.A.3.b.6.h.5 | Theme |
| [Reconcile promised enclosure quantities before dispatch](https://yople.org/workflows/enclosure-omission) | 43-4021.00 / 11277 | 4.A.2.a.2.a.8, 4.A.2.a.2.c.3 | Activity |
| [Preview filename collisions before flattening folders](https://yople.org/workflows/nested-folder-alias) | 43-4071.00 / 2603 | 4.A.3.b.2.f.10 | Theme |
| [Count independent reporting behind syndicated coverage](https://yople.org/workflows/syndicated-source-count) | 27-3023.00 / 22626 | 4.A.2.b.2.r.1 | Theme |
| [Pin a research citation to the release actually used](https://yople.org/workflows/version-citation-target) | 25-4031.00 / 1695 | 4.A.1.a.1.d.3 | Theme |
| [Find stranded anchors after a chapter move](https://yople.org/workflows/moved-section-links) | 43-9081.00 / 5158 | 4.A.2.a.3.a.8 | Theme |
| [Detect unapplied proof marks and leftover text](https://yople.org/workflows/proof-mark-closure) | 43-9081.00 / 5160 | 4.A.2.a.3.a.8 | Activity |
| [Check a translation against the intended word sense](https://yople.org/workflows/translation-context-split) | 27-3091.00 / 9330 | 4.A.2.a.2.a.7 | Activity |
| [Calculate blank pages for a folded booklet](https://yople.org/workflows/print-signature-padding) | 27-3041.00 / 1783 | 4.A.4.b.4.j.19 | Theme |
| [Check effective print resolution at the placed width](https://yople.org/workflows/effective-image-density) | 51-5111.00 / 20928 | 4.A.1.b.2.f.16 | Theme |
| [Find a contiguous column span for a late advertisement](https://yople.org/workflows/column-inch-budget) | 27-3041.00 / 1778 | 4.A.2.b.2.o.12 | Activity |
| [Catch a stale figure credit after an artwork swap](https://yople.org/workflows/figure-credit-match) | 43-9081.00 / 5161 | 4.A.2.a.2.a.9 | Theme |
| [Spot repeated subjects in an editorial calendar](https://yople.org/workflows/issue-content-rotation) | 27-3041.00 / 1779 | 4.A.2.b.2.o.12 | Theme |
| [Convert a unit request into complete supplier packs](https://yople.org/workflows/purchase-pack-rounding) | 43-5061.00 / 11369 | 4.A.2.b.1.a.7 | Theme |
| [Check whether any quote covers the planned order date](https://yople.org/workflows/quote-window-gap) | 43-3061.00 / 2537 | 4.A.2.a.2.a.8, 4.A.3.b.6.m.5 | Theme |
| [Find a stock promise hidden by pooled inventory totals](https://yople.org/workflows/stock-promise-curve) | 43-4151.00 / 2684 | 4.A.4.a.2.c.2 | Activity |
| [Rule out a carton using a volume lower bound](https://yople.org/workflows/carton-cube-limit) | 43-5071.00 / 4744 | 4.A.2.b.1.a.5 | Activity |
| [Reconstruct missing packaging counts from a weigh slip](https://yople.org/workflows/shipment-tare-check) | 43-5011.01 / 17686 | 4.A.2.b.1.a.5 | Activity |
| [Check split deliveries against allocated carton ranges](https://yople.org/workflows/parcel-number-coverage) | 43-5071.00 / 20276 | 4.A.1.b.2.j.3 | Activity |
| [Test two room reset assignments between sessions](https://yople.org/workflows/room-turnover-gap) | 13-1151.00 / 95 | 4.A.4.b.4.f.1 | Theme |
| [Measure peak projector demand across simultaneous sessions](https://yople.org/workflows/projector-overlap) | 13-1121.00 / 1215 | 4.A.4.b.1.e.5 | Activity |
| [Identify the first session that exceeds a running order](https://yople.org/workflows/agenda-timebox) | 13-1121.00 / 1213 | 4.A.2.b.2.h.2 | Activity |
| [Find channels that reverted to an obsolete document](https://yople.org/workflows/revision-distribution-recall) | 27-3042.00 / 3975 | 4.A.4.b.4.j.20 | Theme |
| [Find breaks in the library shelf order](https://yople.org/workflows/shelf-order-breaks) | 43-4121.00 / 2645 | 4.A.2.a.2.b.6 | Activity |
| [Check museum accession labels before printing](https://yople.org/workflows/accession-label-reuse) | 25-4012.00 / 1644 | 4.A.2.b.2.f.3 | Theme |
| [Trace inherited archive filing codes](https://yople.org/workflows/archive-folder-filing) | 25-4011.00 / 7631 | 4.A.3.b.2.f.5, 4.A.3.b.6.l.2 | Theme |

## Full workshop prompts

### Find circular Jira blockers before sprint planning

The board has no obvious next ticket. Read the mock issue roster and directed waits-for pairs. Draw an arrow from the dependent ticket to its prerequisite. Distinguish an item behind the loop from an item on it. Stop if an endpoint is absent from the roster.

Peel off ready tickets. If a cycle survives, isolate one closed path and list its members once in identifier order. A blocker sketch for the sprint lead with one witnessed loop or an acyclic result. The sprint lead decides whether a dependency is real. Never edit Jira.

After intake, tests prerequisite topology instead of routing incoming events.

### Narrow a reported regression to a release interval

A symptom comes back after an upgrade. Obtain the release order and the last passing and first failing observations under identical settings. Use the supplied sequence even if names look numeric. Mark the two observed boundaries. Stop if the test settings differ or either boundary is missing or reversed.

Exclude the passing build and include the failing one. If multiple builds remain, request the smallest additional reproduction comparison that splits the interval. A candidate build list and the next comparison for the support engineer. The engineer confirms reproducibility before assigning cause. No software is run.

Produces a bounded version interval before diagnosis, independent of the support reply.

### Identify which document sections need fresh sign-off

A document owner changes one section after circulation. Collect the current section tags and the signed baseline. Pair stable section IDs across the two lists. Use only the revision tag for the same section. Stop if revision tags are unreliable or part of the current list is missing.

Mark each new or changed section for another look. Leave unchanged tags off the request. Removed sections need separate editorial handling. A section-specific review request for the document owner. The document owner decides whether to reopen review. A matching tag grants no approval.

Tests whether existing sign-off still covers specific revisions instead of evaluating document quality.

### Work backward from a fixed milestone

A client asks whether a serial handoff can finish by a fixed hour. Use the clock, due hour and ordered stage durations. Confirm a common time origin and list only mandatory stages on this one sequential path. Stop if stages overlap, a duration is unknown or clock units differ.

Subtract total duration from the due hour. Compare that latest start with the current hour and retain negative slack. A latest-start note and signed margin for the delivery owner. The delivery owner decides which scope or date to renegotiate. Do not promise a delivery.

Checks an already specified chain against a deadline, without generating or executing the project plan.

### Detect double-booked backup owners during an absence

Several desks are away at the same time. Obtain a fictional task-to-desk eligibility list and the unavailable desks. Drop unavailable desks. Retain the alternatives for every simultaneous duty, even when two duties name the same backup. Stop if a duty has no recorded eligibility list or the one-duty-per-desk rule is disputed.

Test a one-to-one matching. Try reassigning a tentative match before counting a duty as uncovered. Report the shortfall only. An aggregate coverage exception for the duty coordinator. The coordinator checks the roster and assigns people separately. Never assign a real person.

Tests simultaneous eligibility matching. Aggregate capacity totals cannot detect a shared backup.

### Separate conflicting edits from independent draft changes

Two editors return revisions of the same paragraph set. Collect the common base and two keyed variants. Align all three texts by paragraph key without normalizing away punctuation. Flag missing keys as an unhandled structural edit. Stop if the editions have different paragraph keys or no common baseline.

When both variants differ from the base and from each other, put the paragraph on the conflict list. Exclude identical changes and single-sided edits. A conflict-only reading list for the managing editor. The editor chooses the final wording. Do not merge or overwrite a file.

Uses a three-way comparison to isolate concurrent edits. No assessment of prose or review status is inferred.

### Distinguish reopened customer threads from internal notes

An inbox shows a closed conversation with later activity. Use a strictly ordered log with incoming, note and closed events. Begin in the open state. Walk the log in timestamp order and keep internal notes separate from incoming messages. Stop if two events tie, order is unknown or an event type is unrecognized.

Record each closed-to-open transition on an incoming message. Retain the reopen history even when a later closure resolves the alert. A transition timeline and final state for a support lead. A support lead reads the conversation before reopening any real ticket.

Reconstructs a state transition rather than calculating elapsed support time.

### Find questions missed in a long reply chain

A thread has as many responses as questions. Obtain the list of open question IDs and explicit reply-to references. Link responses by their referenced question. Do not rely on reply count or position. Stop if a reply points outside the known question set or the original list is incomplete.

Collapse duplicate response references and subtract the covered questions from the original set. Isolate each unanswered ID. An unanswered-question list for the reply editor. The editor judges the substance of each answer before any further correspondence.

Tracks question-level coverage across messages instead of drafting a resolution.

### Reconcile promised enclosure quantities before dispatch

A draft letter promises several inserts. Use enclosure codes from the text and a manifest of staged copies. Count required and attached instances separately. Preserve duplicates, including two copies under the same code. Stop if the manifest or the promised quantities are not available.

Subtract attached quantities by code, flooring negative differences at zero. Keep repeated shortages on the pickup list. A missing-inserts slip for the correspondence desk. The desk checks the physical or digital packet. No file is opened and no message is sent.

Checks multiplicity against a specific letter instead of assembling an exit transfer.

### Preview filename collisions before flattening folders

An archive is about to lose its folder hierarchy. Obtain relative path labels and the proposed destination naming rules. Extract the final component from each distinct path. Normalize to Unicode NFC and apply case folding for this exercise. Stop if a path is ambiguous, contains traversal segments or the naming policy differs.

Group by destination name. List only names with multiple source paths. Preserve the original paths for a renaming decision. A collision register for the archive editor. The archive editor selects replacement names. No filesystem action is permitted.

Simulates a many-to-one namespace change before export instead of reading changed spreadsheet values.

### Count independent reporting behind syndicated coverage

A draft cites a chain of reprints. Obtain report-to-parent pairs, verified root IDs and the minimum count. Follow every parent link until a verified reporting root is reached. Keep intermediate reprints in the same family. Stop if a trace loops, ends at an unknown root or has ambiguous parentage.

Group all report IDs by terminal root and compare the family count with the minimum. List each family separately. A reprint family map and independent root count for the assigning editor. The editor verifies independence and the underlying claims before publication. Hostnames alone are insufficient.

Reconstructs multi-hop provenance before any claim comparison. There is no disagreement to arbitrate.

### Pin a research citation to the release actually used

A replication note points to a changing collection. Obtain the release tag used in the analysis, the cited record token and a release-to-record lookup. Read the tag from the analysis log, not from the latest release. Require a single listed record for that tag. Stop if the release tag is absent or the mapping is ambiguous.

Compare the cited token with the release-specific token. Return the record to inspect even if the citation already matches. A release locator for the reproducibility editor. The editor verifies the actual DOI and archived contents. Tokens here are fictional and no resolver is contacted.

Resolves a version identity problem from a run log without checking retractions or assessing the claims.

### Find stranded anchors after a chapter move

A chapter has a new page name. Collect original local fragment links, a one-step page map and the destination anchor list. Split each old reference at its fragment separator. Apply the page move and retain the old fragment exactly. Stop if a move is unmapped or the original fragment is missing.

Test the resulting page and fragment together. List unresolved destinations even when the replacement page exists. A broken-fragment list for the documentation maintainer. The maintainer verifies the destination content before changing links. Use local identifiers only.

Replays page moves against individual fragments, independent of a reading order or navigation tree.

### Detect unapplied proof marks and leftover text

A typesetter returns a second proof. Use the editing desk's mark IDs, old and replacement tokens, and the observed text at each marked location. Locate each mark once and confirm its original token. A missing marked location makes the comparison incomplete. Stop if positions differ between the mark sheet and proof or the old and new tokens are identical.

Require the approved replacement at the marked position and zero remnants of the old token there. Report the IDs of all failed marks. A residual correction slip for the proofreader. The proofreader inspects adjacent text and layout before clearing a proof. Do not alter the source.

Checks the fate of requested word replacements within a proof, independent of document approval tags.

### Check a translation against the intended word sense

One source word appears in two contexts. Obtain occurrence IDs, already reviewed sense tags and approved renderings by sense. Bind each occurrence to its assigned meaning. Never choose a meaning from the candidate translation itself. Stop if a sense has no approved rendering or a context is contested.

Compare the actual rendering to the entry for that sense. Preserve each occurrence ID where the translation fits another sense. A context exception list for the language editor. A fluent reviewer confirms each meaning and idiomatic choice. Do not substitute words automatically.

Applies an existing sense map to individual occurrences without proposing changes to the term bank.

### Calculate blank pages for a folded booklet

A print shop requests complete signatures. Obtain the final interior page count and the agreed number of pages per group. Separate covers and inserts from the stated interior total. Count intentionally blank pages already present. Stop if the group size is missing or multiple binding schemes are mixed.

Find the smallest nonnegative addition that makes the total divisible by the signature size. Report both the addition and bound count. A pagination slip for the production editor. The printer confirms the imposition and the editor chooses blank positions. No print job is placed.

Tests fold-group divisibility before imposition instead of clipping after reflow.

### Check effective print resolution at the placed width

A designer enlarges an illustration. Obtain usable horizontal pixels after cropping, the final width in whole inches and the job's minimum pixels per inch. Use the placed size rather than embedded resolution metadata. Exclude any pixels cropped away. Stop if the units, post-crop dimensions or agreed threshold are missing.

Divide available pixels by width and round down. Compare the integer density with the specified floor and report the limiting value. A placement-resolution note for the image editor. The designer inspects actual detail and print quality separately. Do not resample the artwork.

Evaluates reproduction density at final physical size rather than whether a crop preserves a designated region.

### Find a contiguous column span for a late advertisement

A page editor receives a last-minute rectangle. Collect contiguous free depth from the same baseline for each column, the requested span and height. List columns in page order. Free space on opposite sides of an occupied column cannot be combined. Stop if columns have different widths, unknown baselines or nonpositive ad dimensions.

Slide a window of the requested width. Keep every one-based start where the shallowest column reaches the required height. Record the total free area separately. A list of viable starting columns for the layout editor. The layout editor checks visual balance, legibility and actual placement. No advertisement is accepted.

Checks for adjacent free columns at a fixed height before placing an ad. The reflow check covers access to actions across viewport sizes.

### Catch a stale figure credit after an artwork swap

A layout changes after captions are locked. Obtain the approved figure-to-credit register and the slots in the exported layout. Join each slot to the approved credit by the figure currently in that slot. Preserve repeated uses of the same figure. Stop if a displayed asset is missing from the approved register.

Compare each displayed credit token with the register. List the affected slots individually even if another slot is correct. A placement-level correction list for the picture desk. The picture editor must check wording and permissions. Matching tokens do not establish publication rights.

Compares final placements against an established register after an asset swap. It does not infer authorship.

### Spot repeated subjects in an editorial calendar

A new issue is slotted into a short series. Use the ordered topic codes and the team's minimum issue distance. Number slots from one. For each topic remember the most recent prior appearance and include planned issues. Stop if topic codes are disputed or issue order is incomplete.

Subtract the last position from the current one. Flag the later position only when the distance is strictly below the chosen threshold. A list of calendar positions for the commissioning editor to reconsider. The editor decides whether a deliberate sequel warrants a repeat. Do not reschedule an issue.

Examines the spacing of a sequence of topics rather than drafting an individual story.

### Convert a unit request into complete supplier packs

A requisition names individual pieces but the offer uses whole boxes. Obtain demand, confirmed pieces per box and proposed box count. Keep the requested unit and order unit separate. Check that a single fixed pack size applies and loose units are unavailable. Stop if the unit conversion is disputed or partial packs are allowed.

Round required boxes upward, multiply back to pieces and report the excess. Compare the proposed count with the smallest sufficient whole-pack quantity. A pack conversion worksheet for the buyer. The buyer checks whether any excess is acceptable. Do not create a purchase order.

Converts one request into indivisible purchase units. No competing kits draw on shared stock.

### Check whether any quote covers the planned order date

An order date changes after proposals arrive. Obtain the common day scale, planned order day and each inclusive validity window. Confirm that all windows refer to the same order event. Do not substitute a delivery or approval date. Stop if a start exceeds an end, an endpoint is missing or the terms are ambiguous.

Count intervals containing the proposed day, including both endpoints. Flag zero coverage without ranking vendors or prices. A dated coverage note for the purchasing coordinator. The coordinator seeks updated evidence and the buyer decides how to proceed. No order or commitment is made.

Measures time coverage of a proposed action instead of comparing the scope or terms of quotations.

### Find a stock promise hidden by pooled inventory totals

A closing report looks healthy while a reserved bin is off limits. Collect independent opening balances and ordered receipt and promise events. Keep pools separate. Each event names one pool and an observation number. Apply its receipts before its commitments. Stop if pool assignments are unclear, events share an order number or transfers are allowed.

Record the first negative pool balance even if later receipts repair it. Show the combined close separately. Never borrow from reserved inventory. A first-breach note with a closing cross-check for the stock coordinator. The stock coordinator verifies allocation rules. Do not reserve goods or confirm a delivery.

Tests pool isolation and ordering while holding aggregate stock fixed. It does not estimate transport delay bounds.

### Rule out a carton using a volume lower bound

A packing proposal names one carton. Obtain usable volume in cubic centimetres and item counts with three external dimensions in centimetres. Use rectangular bounding boxes for this fictional rigid stock. Confirm consistent dimensions and exclude nesting. Stop if units are mixed, contents can nest or any dimension is unknown.

Multiply each line's dimensions by quantity, sum the line volumes and subtract from usable capacity. A negative balance rules out the proposal. A nonnegative balance leaves fit unresolved. A volume exclusion note for the packing desk. A packing specialist checks orientation, clearance and packaging separately. A volume match is never permission to ship.

Computes a necessary packing bound without comparing document fields or claiming geometric fit.

### Reconstruct missing packaging counts from a weigh slip

A packaging log is lost. Collect gross and net grams, tolerance and the weights and stock limits for two distinct tare sizes. Subtract net from gross. Enumerate nonempty mixtures within both stock limits, in the supplied size order. Stop if net exceeds gross, weights coincide or either stock limit exceeds 50.

Keep count pairs within inclusive tolerance. Flag no solution or several possibilities for recount. All feasible packaging counts for the receiving supervisor. The supervisor verifies the packaging and decides whether to reweigh. Never accept a consignment.

Infers bounded container counts from missing tare records. The shipping document comparison requires known quantities.

### Check split deliveries against allocated carton ranges

Two deliveries share a numbering series. Collect the inclusive ranges assigned to each delivery and the scans grouped by delivery. Expand disjoint ranges. Keep each scan with its arrival group even when the same label is due elsewhere. Stop if ranges overlap, any label is outside 1 to 1000 or a scan has no allocation.

Report missing and repeated labels per group plus misrouted labels. Keep an expected label missing until scanned in its assigned group. A split-delivery exception list for the receiving clerk. The clerk checks the actual labels before altering any receipt.

Preserves arrival groups to catch misplaced labels even when the full shipment has every number.

### Test two room reset assignments between sessions

Two rooms must each host a different layout in the next session. Obtain finish and restart minutes and a two-column reset time matrix. Verify that columns follow the given layout order and each room has its own reset crew. Calculate the shared gap. Stop if a room is missing, crews are shared or any transition time is unknown.

Test both one-to-one assignments. In each assignment compare the slower room with the gap. Keep every arrangement that fits, including exact ties. A feasible room assignment table for the event organizer. The organizer checks suitability and chooses an arrangement. No room booking is changed.

Finds a feasible one-to-one assignment under different setup costs, beyond a single transfer-time calculation.

### Measure peak projector demand across simultaneous sessions

Two programs request the same equipment pool. Collect start and end minutes, quantities and available units. Treat reservations as half-open intervals. Use one clock and record releases and requests at each boundary. Stop if an interval has no positive length, quantities are uncertain or turnaround time has not been included.

Net releases against starts at the same instant, accumulate quantities and retain the maximum. Compare it with available equipment. A peak-unit requirement for the event technician. The technician verifies compatibility and turnaround. Do not place an order or alter reservations.

Derives peak concurrent units from interval boundaries rather than allocating named volunteers or counting staffed minutes.

### Identify the first session that exceeds a running order

A program acquires a longer demonstration. Obtain one fixed block and the sequence of named slots with agreed durations. Retain agenda order and include transition time in each duration. Start an elapsed-time total at zero. Stop if the order is unresolved, durations overlap or breaks have no allotted time.

Record the first slot that takes elapsed time over the limit, then continue to compute total spare or excess minutes. A running-order exception with the first affected session for the program chair. The chair chooses any cuts. No agenda or calendar is changed.

Locates the first displaced session in a fixed running order without constructing or executing a new plan.

### Find channels that reverted to an obsolete document

A corrected internal guide has circulated through several channels. Obtain the target tag, the required destinations and the chronological send log. Use the most recent delivery per destination, including later deliveries of an older revision. Keep never-contacted destinations separate. Stop if the log is empty, ordering is tied or the destination roster is uncertain.

Compare each final tag with the target tag. Produce distinct lists for stale destinations and channels with no observed send. A channel reconciliation for the document controller. The controller checks acknowledgments and decides whether to contact anyone. No recall or message is sent.

Reconstructs the final state of repeated deliveries and missing channels rather than determining which derivative documents a revision affects.

### Find breaks in the library shelf order

A volunteer reads a short run of book IDs from left to right. The local shelf guide gives the full order. Keep that order even when the labels look numeric. Stop if an ID repeats in either list, a sampled ID is absent from the guide or the reading covers fewer than two books.

Write the guide position under each book in the sample. For each pair of neighbors where the right position is lower, record the left book's position in the sample, starting at one. A gap in the ranks is allowed. Give the library lead a list of positions to read again. Leave the shelf untouched.

### Check museum accession labels before printing

The registrar has supplied a complete list of issued pairs for each participating register. Read each draft as an object ID, register and proposed label. Treat every label as an exact string and preserve leading zeros. Stop if a register has no issued rows in the exercise, an issued pair repeats or one object has multiple drafts.

List the objects whose proposed pair is already issued. Separately list all objects sharing a draft pair, including the first claimant. Sort each list by object ID. The lists may overlap. The registrar decides whether to request replacement labels. Do not print, reserve or issue anything.

### Trace inherited archive filing codes

An archivist checks draft labels for uncoded folders. Each row gives a folder ID, its parent and an optional filing code. A null parent marks the single root. A null code means the folder inherits a code. The root must have a code. Stop on a repeated folder, missing parent or cycle anywhere in the tree. Also stop if a proposal repeats a target or names an unknown or already coded folder.

For each proposal, walk toward the root until the first assigned filing code. If it differs from the proposed text, record the target folder, the ancestor supplying the code and that code. Sort discrepancies by target ID. The archivist confirms the classification convention before changing anything. This exercise covers retrieval labels only.

## Two synthetic checks for agent teams

The following exercises use original Yople scenarios. Their citations point to related catalog decisions for comparison. They do not establish occupational demand. Neither exercise needs access to an account, a real export or a filesystem.

### Check a JSON review export for undeclared fields

[Review the export](https://yople.org/workflows/review-export-field-boundary) by projecting only three values from a fictional draft. The fixed schema `review-v1` admits `item` (S followed by one to eight ASCII digits), `summary.result` (ready or hold) and `summary.count` (an integer from 0 through 100). The staged string represents at most 16,384 characters of JSON. Hash its exact UTF-8 bytes before comparing values. Key order and whitespace can change the digest without changing the comparison.

The checker counts unexpected fields at each declared object boundary. An extra subtree counts once. A changed value or extra field calls for review and keeps the file on hold. A missing field, bad type, duplicate key or parse failure stops the comparison. Never include rejected names or values in the report. Even an exact match only admits a proposal for human review. There is no upload or approval step.

### Count distinct files in overlapping parent and child folders

[Reconcile the roots](https://yople.org/workflows/inventory-root-overlap) using a table of folder ID, parent ID (null at a root) and link flag. Each report supplies a selected root, snapshot, filter and rows of object ID, display name and link flag. Use only regular file identities. Count skipped link rows across all supplied reports without following any links. Repeated regular IDs count once, even across unrelated roots.

Validate every folder relationship. Every selected ancestor must cover every regular ID reported by its selected descendants. Attribute each redundant root to its highest selected ancestor. Sort retained IDs. Flag redundant roots for the inventory owner. Hold on a linked folder, inconsistent coverage, incomplete graph, cycle, repeated report or mixed scope. The exercise never reads a real directory.

## Publishing checks

- [Review tentative translations](https://yople.org/workflows/fuzzy-translation-review). Supply active singular messages for one locale as triples of context-aware ID, `filled` or `empty`, and `fuzzy` or `clear`. Empty takes precedence over fuzzy. The editor retains approval.
- [Compare EPUB reading order](https://yople.org/workflows/epub-spine-resolution). Use unique ID and resource token pairs, ordered references with explicit `yes` or `no` flags, and the approved primary tokens. Hold on repeated references across either list or duplicate approved tokens. Differences use one-based positions. The exercise checks normalized metadata only.

These are original examples. The references document terminology and diagnostics. They do not measure demand.
