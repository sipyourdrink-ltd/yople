"""Rebuild the three newsroom kits from their procedure metadata and local adapters.

Run python3 -B scripts/newsroom_kits.py from the checkout. No hosted workspace,
credentials, network connection or external package is needed.
"""
import hashlib
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "public/automations"

# A single pure calculation per task is embedded in all three adapters.
COMMON = r"""
function requireField(condition) {
  if (!condition) throw new Error("Invalid field");
}
function fields(value, names) {
  requireField(value && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === names.length && names.every(name => Object.hasOwn(value, name)));
}
function identifier(value) {
  return typeof value === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(value);
}
"""

CHECKS = {
    "bilingual-review": r"""
fields(x, ["expected", "en", "ru"]);
function claimSet(values) {
  requireField(Array.isArray(values) && values.every(identifier));
  const ids = new Set(values);
  requireField(ids.size === values.length);
  return ids;
}
const reference = claimSet(x.expected);
requireField(reference.size > 0);
function compare(draft) {
  fields(draft, ["revision", "checkedRevision", "claims"]);
  requireField(identifier(draft.revision) && identifier(draft.checkedRevision));
  const ids = claimSet(draft.claims);
  return {
    missing: [...reference].filter(id => !ids.has(id)),
    unexpected: [...ids].filter(id => !reference.has(id)),
    stale: draft.revision !== draft.checkedRevision
  };
}
const en = compare(x.en), ru = compare(x.ru);
requireField(x.en.revision !== x.ru.revision);
const issue = [en, ru].some(d => d.stale || d.missing.length || d.unexpected.length);
return {route: issue ? "hold" : "review", details: {en, ru}};
""",
    "spend-reserve": r"""
fields(x, ["currency", "limitMicro", "nextMaxMicro", "ledger"]);
function amount(value) {
  requireField(Number.isSafeInteger(value) && value >= 0);
  return value;
}
requireField(x.currency === "USD" && Array.isArray(x.ledger));
requireField(amount(x.limitMicro) > 0 && amount(x.nextMaxMicro) > 0);
let settledMicro = 0, reservedMicro = 0, pendingCount = 0;
const seen = new Set();
for (const entry of x.ledger) {
  fields(entry, ["id", "status", "amountMicro"]);
  requireField(identifier(entry.id) && !seen.has(entry.id));
  seen.add(entry.id);
  const cost = amount(entry.amountMicro);
  if (entry.status === "settled") {
    settledMicro = amount(settledMicro + cost);
  } else {
    requireField(entry.status === "pending" && cost > 0);
    reservedMicro = amount(reservedMicro + cost);
    pendingCount += 1;
  }
}
const committed = amount(settledMicro + reservedMicro);
const freeMicro = x.limitMicro - committed;
const marginMicro = x.limitMicro - amount(committed + x.nextMaxMicro);
const route = marginMicro < 0 || pendingCount > 0 ? "hold" : "review";
return {route, details: {currency: x.currency, settledMicro, reservedMicro, pendingCount, freeMicro, marginMicro}};
""",
    "slot-recovery": r"""
fields(x, ["asOf", "dueSlots", "deliveries"]);
function timestamp(value) {
  requireField(typeof value === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$/.test(value));
  const iso = value.slice(0, -1) + ":00.000Z";
  requireField(new Date(iso).toISOString() === iso);
}
timestamp(x.asOf);
requireField(Array.isArray(x.dueSlots) && x.dueSlots.length > 0 && Array.isArray(x.deliveries));
const due = new Set();
for (const slot of x.dueSlots) {
  timestamp(slot);
  requireField(slot <= x.asOf && !due.has(slot));
  due.add(slot);
}
const events = new Set(), attempted = new Set(), unresolved = [];
for (const row of x.deliveries) {
  fields(row, ["slot", "event", "en", "ru"]);
  requireField(due.has(row.slot) && !attempted.has(row.slot));
  requireField(identifier(row.event) && !events.has(row.event));
  requireField(typeof row.en === "boolean" && typeof row.ru === "boolean");
  events.add(row.event);
  attempted.add(row.slot);
  if (!row.en || !row.ru) unresolved.push(row.slot);
}
const gaps = [...due].filter(slot => !attempted.has(slot)).sort();
const verifiedPairs = attempted.size - unresolved.length;
return {route: unresolved.length ? "hold" : "review",
        details: {verifiedPairs, gaps, unresolved: unresolved.sort()}};
"""
}


def examples():
    en = dict(revision="en-3", checkedRevision="en-3", claims=["C1", "C2"])
    ru = dict(revision="ru-4", checkedRevision="ru-4", claims=["C2", "C1"])
    pair = dict(expected=["C1", "C2"], en=en, ru=ru)
    paid = dict(id="copy-17", status="settled", amountMicro=425000)
    reserved = dict(id="check-18", status="pending", amountMicro=225000)
    budget = dict(currency="USD", limitMicro=1000000, nextMaxMicro=400000, ledger=[paid])
    early, late = "2026-03-12T08:15Z", "2026-03-12T08:45Z"
    delivered = dict(slot=early, event="river-01", en=True, ru=True)
    schedule = dict(asOf="2026-03-12T09:00Z", dueSlots=[early, late], deliveries=[delivered])
    return {
        "bilingual-review": dict(review=pair, hold=dict(pair, ru=dict(ru, claims=["C1", "C3"])),
                                 invalid=dict(pair, expected=["C1", "C1"])),
        "spend-reserve": dict(review=budget, hold=dict(budget, ledger=[paid, reserved]),
                              invalid=dict(budget, ledger=[paid, paid])),
        "slot-recovery": dict(review=schedule, hold=dict(schedule, deliveries=[delivered,
                              dict(slot=late, event="bridge-02", en=True, ru=False)]),
                              invalid=dict(schedule, dueSlots=[early, early]))
    }


def expected():
    # Hand-computed answers remain independent of the embedded JavaScript.
    clean = dict(missing=[], unexpected=[], stale=False)
    return {
        "bilingual-review": [dict(en=clean, ru=clean),
                             dict(en=clean, ru=dict(missing=["C2"], unexpected=["C3"], stale=False))],
        "spend-reserve": [dict(currency="USD", settledMicro=425000, reservedMicro=0,
                               pendingCount=0, freeMicro=575000, marginMicro=175000),
                          dict(currency="USD", settledMicro=425000, reservedMicro=225000,
                               pendingCount=1, freeMicro=350000, marginMicro=-50000)],
        "slot-recovery": [dict(verifiedPairs=1, gaps=["2026-03-12T08:45Z"], unresolved=[]),
                          dict(verifiedPairs=1, gaps=[], unresolved=["2026-03-12T08:45Z"])]
    }


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def adapters(key, task, kernel, cases):
    # Keep the same inactive entry points and review-only wrappers as the
    # existing returns kit. Only read templates from this checkout.
    template = ASSETS / "returns"
    flow = json.loads((template / "n8n.json").read_bytes())
    flow.update(id=hashlib.sha256(key.encode()).hexdigest()[:16], name="Yople | " + task["name"],
                versionId=str(uuid5(NAMESPACE_URL, key)))
    for node in flow["nodes"]:
        node["id"] = str(uuid5(NAMESPACE_URL, key + "/" + node["name"]))
        params = node["parameters"]
        if node["name"] == "Example cases only":
            params["jsCode"] = "return " + json.dumps([{"json": x} for x in cases.values()]) + ";"
        elif node["name"] == "Prepare decision":
            wrapper = params["jsCode"].index("return $input.all()")
            params["jsCode"] = kernel + "\n" + params["jsCode"][wrapper:].replace('"returns"', json.dumps(key))
        elif node["name"] == "Review guide":
            params.update(height=470, content="\n\n".join([
                "## " + task["name"], task["input"], task["output"], task["gate"],
                "Manual run uses synthetic review, hold and invalid inputs. Keep the workflow inactive."]))
    durable = json.loads((template / "zapier.json").read_bytes())["/workflow.ts"]
    durable = (durable[:durable.index("function screen(")] + kernel + "\n\n" +
               durable[durable.index("function hold("):].replace("yople-returns", "yople-" + key))
    recipe = json.loads((template / "yople-returns.recipe.json").read_text().replace('"returns"', json.dumps(key)))
    recipe.update(name="yople-" + key, description=f"{task['name']}. Step {task['step']}. Draft for human review.")
    review = recipe["code"]["block"][0]["block"][0]["input"]["result"]
    if review["task_id"] != key or review["route"] != "review":
        raise ValueError("Unexpected Workato review step")
    review["human_action"] = task["gate"]
    with ZipFile(ASSETS / "returns.zip") as base:
        classic = base.read("zapier.js").decode()
        helper = base.read("workato.js").decode()
        notice = base.read("NOTICE")
    classic = kernel + "\n\n" + classic[classic.index("function hold("):]
    helper = ("'use strict';\nconst kernels = Object.freeze({" + json.dumps(key) + ":\n" +
              kernel + "});\n" + helper[helper.index("const { createHash }"):])
    return {
        "n8n.json": encode(flow), "zapier.json": encode({"/workflow.ts": durable}),
        f"yople-{key}.recipe.json": encode(recipe), "zapier.js": classic.encode(),
        "workato.js": helper.encode(), "LICENSE": (ROOT / "LICENSE").read_bytes(), "NOTICE": notice
    }

def bundle(short, guide, task):
    kernel = "function screen(x) {\n" + COMMON.strip() + "\n" + CHECKS[short].strip() + "\n}"
    return bundle_with_inputs(guide, task, kernel, examples()[short], expected()[short])


def bundle_with_inputs(guide, task, kernel, cases, expected_details):
    key = guide["id"]
    files = adapters(key, task, kernel, cases)
    results = [dict(task=key, route=route, details=detail, approved=False)
               for route, detail in zip(("review", "hold"), expected_details, strict=True)]
    results.append(dict(task=key, route="hold", approved=False,
                        error="Input rejected. Check the field contract before retrying."))
    brief = [f"# {guide['title']}", guide["trigger"], guide["deliverable"],
             "## Procedure", "\n".join(f"{i}. {s}" for i, s in enumerate(guide["steps"], 1)),
             "## Acceptance", guide["acceptance"], guide["human_gate"],
             "## Challenge", guide["challenge"]]
    readme = [f"# {task['name']}", f"{task['job']} · Step {task['step']} of {len(task['steps'])}",
              task["instruction"], task["when"], "## Input", task["input"], "## Result", task["output"],
              task["gate"], f"[Complete procedure](job-briefs/{key}.md)",
              "## Check the examples",
              "Extract the kit locally. Compare the three invented records in examples.json with results.json "
              "in review, hold and invalid order. A review result requests a human decision. Never publish, "
              "spend or resend on the strength of this calculation.",
              "## n8n",
              "Inspect n8n.json in an isolated editor. Keep it inactive. The manual branch uses three sample "
              "records. The sub-workflow branch expects one object per item.",
              "## Zapier",
              "Read [the setup notes](zapier.md) before testing the source or Classic Code step.",
              "## Workato",
              "From the extracted directory run the helper with Node.js 22 or newer.",
              f"    node workato.js {key} < sample.json",
              f"The private template yople-{key}.recipe.json expects task_id, route, input_sha256 and "
              "details_json from the trusted local helper. Check its digest against the input file and "
              "compare the parsed details with the examples before considering an import.",
              "The arithmetic and routes have local tests. Platform imports, hosted environments and "
              "connections are unverified. Use only fictional inputs during testing."]
    zapier = [f"# {task['name']}", task["input"], task["output"], task["gate"],
              "For Next Gen, zapier.json contains the /workflow.ts source. Pass the record as an object.",
              "For Classic, map one JSON string to packet_json and inspect zapier.js as a Code step. "
              "An invalid record must return hold. Check the example details before adding any other steps.",
              "Keep both versions disconnected. No hosted import or SDK run is claimed."]
    files.update({"examples.json": encode(cases), "sample.json": encode(cases["review"]),
                  "results.json": encode(results), f"job-briefs/{key}.md": ("\n\n".join(brief) + "\n").encode(),
                  "README.md": ("\n\n".join(readme) + "\n").encode(),
                  "zapier.md": ("\n\n".join(zapier) + "\n").encode()})
    return files


def write_bundle(destination, key, files, date):
    folder = destination / key
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("n8n.json", "zapier.json", f"yople-{key}.recipe.json"):
        (folder / name).write_bytes(files[name])
    with ZipFile(destination / (key + ".zip"), "w") as archive:
        for name, body in sorted(files.items()):
            info = ZipInfo(name, (*date, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, body, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(destination):
    tasks = json.loads((ROOT / "src/lib/automations.json").read_bytes())["items"]
    guides = {row["id"]: row for row in json.loads((ROOT / "src/lib/procedures.json").read_bytes())}
    for short in CHECKS:
        key = "newsroom-" + short
        files = bundle(short, guides[key], tasks[key])
        write_bundle(destination, key, files, (2026, 12, 18))


if __name__ == "__main__":
    build(ASSETS)
