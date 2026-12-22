"""Layer original Yople records onto a copy of the pinned export at build time."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BASE = "https://yople.org/"
NOTES = "https://github.com/sipyourdrink-ltd/yople/blob/main/docs/"
PILOT = NOTES + "pilot.md"
PRACTICE = NOTES + "practice.md"


def encode(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def save(file, doc):
    file.write_bytes(encode(doc) + b"\n")
    return digest(file)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extend(root: Path, rows, *, collection="pilot"):
    """Add one checked batch. Its comparisons may point to earlier collections."""
    source = {"pilot": PILOT, "practice": PRACTICE, "fieldwork": NOTES + "fieldwork.md",
              "atlas": NOTES + "atlas.md", "teamwork": NOTES + "teamwork.md", "community": NOTES + "community.md",
              "governance": NOTES + "governance.md", "applied": NOTES + "applied.md",
              "fieldguide": NOTES + "fieldguide.md", "studio": NOTES + "studio.md", "workshop": NOTES + "workshop.md",
              "longform": NOTES + "longform.md", "newsroom": NOTES + "newsroom.md",
              "academic": NOTES + "academic.md", "verification": NOTES + "verification.md",
              "inspection": NOTES + "inspection.md", "methods": NOTES + "methods.md"}[collection]
    index = read(root / "index.json")
    ids = {k: {row["id"] for row in index[k]} for k in ("workflows", "departments", "sops", "roles")}
    require(len(rows) == {"pilot": 11, "teamwork": 37, "atlas": 150, "community": 15, "governance": 24, "applied": 400,
                          "fieldguide": 192, "studio": 192, "workshop": 144, "longform": 30,
                          "newsroom": 14, "academic": 15, "verification": 73, "inspection": 317, "methods": 721}.get(collection, 10), f"Incomplete {collection} collection")
    seen = set(ids["workflows"])
    for row in rows:
        wid = row["id"]
        require(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", wid) and wid not in seen, wid)
        # Within a collection, comparisons may only refer to a previously validated item.
        comparisons = seen if collection == "teamwork" else ids["workflows"]
        require(row["nearest_id"] in comparisons and row["delta"].strip(), wid)
        seen.add(wid)
        require(row["department"] in ids["departments"] and row["sop"] in ids["sops"], wid)
        require(row["references"] and all(url.startswith("https://") for url in row["references"]), wid)
        require(all(row["brief"][k].strip() for k in ("inputs", "deliverable", "blocked_if")), wid)
        stages = row["stages"]
        done, parents = set(), set()
        for s in stages:
            sid = s["id"]
            require(re.fullmatch("[a-z0-9-]+", sid) and sid not in done and set(s["depends_on"]) <= done, wid)
            require(s["role"] in ids["roles"] and s["instruction"].strip() and s["timeout_seconds"] > 0, wid)
            gates = read(root / "roles" / (s["role"] + ".json"))["approval_gates"]
            require(set(gates) <= set(s["approval_gates"]), f"{wid}/{sid} lost a role gate")
            done.add(sid)
            parents.update(s["depends_on"])
        require(done and set(row["completion_nodes"]) == done - parents, wid)
        require(row["case"] and all(row["answer"][k] for k in ("check", "gap")), wid)
        scenario = {k: row[k] for k in ("department", "title", "sop")}
        scenario.update(id=f"{collection}-{wid}", workflow=wid)
        plan = {k: row[k] for k in ("brief", "stages", "completion_nodes")}
        card = dict(plan, source=source, version=1, kind="brief", mode="reference-only",
                    id=wid, scenarios=[scenario], case=row["case"], references=row["references"],
                    nearest_id=row["nearest_id"], delta=row["delta"],
                    plan_hash=hashlib.sha256(encode(plan)).hexdigest())
        if "locale" in row:
            require(isinstance(row["locale"], str) and re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", row["locale"]), wid)
            card["locale"] = row["locale"]
        if "search_topics" in row:
            topics = row["search_topics"]
            require(isinstance(topics, list) and 0 < len(topics) <= 12
                    and all(isinstance(t, str) and 0 < len(t.strip()) <= 60 for t in topics)
                    and len(set(topics)) == len(topics), wid)
            card["search_topics"] = topics
        for group, payload in (("workflows", card), ("answers", dict(row["answer"], id=wid))):
            path = f"{group}/{wid}.json"
            entry = dict(id=wid, path=path, sha256=save(root / path, payload))
            if group == "workflows":
                entry.update(kind="brief", scenarios=[scenario])
            index[group].append(entry)
        dept = next(r for r in index["departments"] if r["id"] == row["department"])
        path = root / dept["path"]
        doc = read(path)
        workflow = index["workflows"][-1]
        doc["scenarios"].append(dict(workflow=wid, title=row["title"], kind="brief",
                                     path=workflow["path"], sha256=workflow["sha256"]))
        doc["scenarios"].sort(key=lambda r: r["workflow"])
        dept["sha256"] = save(path, doc)
    for k in ("workflows", "answers"):
        index[k].sort(key=lambda r: r["id"])
    directory = read(root / "departments.json")
    extensions = [*index.get("extensions", []), source]
    directory.update(departments=index["departments"], extensions=extensions)
    index.update(extensions=extensions, directory_sha256=save(root / "departments.json", directory))
    save(root / "index.json", index)


def schedule(nodes):
    """Partition a DAG into waves. Review and all its descendants stay blocked."""
    remaining = {n["id"]: n for n in nodes}
    done, waves, holds = set(), [], []
    while remaining:
        wave = sorted(k for k, n in remaining.items() if set(n["depends_on"]) <= done)
        require(wave, "Cycle or missing dependency")
        local = []
        for k in wave:
            node = remaining.pop(k)
            if node["mode"] == "human-review" or any(p in holds for p in node["depends_on"]):
                holds.append(k)
            else:
                require(node["mode"] == "local-draft", k)
                local.append(k)
        if local:
            waves.append(local)
        done.update(wave)
    return {"local_draft_waves": waves, "requires_review_or_waits": holds}


def markdown(entry, doc):
    pre = [f"# [{entry['title']}]({entry['url']})", "",
           "Reference only. Keep drafts local. Stop on missing evidence or any approval gate.",
           "", f"[JSON]({BASE}{entry['path']}) · SHA-256 `{entry['sha256']}`", ""]
    if "body" in doc:
        return "\n".join(pre + [doc["body"]])
    pre += [doc["mission"], "", "Deliverable — " + doc["deliverable"]]
    if doc.get("trigger"):
        pre += ["", "Trigger — " + doc["trigger"]]
    for edge in doc.get("handoffs", []):
        pre += ["", f"{edge['from']} → {edge['to']} · {edge['artifact']}", edge["acceptance"]]
    for n in doc["nodes"]:
        pre += ["", f"## {n['title']} · {n['id']}", "",
                f"{n['mode']} · After {', '.join(n['depends_on']) or 'intake'}",
                f"[Workflow]({BASE}workflows/{n['workflow']}.json) · "
                f"[{n['role']}]({BASE}roles/{n['role']}.json) · [{n['sop']}]({BASE}sops/{n['sop']}.json)",
                "", "Inputs — " + " / ".join(n["inputs"]), "Output — " + n["output"],
                "Accept when " + n["acceptance"], "Stop if " + n["stop_if"]]
    return "\n\n".join(x for x in pre if x)


def publish_library(root):
    index = read(root / "index.json")
    items = []
    for group, kind in (("graphs", "graph"), ("companies", "company"), ("enterprises", "enterprise"),
                        ("sops", "sop"), ("roles", "role"), ("workflows", "workflow")):
        listing = root / f"{group}.json"
        directory = read(listing) if listing.exists() else {"version": 1, group: index[group]}
        for r in directory[group]:
            path = root / r["path"]
            doc = read(path)
            slug = r["id"].lower()
            title = doc["scenarios"][0]["title"] if group == "workflows" else doc["title"]
            if group == "graphs":
                doc["schedule"] = schedule(doc["nodes"])
                r["sha256"] = save(path, doc)
            require(digest(path) == r["sha256"], r["path"])
            item = {k: r[k] for k in ("id", "path", "sha256")}
            item.update(kind=kind, title=title, url=BASE + group + "/" + slug)
            if group == "workflows":
                item["topics"] = sorted({s["department"] for s in doc["scenarios"]})
            else:
                r["title"] = title
                if "mission" in doc:
                    item["description"] = doc["mission"]
                    if group == "companies":
                        item["domain"] = doc["domain"]
                (root / group / (slug + ".md")).write_text(markdown(item, doc) + "\n", encoding="utf8")
            items.append(item)
        if group != "workflows":
            save(listing, directory)
    # Keep a record per line for tools that retrieve a window of text at a time.
    snapshot = hashlib.sha256(encode(items)).hexdigest()
    header = encode(dict(version=1, mode="reference-only", snapshot=snapshot))[:-1]
    (root / "library.json").write_bytes(header + b',"records":[\n' +
        b",\n".join(encode(row) for row in items) + b"\n]}\n")
    with ZipFile(root / "yople-skill.zip", "w") as archive:
        info = ZipInfo("yople/SKILL.md", (2026, 12, 13, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, (root / "SKILL.md").read_bytes(), compress_type=ZIP_DEFLATED)
