"""Replay bounded fictional comparisons. No service calls, writes or approvals."""
from collections import Counter, defaultdict
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
import re
from pathlib import Path
import unicodedata


def require(ok):
    if not ok:
        raise ValueError("Missing or inconsistent evidence")


def label(s):
    require(isinstance(s, str) and s.strip() == s and 0 < len(s) <= 200)
    return s


def count(n):
    require(type(n) is int and 0 <= n <= 10**7)
    return n


def positive(n):
    require(count(n) > 0)
    return n


def sequence(a):
    require(type(a) is list and 1 <= len(a) <= 200)
    return a


def labels(a):
    return [label(s) for s in sequence(a)]


def unique(a):
    items = labels(a)
    require(len(set(items)) == len(items))
    return set(items)


def table(a, *types):
    for row in sequence(a):
        require(type(row) is list and len(row) == len(types))
        yield tuple(check(x) for check, x in zip(types, row))


def mapping(d):
    require(type(d) is dict and 0 < len(d) <= 200)
    return {label(k): label(v) for k, v in d.items()}


def pairs(a):
    rows = list(table(a, label, label))
    require(len(dict(rows)) == len(rows))
    return dict(rows)


def result(issue, **facts):
    return dict(status="review" if issue else "match", **facts)


def missing(items, field):
    return result(bool(items), **{field: sorted(items)})


def blockers(tickets, waits_for):
    ids = unique(tickets)
    graph = TopologicalSorter()
    for ticket, blocker in table(waits_for, label, label):
        require({ticket, blocker} <= ids)
        graph.add(ticket, blocker)
    try:
        graph.prepare()
    except CycleError as cycle:
        return result(True, loop_members=sorted(set(cycle.args[1])))
    return result(False, loop_members=[])


def versions(builds, last_good, first_bad):
    unique(builds)
    start, end = builds.index(label(last_good)), builds.index(label(first_bad))
    require(start < end)
    return result(end - start > 1, candidates=builds[start + 1:end + 1])


def sections(current, signed):
    a, b = mapping(current), mapping(signed)
    return missing([k for k in a if b.get(k) != a[k]], "recheck_sections")


def slack(due, now, durations):
    start = count(due) - sum(positive(n) for n in sequence(durations))
    margin = start - count(now)
    return result(margin < 0, latest_start=start, slack=margin)


def coverage(roster, unavailable):
    away = unique(unavailable)
    tasks = list(table(roster, label, unique))
    require(len(dict(tasks)) == len(tasks))
    options = {job: sorted(owners - away) for job, owners in tasks}
    # Maximum simultaneous coverage, with one assignment per available desk.
    taken = {}

    def augment(job, seen):
        for desk in options[job]:
            if desk in seen:
                continue
            seen.add(desk)
            if desk not in taken or augment(taken[desk], seen):
                taken[desk] = job
                return True
        return False

    for job in sorted(options):
        augment(job, set())
    gap = len(options) - len(taken)
    return result(gap > 0, uncovered_count=gap)


def merge(base, left, right):
    a, b, c = mapping(base), mapping(left), mapping(right)
    require(a.keys() == b.keys() == c.keys())
    return missing([k for k in a if len({a[k], b[k], c[k]}) == 3], "conflicts")


def reopen(events):
    state, reopened, last = "open", [], -1
    for t, event in table(events, count, label):
        require(t > last and event in {"closed", "incoming", "note"})
        last = t
        if event == "closed":
            state = "closed"
        elif event == "incoming" and state == "closed":
            reopened.append(t)
            state = "open"
    return result(bool(reopened) and state == "open", reopen_times=reopened, final_state=state)


def replies(questions, replies_to):
    required, observed = unique(questions), set(labels(replies_to))
    require(observed <= required)
    return missing(required - observed, "unanswered")


def enclosure(promised, attached):
    a, b = Counter(labels(promised)), Counter(labels(attached))
    return missing(list((a - b).elements()), "missing_files")


def flatten(paths):
    unique(paths)
    by_name = defaultdict(list)
    for path in paths:
        require("\\" not in path)
        parts = path.split("/")
        require(all(p not in {"", ".", ".."} for p in parts))
        by_name[unicodedata.normalize("NFC", parts[-1]).casefold()].append(path)
    return missing([k for k, v in by_name.items() if len(v) > 1], "collisions")


def origins(reports, roots, minimum):
    parents, verified = pairs(reports), unique(roots)
    require(verified.isdisjoint(parents))
    families = defaultdict(list)
    for report in sorted(parents):
        node, visited = report, set()
        while node not in verified:
            require(node in parents and node not in visited)
            visited.add(node)
            node = parents[node]
        families[node].append(report)
    return result(len(families) < positive(minimum),
                  distinct_roots=len(families), families=dict(families))


def citation(used, cited, releases):
    ids = pairs(releases)
    require(label(used) in ids)
    return result(ids[used] != label(cited), expected_record=ids[used])


def links(links, moves, anchors):
    targets = mapping(moves)
    live = unique(anchors)
    broken = []
    for old in unique(links):
        page, sep, frag = old.partition("#")
        require(page in targets and sep and frag and "#" not in frag)
        new = targets[page] + "#" + frag
        if new not in live:
            broken.append(new)
    return missing(broken, "unresolved_destinations")


def proofs(requests, observed):
    changes = list(table(requests, label, label, label))
    text = {k: labels(v) for k, v in table(observed, label, labels)}
    require(len(text) == len(observed) == len(changes))
    require({k for k, _, _ in changes} == text.keys())
    open_marks = []
    for k, old, new in changes:
        require(old != new)
        if old in text[k] or new not in text[k]:
            open_marks.append(k)
    return missing(open_marks, "open_marks")


def terminology(glossary, uses):
    terms = mapping(glossary)
    issues = []
    seen = set()
    for position, sense, rendering in table(uses, label, label, label):
        require(position not in seen)
        seen.add(position)
        require(sense in terms)
        if rendering != terms[sense]:
            issues.append(position)
    return missing(issues, "wrong_sense")


def signatures(pages, group):
    gap = (-positive(pages)) % positive(group)
    return result(gap > 0, blank_pages=gap, bound_total=pages + gap)


def density(pixels, width_inches, floor_ppi):
    ratio = positive(pixels) // positive(width_inches)
    return result(ratio < positive(floor_ppi), effective_ppi_floor=ratio)


def layout(free_depths, span, height):
    free = [count(n) for n in sequence(free_depths)]
    positive(span)
    positive(height)
    slots = [i + 1 for i in range(len(free) - span + 1)
             if min(free[i:i + span]) >= height]
    return result(not slots, total_free=sum(free), starts=slots)


def credit(credits, placements):
    source = mapping(credits)
    mismatch = []
    seen = set()
    for slot, figure, tag in table(placements, label, label, label):
        require(slot not in seen)
        seen.add(slot)
        require(figure in source)
        if source[figure] != tag:
            mismatch.append(slot)
    return missing(mismatch, "miscredited_slots")


def rotation(topics, min_distance):
    previous, hits = {}, []
    for i, topic in enumerate(labels(topics), 1):
        if topic in previous and i - previous[topic] < positive(min_distance):
            hits.append(i)
        previous[topic] = i
    positive(min_distance)
    return missing(hits, "repeat_positions")


def packs(units, per_box, proposed_boxes):
    ideal = (positive(units) + positive(per_box) - 1) // per_box
    return result(count(proposed_boxes) != ideal, whole_boxes=ideal, surplus=ideal * per_box - units)


def validity(day, windows):
    spans = list(table(windows, count, count))
    require(all(a <= b for a, b in spans))
    active = sum(a <= count(day) <= b for a, b in spans)
    return result(active == 0, active_quotes=active)


def stock(opening, events):
    streams = list(table(opening, label, count))
    balances = dict(streams)
    require(len(balances) == len(streams))
    last, first = -1, None
    for date, pool, supply, promise in table(events, count, label, count, count):
        require(date > last and pool in balances)
        last = date
        balances[pool] += supply - promise
        if balances[pool] < 0 and first is None:
            first = [date, pool]
    return result(first is not None, first_breach=first, combined_close=sum(balances.values()))


def volume(capacity_cm3, lines):
    remaining = positive(capacity_cm3) - sum(q * x * y * z for q, x, y, z in
        table(lines, positive, positive, positive, positive))
    return result(remaining < 0, unused_cm3=remaining)


def tare(gross_g, net_g, stock, tolerance_g):
    delta = positive(gross_g) - count(net_g)
    require(delta >= 0)
    limit = count(tolerance_g)
    (x, nx), (y, ny) = table(stock, positive, count)
    require(x != y and max(nx, ny) <= 50)
    possible = [[i, j] for i in range(nx + 1) for j in range(ny + 1)
                if i + j > 0 and abs(delta - i*x - j*y) <= limit]
    return result(len(possible) != 1, count_pairs=possible)


def parcels(ranges, scans):
    owners = {}
    for group, start, end in table(ranges, label, positive, positive):
        require(start <= end <= 1000)
        for number in range(start, end + 1):
            require(number not in owners)
            owners[number] = group
    groups = set(owners.values())
    actual = Counter(table(scans, label, positive))
    require(all(g in groups and n in owners for g, n in actual))
    lost = sorted([[g, n] for n, g in owners.items() if (g, n) not in actual])
    twice = sorted([[g, n] for (g, n), freq in actual.items() if freq > 1])
    misplaced = sorted([[g, n] for g, n in actual if owners[n] != g])
    return result(bool(lost or twice or misplaced), missing=lost, repeated=twice, misrouted=misplaced)


def turnover(finish, restart, transitions, layouts):
    # The two rooms may exchange assignments. Display every feasible pairing.
    available = count(restart) - count(finish)
    require(available >= 0 and len(unique(layouts)) == 2)
    times = list(table(transitions, label, count, count))
    require(len(times) == 2 and times[0][0] != times[1][0])
    (a, ax, ay), (b, bx, by) = times
    x, y = layouts
    possible = []
    if max(ax, by) <= available:
        possible.append({a: x, b: y})
    if max(ay, bx) <= available:
        possible.append({a: y, b: x})
    return result(not possible, feasible_assignments=possible)


def equipment(bookings, available):
    pulses = Counter()
    for start, end, n in table(bookings, count, count, positive):
        require(start < end)
        pulses[start] += n
        pulses[end] -= n
    peak = allocated = 0
    for t in sorted(pulses):
        allocated += pulses[t]
        peak = max(peak, allocated)
    return result(peak > count(available), peak_units=peak)


def agenda(minutes, slots):
    elapsed, over = 0, None
    for name, duration in table(slots, label, positive):
        elapsed += duration
        if elapsed > positive(minutes) and over is None:
            over = name
    return result(over is not None, first_overrun=over, free_minutes=minutes - elapsed)


def circulation(current, sends, required):
    channels = unique(required)
    last, previous = {}, -1
    for stamp, channel, revision in table(sends, count, label, label):
        require(stamp > previous and channel in channels)
        last[channel], previous = revision, stamp
    label(current)
    late = sorted(k for k in last if last[k] != current)
    absent = sorted(channels - last.keys())
    return result(bool(late or absent), stale_channels=late, never_sent=absent)


def shelf_breaks(reference, observed):
    order = unique(reference)
    require(unique(observed) <= order and len(observed) >= 2)
    rank = {key: i for i, key in enumerate(reference)}
    breaks = [i for i, (a, b) in enumerate(zip(observed, observed[1:]), 1) if rank[a] > rank[b]]
    return result(bool(breaks), break_after=breaks)


def accession_reuse(issued, drafts):
    taken = set(table(issued, label, label))
    require(len(taken) == len(issued))
    registers = {book for book, _ in taken}
    proposed = {}
    for item, book, code in table(drafts, label, label, label):
        require(item not in proposed and book in registers)
        proposed[item] = (book, code)
    counts = Counter(proposed.values())
    used = sorted(item for item, pair in proposed.items() if pair in taken)
    shared = sorted(item for item, pair in proposed.items() if counts[pair] > 1)
    return result(bool(used or shared), already_issued=used, shared_drafts=shared)


def folder_filing(folders, proposals):
    def optional(value):
        return None if value is None else label(value)

    tree = {}
    for folder, parent, code in table(folders, label, optional, optional):
        require(folder not in tree)
        tree[folder] = (parent, code)
    roots = [k for k, (p, _) in tree.items() if p is None]
    require(len(roots) == 1 and tree[roots[0]][1] is not None)
    # Validate every branch, including branches outside the proposed labels.
    for node in tree:
        seen = set()
        while node is not None:
            require(node in tree and node not in seen)
            seen.add(node)
            node = tree[node][0]
    differences = []
    for folder, proposed in sorted(pairs(proposals).items()):
        require(folder in tree and tree[folder][1] is None)
        source = tree[folder][0]
        while tree[source][1] is None:
            source = tree[source][0]
        code = tree[source][1]
        if proposed != code:
            differences.append([folder, source, code])
    return result(bool(differences), differences=differences)


def export_boundary(schema, draft, staged):
    """Project only the fixed fields. Never echo staged keys, values or parse errors."""
    require(schema == "review-v1" and type(draft) is dict and type(staged) is str)
    require(0 < len(staged) <= 16384)
    raw = staged.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()

    def report(status, **issues):
        return dict(status=status, disposition="review-ready" if status == "match" else "hold",
                    sha256=digest, issues=issues)

    try:
        payload = json.loads(staged, object_pairs_hook=strict_object, parse_constant=reject_number)
    except (ValueError, RecursionError):
        return report("hold", ambiguous_json=1)

    def valid(field, value):
        if field == "item":
            return type(value) is str and re.fullmatch(r"S[0-9]{1,8}", value)
        if field == "result":
            return value in ("ready", "hold")
        return type(value) is int and 0 <= value <= 100

    summary = draft.get("summary")
    require(type(summary) is dict)
    expected = {"item": draft["item"], "summary": {"result": summary["result"], "count": summary["count"]}}
    require(valid("item", expected["item"]) and all(valid(k, v) for k, v in expected["summary"].items()))
    issues = Counter()

    def compare(actual, wanted):
        if type(actual) is not dict:
            issues["invalid_value"] += 1
            return
        for key in actual.keys() - wanted.keys():
            issues["unexpected_field"] += 1
        for key, reference in wanted.items():
            if key not in actual:
                issues["missing_field"] += 1
            elif isinstance(reference, dict):
                compare(actual[key], reference)
            elif not valid(key, actual[key]):
                issues["invalid_value"] += 1
            elif actual[key] != reference:
                issues["different_value"] += 1

    compare(payload, expected)
    if not issues:
        return report("match")
    return report("hold" if {"missing_field", "invalid_value"} & issues.keys() else "review", **issues)


def inventory_overlap(folders, reports):
    """Reconcile synthetic object identities. No paths are opened or followed."""
    parents = {}
    for row in sequence(folders):
        require(type(row) is list and len(row) == 3)
        root, parent, link = row
        require(label(root) not in parents and link is False)
        parents[root] = None if parent is None else label(parent)
    ancestors = {}
    for root in parents:
        chain = []
        current = parents[root]
        while current is not None:
            require(current in parents and current not in chain)
            chain.append(current)
            current = parents[current]
        ancestors[root] = chain

    files = {}
    scope = set()
    excluded = 0
    for data in sequence(reports):
        require(type(data) is dict and set(data) == {"root", "snapshot", "filter", "entries"})
        scope.add((label(data["snapshot"]), label(data["filter"])))
        root = label(data["root"])
        require(root in parents and root not in files)
        files[root] = set()
        entries = data["entries"]
        require(type(entries) is list and len(entries) <= 200)
        for row in entries:
            require(type(row) is list and len(row) == 3)
            identity, name, link = row
            label(identity)
            label(name)
            require(type(link) is bool)
            if link:
                excluded += 1
            else:
                files[root].add(identity)
    require(len(scope) == 1)
    redundant = {}
    for root in sorted(files):
        covering = [parent for parent in ancestors[root] if parent in files]
        if covering:
            require(all(files[root] <= files[parent] for parent in covering))
            redundant[root] = covering[-1]
    retained = sorted(files.keys() - redundant.keys())
    objects = set().union(*(files[root] for root in retained))
    return result(bool(redundant), retained=retained, redundant=redundant,
                  excluded_links=excluded, distinct_files=len(objects))


def translation_queue(entries):
    """A single locale, active singular messages with opaque context-aware IDs."""
    pending, missing, seen = [], [], set()
    for key, state, flag in table(entries, label, label, label):
        require(key not in seen and flag in ("fuzzy", "clear") and state in ("filled", "empty"))
        seen.add(key)
        if state == "empty":
            missing.append(key)
        elif flag == "fuzzy":
            pending.append(key)
    return result(bool(pending or missing), pending=sorted(pending), missing=sorted(missing))


def spine_check(manifest, spine, approved):
    """Compare resolved resource tokens, without opening book files."""
    resources = pairs(manifest)
    require(len(set(resources.values())) == len(resources))
    order, auxiliary, seen = [], [], set()
    for ref, linear in table(spine, label, label):
        require(ref not in seen and linear in ("yes", "no"))
        seen.add(ref)
        (order if linear == "yes" else auxiliary).append(resources[ref])
    require(order)
    expected = labels(approved)
    require(len(set(expected)) == len(expected))
    differences = [i + 1 for i in range(max(len(order), len(expected)))
                   if order[i:i + 1] != expected[i:i + 1]]
    return result(bool(differences), order=order, auxiliary=auxiliary, differences=differences)


CHECKS = {
    "fuzzy-translation-review": translation_queue,
    "epub-spine-resolution": spine_check,
    "review-export-field-boundary": export_boundary,
    "inventory-root-overlap": inventory_overlap,
    "shelf-order-breaks": shelf_breaks,
    "accession-label-reuse": accession_reuse,
    "archive-folder-filing": folder_filing,
    "jira-ticket-blocker-cycle": blockers,
    "ticket-reproduction-window": versions,
    "section-review-expiry": sections,
    "milestone-slack": slack,
    "backup-owner-coverage": coverage,
    "document-branch-conflict": merge,
    "conversation-reopen": reopen,
    "correspondence-reply-chain": replies,
    "enclosure-omission": enclosure,
    "nested-folder-alias": flatten,
    "syndicated-source-count": origins,
    "version-citation-target": citation,
    "moved-section-links": links,
    "proof-mark-closure": proofs,
    "translation-context-split": terminology,
    "print-signature-padding": signatures,
    "effective-image-density": density,
    "column-inch-budget": layout,
    "figure-credit-match": credit,
    "issue-content-rotation": rotation,
    "purchase-pack-rounding": packs,
    "quote-window-gap": validity,
    "stock-promise-curve": stock,
    "carton-cube-limit": volume,
    "shipment-tare-check": tare,
    "parcel-number-coverage": parcels,
    "room-turnover-gap": turnover,
    "projector-overlap": equipment,
    "agenda-timebox": agenda,
    "revision-distribution-recall": circulation,
}


def evaluate(slug, data):
    """Hold on missing, extra or inconsistent inputs. Match never grants permission."""
    try:
        require(type(data) is dict and data.get("fictional") is True)
        return CHECKS[slug](**{k: v for k, v in data.items() if k != "fictional"})
    except (KeyError, ValueError, TypeError):
        return {"status": "hold"}


def strict_object(fields):
    obj = dict(fields)
    require(len(obj) == len(fields))
    return obj


def reject_number(_):
    raise ValueError("Exercise values require integers")


def load_cases(path):
    return json.loads(path.read_bytes(), object_pairs_hook=strict_object,
                      parse_constant=reject_number, parse_float=reject_number)


def main():
    root = Path(__file__).resolve().parent
    try:
        data = load_cases(root / "teamwork/inputs.json")
        keys = load_cases(root / "answers/teamwork.json")
    except (OSError, ValueError, RecursionError) as error:
        raise SystemExit("Unreadable or ambiguous exercise file") from error
    for roster in (data, keys):
        if not isinstance(roster, dict) or roster.keys() != CHECKS.keys():
            raise SystemExit("Unexpected exercise roster")
    statuses = {"case": "review", "control": "match", "hold": "hold"}
    for slug, cases in data.items():
        for group in (cases, keys[slug]):
            if not isinstance(group, dict) or group.keys() != statuses.keys():
                raise SystemExit(f"Unexpected variants for {slug}")
        for name in statuses:
            payload = cases[name]
            if not isinstance(payload, dict) or payload.get("fictional") is not True:
                raise SystemExit(f"Expected a fictional example for {slug}/{name}")
            actual = evaluate(slug, payload)
            if (actual["status"] != statuses[name] or payload.keys() != cases["case"].keys()
                    or json.dumps(actual, sort_keys=True) != json.dumps(keys[slug][name], sort_keys=True)):
                raise SystemExit(f"Mismatch for {slug}/{name}")
    print(f"Verified {len(data)} teamwork exercises and {3 * len(data)} fictional outcomes.")


if __name__ == "__main__":
    main()
