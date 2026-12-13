"""Overlay prerendered pages on the distribution after the offline ZIP is sealed."""
import json
import shutil
import subprocess
from pathlib import Path

from build import ROOT, manifest

dist = ROOT / "dist"
site = ROOT / "site"
pages = {
    "roles.html": "roles/index.html",
    "departments.html": "departments/index.html",
    "legal.html": "legal/index.html",
    **{f"{name}.html": f"legal/{name}/index.html" for name in ("terms", "privacy", "attribution")},
}
sources = {p.relative_to(site).as_posix(): p for p in site.rglob("*") if p.is_file()}
expected = {p.relative_to(dist).as_posix() for p in dist.rglob("*.html")}
index = json.loads((dist / "index.json").read_bytes())
roles = ["roles"] + ["roles/" + r["id"] for r in index["roles"]]
expected.add("roles/index.html")
expected.update(path + ".html" for path in roles[1:])
sitemap = dist / "sitemap.xml"
extra = "".join(f"  <url><loc>https://yople.org/{path}</loc></url>\n" for path in roles)
sitemap.write_text(sitemap.read_text().replace("</urlset>", extra + "</urlset>"))
with (dist / "llms.txt").open("a", encoding="utf8") as guide:
    guide.write("\n[Browse role profiles](https://yople.org/roles)\n")
actual = {pages.get(p, p) for p in sources if p.endswith(".html")}
if actual != expected:
    raise ValueError(f"Page set mismatch: {sorted(actual ^ expected)[:12]}")
for name, src in sources.items():
    if not (name.endswith(".html") or name.startswith(("_astro/", "summaries/"))):
        raise ValueError(f"Unexpected build output {name}")
    dest = dist / pages.get(name, name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
subprocess.run(["node", "scripts/notices.mjs"], check=True, cwd=ROOT)
manifest(dist)
print(f"Published {len(actual)} pages alongside the offline ZIP")
