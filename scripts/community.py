"""Stage reviewed organization packages without changing pinned inputs."""
import json

import library


def stage(root, source):
    package = library.read(source / "records.json")
    library.require(set(package) == {"version", "roles", "sops", "companies"} and package["version"] == 1,
                    "Invalid community record package")
    library.require([r["role"] for r in package["roles"]] == ["circulation-coordinator"]
                    and [r["id"] for r in package["sops"]] == ["SOP-LENDING-01"]
                    and [r["id"] for r in package["companies"]] == ["story-kit-library"], "Unexpected community identities")
    stage_package(root, package, "community")


def stage_newsroom(root, source):
    package = library.read(source / "records.json")
    library.require(set(package) == {"version", "roles", "sops", "companies", "enterprises"}
                    and package["version"] == 1, "Invalid newsroom package")
    for group, count in (("roles", 6), ("sops", 4), ("companies", 3), ("enterprises", 1)):
        library.require(len(package[group]) == count, f"Incomplete newsroom {group}")
    stage_package(root, package, "newsroom")


def stage_academic(root, source):
    package = library.read(source / "records.json")
    library.require(set(package) == {"version", "roles", "sops", "companies", "enterprises"}
                    and package["version"] == 1, "Invalid academic package")
    for group, count in (("roles", 7), ("sops", 4), ("companies", 3), ("enterprises", 1)):
        library.require(len(package[group]) == count, f"Incomplete academic {group}")
    stage_package(root, package, "academic")


def stage_package(root, package, collection):
    index = library.read(root / "index.json")
    roles = {r["id"] for r in index["roles"]}
    departments = {r["id"] for r in index["departments"]}
    for group, identity in (("roles", "role"), ("sops", "id")):
        existing = {r["id"] for r in index[group]}
        for row in package[group]:
            key = row[identity]
            library.require(key not in existing and row.get("body") and row.get("locale") == "en", key)
            library.require(row.get("source") == library.NOTES + collection + ".md" and row.get("references"), key)
            library.require(isinstance(row.get("approval_gates"), list) and row["approval_gates"], key)
            if group == "roles":
                library.require(row["department"] in departments and row["reports_to"] in roles, key)
                roles.add(key)
            else:
                library.require(row["owner_role"] in roles and set(row["participants"]) <= roles, key)
            library.require(isinstance(key, str) and key.isascii() and key.replace("-", "").isalnum(), key)
            existing.add(key)
            path = f"{group}/{key}.json"
            index[group].append({"id": key, "path": path, "sha256": library.save(root / path, row)})
        index[group].sort(key=lambda r: r["id"])
    library.save(root / "index.json", index)
    organizations = library.read(root / "organizations.json")
    existing = {r["id"] for r in organizations["organizations"] + organizations["enterprises"]}
    for row in package["companies"] + package.get("enterprises", []):
        library.require(row["id"] not in existing, "Duplicate organization")
        existing.add(row["id"])
    organizations["organizations"].extend(package["companies"])
    organizations["enterprises"].extend(package.get("enterprises", []))
    # Organization records retain their established input field order. Sorting
    # this staged source would change every existing company/enterprise digest.
    (root / "organizations.json").write_text(
        json.dumps(organizations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
