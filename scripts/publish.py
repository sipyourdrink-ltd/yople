"""Overlay prerendered pages on the distribution after the offline ZIP is sealed."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import catalog_parts
from build import ROOT, manifest
from exchange_api import description

dist = ROOT / "dist"
site = ROOT / "site"
pages = {
    "press.html": "press/index.html",
    **{f"{name}.html": f"{name}/index.html" for name in ("roles", "companies", "enterprises", "graphs", "sops")},
    "departments.html": "departments/index.html",
    "legal.html": "legal/index.html",
    **{f"{name}.html": f"legal/{name}/index.html" for name in ("terms", "privacy", "attribution")},
}
sources = {p.relative_to(site).as_posix(): p for p in site.rglob("*") if p.is_file()}
expected = {p.relative_to(dist).as_posix() for p in dist.rglob("*.html")}
index = json.loads((dist / "index.json").read_bytes())
expected.add("press/index.html")
pages["exchange.html"] = "exchange/index.html"
expected.add("exchange/index.html")
shutil.copyfile(ROOT / "src/data/exchange.json", dist / "exchange.json")
(dist / "exchange-openapi.json").write_text(json.dumps(description(json.loads((dist / "exchange.json").read_bytes()))))
(dist / "farm-yople").mkdir(exist_ok=True)
shutil.copyfile(ROOT / "skills/farm-yople/SKILL.md", dist / "farm-yople/SKILL.md")
expected.update(("playground.html", "automations.html", "procedures.html"))
extra_paths = ["roles", "procedures", "automations"] + ["roles/" + r["id"] for r in index["roles"]]
expected.add("roles/index.html")
expected.update("roles/" + r["id"] + ".html" for r in index["roles"])
extra_paths.extend(("press/", "exchange/"))
for name in ("companies", "enterprises", "graphs", "sops"):
    rows = json.loads((dist / f"{name}.json").read_bytes())[name]
    expected.add(name + "/index.html")
    extra_paths.append(name)
    for row in rows:
        slug = name + "/" + row["id"].lower()
        expected.add(slug + ".html")
        extra_paths.append(slug)
for prefix in ("ru", "zh-hans", "hi"):
    pages[prefix + ".html"] = prefix + "/index.html"
    expected.update((prefix + "/index.html", prefix + "/agents.html", prefix + "/playground.html"))
    extra_paths.extend((prefix + "/", prefix + "/agents"))
sitemap = dist / "sitemap.xml"
extra = "".join(f"  <url><loc>https://yople.org/{path}</loc></url>\n" for path in extra_paths)
sitemap.write_text(sitemap.read_text().replace("</urlset>", extra + "</urlset>"))
procedures = json.loads((ROOT / "src/lib/procedures.json").read_bytes())
kits = json.loads((ROOT / "src/lib/automations.json").read_bytes())["items"]
with (dist / "llms.txt").open("a", encoding="utf8") as guide:
    guide.write("\n[Exchange card editor](https://yople.org/exchange/) · [Capabilities](https://yople.org/exchange.json)\n")
    guide.write("[farm-yople](https://yople.org/farm-yople/SKILL.md) · [Exchange OpenAPI](https://yople.org/exchange-openapi.json)\n")
    guide.write("\n[Browse role profiles](https://yople.org/roles)\n")
    guide.write("\n## Procedures and calculation kits\n\n")
    guide.write(f"- [Step-by-step procedures](https://yople.org/procedures): Browse step-by-step instructions for completing a task. {len(procedures)} available.\n")
    guide.write(f"- [Calculation kits](https://yople.org/automations): Find a reusable calculation kit for your workflow. {len(kits)} available, with n8n, Zapier and Workato files.\n")
actual = {pages.get(p, p) for p in sources if p.endswith(".html")}
if actual != expected:
    raise ValueError(f"Page set mismatch: {sorted(actual ^ expected)[:12]}")
for name, src in sources.items():
    if name.startswith("automations/"):
        source = ROOT / "public" / name
        if src.suffix not in {".json", ".zip"} or not source.is_file() or src.read_bytes() != source.read_bytes():
            raise ValueError(f"Unknown automation file {name}")
    elif not (name.endswith(".html") or name.startswith(("_astro/", "summaries/"))):
        raise ValueError(f"Unexpected build output {name}")
    dest = dist / pages.get(name, name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
subprocess.run(["node", "scripts/notices.mjs"], check=True, cwd=ROOT)
subprocess.run([sys.executable, "-B", "docs-site/build.py", str(dist / "manual")], check=True, cwd=ROOT)
catalog_parts.publish(dist)
manifest(dist)
print(f"Published {len(actual)} pages alongside the offline ZIP")
