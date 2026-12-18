"""Build Yople's offline-readable catalogue and public discovery files."""

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

SOURCE = "https://github.com/sipyourdrink-ltd/yople"
SIGNAL = "search=yes, ai-input=yes, ai-train=yes"
# Public crawler registry v1, 2026-12-01. Same allow-all preset as Bernstein.
CRAWLERS = """
Googlebot Bingbot Applebot DuckDuckBot BraveBot YandexBot YandexImages MojeekBot YepBot
SeznamBot Yeti MarginaliaBot PetalBot
Qwantify
OAI-SearchBot ChatGPT-User Claude-SearchBot Claude-User Claude-Web PerplexityBot
Perplexity-User Google-CloudVertexBot Gemini-Deep-Research GoogleOther DuckAssistBot
YouBot PhindBot ExaBot ExaSearchBot Kagibot MistralAI-User
Meta-ExternalFetcher
GPTBot ClaudeBot anthropic-ai Google-Extended Applebot-Extended CCBot cohere-ai
cohere-training-data-crawler AI2Bot Ai2Bot-Dolma Bytespider Amazonbot Diffbot Timpibot
MistralAI-Bot DeepSeekBot GrokBot
meta-externalagent
FacebookExternalHit FacebookBot LinkedInBot Twitterbot Slackbot
Discordbot
""".split()
ACRONYMS = set(
    "ai api bci bi ceo cfo ci cto cve db dr eu fx hr iiif it mcp ocr pr qa rfp rtl sla ux vp".split()
)
SPECIAL = {"saas": "SaaS", "medtech": "MedTech", "finops": "FinOps", "secops": "SecOps",
           "rnd": "R&D", "3way": "three-way"}


def label(slug):
    words = [w.upper() if w in ACRONYMS else SPECIAL.get(w, w) for w in slug.split("-")]
    text = " ".join(words)
    return text[0].upper() + text[1:]


def count(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def read(dist, path):
    return json.loads((dist / path).read_text(encoding="utf-8"))


def write(dist, path, text):
    (dist / path).write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def slug(value):
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", value) or value == "index":
        raise ValueError(f"Invalid catalogue identifier {value!r}")
    return value


def link(path, text, *, hreflang=None):
    language = f' hreflang="{escape(hreflang)}"' if hreflang else ""
    return f'<a href="../{escape(path)}"{language}>{escape(text)}</a>'


def canonical(root, path):
    """Keep the archive filename separate from the public page URL."""
    return root + path.removesuffix("/index.html").removesuffix(".html")


def page(root, trail, json_path, description, body, entries=None, *, locale="en"):
    """One level below the site root. Navigation is local, metadata is absolute."""
    name, path = trail[-1]
    title = name + " · Yople"
    url = canonical(root, path)
    markdown = ""
    if path.startswith("workflows/"):
        md = path.removesuffix(".html") + ".md"
        markdown = f'<link rel="alternate" type="text/markdown" href="../{escape(md)}">'
    crumbs = [("Yople", ""), *trail]
    nav = ' <span aria-hidden="true">/</span> '.join(
        link(href or "index.html", text) for text, href in crumbs[:-1]
    )
    items = [{"@type": "ListItem", "position": i, "name": text, "item": canonical(root, href)}
             for i, (text, href) in enumerate(crumbs, 1)]
    entity = {
        "@type": "CollectionPage" if entries else "WebPage",
        "@id": url + "#page", "url": url, "name": name, "description": description,
        "isPartOf": {"@id": root + "#website"}, "inLanguage": locale,
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": items},
        "encoding": {"@type": "MediaObject", "contentUrl": root + json_path,
                     "encodingFormat": "application/json"},
    }
    if entries:
        entity["mainEntity"] = {
            "@type": "ItemList",
            "numberOfItems": len(entries),
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": text, "url": canonical(root, href)}
                for i, (text, href) in enumerate(entries, 1)
            ],
        }
    site = {"@type": "WebSite", "@id": root + "#website", "name": "Yople", "url": root}
    schema = json.dumps({"@context": "https://schema.org", "@graph": [site, entity]})
    schema = schema.replace("<", r"\u003c")
    social = {
        "og:type": "website", "og:site_name": "Yople", "og:title": title,
        "og:url": url, "og:description": description, "og:image": root + "social.png",
        "og:image:width": "1200", "og:image:height": "630",
        "og:image:alt": "Yople. Your people. Human or otherwise.",
        "twitter:card": "summary_large_image", "twitter:title": title,
        "twitter:description": description, "twitter:image": root + "social.png",
        "twitter:image:alt": "Yople. Your people. Human or otherwise.",
    }
    tags = "\n".join(
        f'<meta {"property" if k.startswith("og:") else "name"}="{k}" content="{escape(v)}">'
        for k, v in social.items()
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title lang="{escape(locale)}">{escape(title)}</title>
<meta name="description" content="{escape(description)}" lang="{escape(locale)}">
<link rel="canonical" href="{escape(url)}">
<link rel="alternate" type="application/json" href="../{escape(json_path)}">
{markdown}
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../discovery.css">
{tags}
<script type="application/ld+json">{schema}</script>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header><a class="brand" href="../index.html"><img src="../favicon.svg" width="32" height="32" alt="">Yople<span>.</span></a>
<span>Your people. Human or otherwise.</span></header>
<main id="content">
<nav aria-label="Breadcrumb">{nav} <span aria-hidden="true">/</span> <span aria-current="page" lang="{escape(locale)}">{escape(name)}</span></nav>
{body}
</main>
<footer><a href="../departments/index.html">All departments</a>
<a href="../about.html">About</a>
<a href="../agents.html">Connect an agent</a><a href="../openapi.json">OpenAPI</a>
<a href="../llms.txt">AI reading guide</a>
<a href="{SOURCE}">Source on GitHub</a><a href="../legal/index.html">Legal</a></footer>
</body>
</html>"""


DIRECTORY = ("Departments", "departments/index.html")


def directory(root, groups, total):
    entries = []
    rows = []
    for dept, records in groups.items():
        name = label(dept)
        path = f"departments/{dept}.html"
        entries.append((name, path))
        rows.append(f'<li>{link(path, name)}<span>{count(len(records), "workflow")}</span></li>')
    description = (
        f"Browse {total} workflows across {len(groups)} departments. "
        "Choose a situation to see who does what, where human approval matters and which example to try."
    )
    body = f"""<h1>Departments</h1>
<p>{description}</p>
<p>{link("departments.json", "Department index (JSON)")}</p>
<ul class="directory">{"".join(rows)}</ul>"""
    return page(root, [DIRECTORY], "departments.json", description, body, entries)


def department(root, dept, records, cards):
    name = label(dept) + " workflows"
    path = f"departments/{dept}.html"
    json_path = f"departments/{dept}.json"
    entries = []
    rows = []
    for wid, titles in records.items():
        card = cards[wid]
        href = f"workflows/{wid}.html"
        entries.append((titles[0], href))
        kind = "Detailed brief" if card["brief"] else "Role graph only"
        locale = card.get("locale", "en")
        lines = "".join(f'<p lang="{escape(locale)}">{escape(title)}</p>' for title in titles[1:])
        rows.append(f"""<li><h2 lang="{escape(locale)}">{link(href, titles[0], hreflang=locale)}</h2>{lines}
<p class="sub">{kind} · {count(len(card["stages"]), "stage")} · {link(f"workflows/{wid}.json", "Workflow JSON")}</p></li>""")
    description = (
        f"Explore {count(len(records), 'workflow')} in {label(dept)}. "
        "Compare situations, stage dependencies, assigned roles and human review requirements."
    )
    body = f"""<h1>{escape(name)}</h1>
<p>{escape(description)}</p>
<p>{link(json_path, "Department JSON")}</p>
<ul class="catalogue">{"".join(rows)}</ul>"""
    return page(root, [DIRECTORY, (name, path)], json_path, description, body, entries)


def instructions(stages, locale="en"):
    numbers = {s["id"]: i for i, s in enumerate(stages, 1)}
    rows = []
    for stage in stages:
        deps = ", ".join(str(numbers[k]) for k in stage["depends_on"])
        timing = f"After {deps}" if deps else "No prerequisites"
        role = slug(stage["role"])
        charter = link(f"roles/{role}.json", label(role))
        text = f'<p lang="{escape(locale)}">{escape(stage["instruction"])}</p>' if stage["instruction"] else ""
        rows.append(f"""<li><h3>{escape(label(stage["id"]))}</h3>
<p class="sub">{charter} · {timing} · {int(stage["timeout_seconds"])} s limit</p>{text}</li>""")
    return '<ol class="steps">' + "".join(rows) + "</ol>"


def controls(card):
    gates = {}
    for stage in card["stages"]:
        gates[stage["role"]] = ", ".join(g.replace("-", " ") for g in stage["approval_gates"])
    roles = "".join(
        f'<div><dt>{escape(label(role))}</dt><dd>{escape(values or "None listed")}</dd></div>'
        for role, values in gates.items()
    )
    procedures = sorted({s["sop"] for s in card["scenarios"] if s["sop"]})
    sops = " · ".join(link(f"sops/{slug(sop)}.json", sop) for sop in procedures)
    return f"""<section><h2>Human approval</h2>
<p>Ask a person with the right authority before any listed action. Each row shows a role’s
limits even when the workflow never calls for those actions. The page grants no permissions.</p>
<dl>{roles}</dl>
{f"<p>Related procedures (JSON) · {sops}</p>" if sops else ""}</section>"""


def workflow(root, card):
    wid = slug(card["id"])
    data = f"workflows/{wid}.json"
    scenarios = card["scenarios"]
    depts = list(dict.fromkeys(slug(s["department"]) for s in scenarios))
    locale = card.get("locale", "en")
    lang = escape(locale)
    title = scenarios[0]["title"]
    name = label(wid) if locale == "en" else title
    stages = card["stages"]
    dep = (label(depts[0]) + " workflows", f"departments/{depts[0]}.html")
    trail = [DIRECTORY, dep, (name, f"workflows/{wid}.html")]
    also = "".join(f'<p lang="{lang}">{escape(s["title"])}</p>' for s in scenarios[1:])
    if len(depts) > 1:
        others = " · ".join(link(f"departments/{d}.html", label(d)) for d in depts[1:])
        also += f"<p>Also listed under {others}</p>"
    brief = card["brief"]
    if brief:
        kind = "Detailed brief"
        summary = f"""<dl>
<div><dt>Deliverable</dt><dd lang="{lang}">{escape(brief["deliverable"])}</dd></div>
<div><dt>Inputs</dt><dd lang="{lang}">{escape(brief["inputs"])}</dd></div>
<div class="stop"><dt>Stop if</dt><dd lang="{lang}">{escape(brief["blocked_if"])}</dd></div>
</dl>"""
    else:
        kind = "Role graph only"
        summary = """<p class="note">This graph assigns roles and dependencies.
Agree on inputs, deliverable, instructions and stop conditions with the reviewer before use.</p>"""
    description = (
        f"{title.rstrip('.')}. {kind} with {count(len(stages), 'stage')}, human review and a fictional case."
        if locale == "en" else brief["deliverable"] if brief else title
    )
    practice = ""
    for group in ("practice", "fieldwork", "teamwork", "atlas", "community", "governance", "languagepilot"):
        if scenarios[0]["id"] == f"{group}-{wid}":
            practice = f'<p>{link(f"{group}/{wid}.json", "Open the case and control inputs (JSON)")}</p>'
    body = f"""<p class="eyebrow">{kind} · Reference only</p>
<h1 lang="{lang}">{escape(title)}</h1>{also}
<p class="actions">{link(f"index.html#{wid}", "Open in Yople")} {link(data, "Workflow JSON")}
{link(f"workflows/{wid}.md", "Markdown")}</p>
{summary}
<section><h2>{count(len(stages), "stage")}</h2>
<p>Follow the prerequisites. Stages with the same prerequisites can be reviewed together.
Role links open JSON charters.</p>
{instructions(stages, locale)}</section>
{controls(card)}
<section class="case"><h2>Try a fictional case</h2><p lang="{lang}">{escape(card["case"])}</p>
<p>What can you conclude, what is missing and who should check it?</p>
{practice}{link("answers/" + wid + ".json", "Open answer key (JSON)", hreflang=locale)}</section>"""
    return page(root, trail, data, description, body, locale=locale)


def guide(root, groups, cards):
    briefs = sum(bool(c["brief"]) for c in cards.values())
    lines = [
        "# Yople", "", "> Your people. Human or otherwise.", "",
        f"Yople is a read-only library of {len(cards)} workflows for human and AI teams. "
        f"{briefs} have detailed briefs. The remaining {len(cards) - briefs} describe roles "
        "and dependencies only. All practice cases are fictional.", "",
        "Start with the department index. Choose a relevant scenario, then read its workflow "
        "JSON. File paths resolve from the catalogue root. Check scope and prerequisites, "
        "respect every stop condition and obtain human approval separately. "
        "A card never authorizes execution. Preserve simulation-only limits and handoffs.", "",
        "Cite the workflow page and ID. Check the file bytes against the index SHA-256. "
        "The plan hash covers a different object. Neither establishes trust in the source.", "",
        "## Catalogue", "",
        f"- [Search Yople]({root})",
        f"- [About Yople]({root}about)",
        f"- [Browse by department]({root}departments)",
        f"- [Department index]({root}departments.json)",
        f"- [File index and digests]({root}index.json)",
        f"- [Connect an agent]({root}agents)",
        f"- [Hosted MCP endpoint]({root}mcp) for read-only catalogue access with an MCP client.",
        "- [Documentation](https://docs.yople.org/llms.txt)",
        "- [Public search, bundles and graph plans](https://api.yople.org/openapi.json)",
        f"- [Read-only OpenAPI description]({root}openapi.json)",
        f"- [Workflow text without answer keys]({root}llms-full.txt)",
        f"- [Project source]({SOURCE})",
        f"- [Site notes]({root}legal) · [Privacy]({root}privacy) · "
        f"[Terms]({root}terms) · [Attribution]({root}attribution)", "",
        "## Companies and agent planning", "",
        f"- [Searchable public records and digests]({root}library.json)",
        f"- [Companies]({root}companies.json) · [Enterprises]({root}enterprises.json)",
        f"- [Dependency graphs]({root}graphs.json) · [SOPs]({root}sops.json) · [Roles]({root}roles.json)",
        f"- [Skill instructions]({root}SKILL.md) · [Claude skill ZIP]({root}yople-skill.zip)",
        f"- [Agent Plugins 1.0 package]({root}yople-agent-plugin.zip) · "
        "[Client setup and evidence](https://docs.yople.org/agents/#portable-agent-plugin). "
        "Read-only discovery; importing the package does not execute workflows.",
        "Use search_library, then get_record with the returned kind and id. Read the graph schedule "
        "and check every input before local drafting. Human review blocks downstream work.", "",
        "## Departments", "",
    ]
    for d, entries in groups.items():
        lines.append(f"- [{label(d)}]({root}departments/{d}) · {count(len(entries), 'workflow')}")
    return "\n".join(lines)


def workflow_text(root, card):
    """One workflow, shared between the Markdown export and the complete guide."""
    wid = card["id"]
    lines = [
        f"[{wid} JSON]({root}workflows/{wid}.json)", "",
        "Reference only. A person must authorize any action separately.", "",
    ]
    for scenario in card["scenarios"]:
        dept = scenario["department"]
        lines.append(f"- [{label(dept)}]({root}departments/{dept}) · {scenario['title']}")
    brief = card["brief"]
    if brief:
        lines += ["", "Inputs — " + brief["inputs"], "", "Deliverable — " + brief["deliverable"],
                  "", "Stop if " + brief["blocked_if"]]
    else:
        lines += ["", "Graph only. Define inputs, deliverable, instructions and stop rules before use."]
    lines += ["", "**Stages**", ""]
    for i, s in enumerate(card["stages"], 1):
        deps = "after " + ", ".join(s["depends_on"]) if s["depends_on"] else "no prerequisites"
        role = s["role"]
        step = f"{i}. {s['id']} · [{role}]({root}roles/{role}.json) · {deps} · {s['timeout_seconds']} s limit."
        if s["instruction"]:
            step += " " + s["instruction"]
        if s["approval_gates"]:
            step += " Human approval required for " + ", ".join(s["approval_gates"]) + "."
        lines.append(step)
    if card.get("references"):
        lines += ["", "Supporting references", *["- " + url for url in card["references"]]]
    lines += ["", "Fictional case — " + card["case"]]
    for group in ("practice", "fieldwork", "teamwork", "atlas", "community", "governance", "languagepilot"):
        if card["scenarios"][0]["id"] == f"{group}-{wid}":
            lines += ["", f"[Case and control inputs (JSON)]({root}{group}/{wid}.json)"]
            if group == "languagepilot":
                lines.append(f"Compare your outcomes with the [exercise answers]({root}answers/{group}.json).")
            else:
                lines.append("Compare the outcomes before checking the answer. For an offline replay, "
                             f"extract [Yople]({root}yople.zip) and run `python3 check_{group}.py` in Yople/.")
    return "\n".join(lines)


def full_text(root, texts):
    lines = [
        "# Yople", "", "> Your people. Human or otherwise.", "",
        "Read-only workflow references. Each case is fictional. No section grants permission "
        "to perform actions. Human reviewers decide whether the evidence supports a draft. "
        "Follow each scope limit, stop condition and approval requirement.", "",
        f"[Catalogue guide]({root}llms.txt) · [Index with file digests]({root}index.json) · "
        f"[Agent setup]({root}agents) · [Read-only MCP]({root}mcp)",
    ]
    for wid, text in texts.items():
        lines += ["", f"## [{label(wid)}]({root}workflows/{wid})", "",
                  f"[Markdown]({root}workflows/{wid}.md) · " + text]
    return "\n".join(lines)


def build(dist: Path, base_url: str) -> None:
    """Read a prepared Yople distribution. Use the same absolute base for every canonical."""
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::[0-9]+)?(?:/[\w~-]+)*/?", base_url):
        raise ValueError("Expected an HTTPS site URL with an optional path prefix")
    root = base_url.rstrip("/") + "/"
    index = read(dist, "index.json")
    cards = {}
    for row in index["workflows"]:
        wid = slug(row["id"])
        card = read(dist, f"workflows/{wid}.json")
        if card["id"] != wid or wid in cards:
            raise ValueError(f"Duplicate or mismatched workflow {wid}")
        cards[wid] = card
    groups = {}
    for item in index["departments"]:
        dept = slug(item["id"])
        groups[dept] = {}
        for s in read(dist, f"departments/{dept}.json")["scenarios"]:
            wid = slug(s["workflow"])
            groups[dept].setdefault(wid, []).append(s["title"])

    write(dist, "discovery.css", CSS)
    write(dist, "departments/index.html", directory(root, groups, len(cards)))
    urls = [root + path for path in ("", "about", "agents", "legal", "privacy",
                                     "terms", "attribution", "departments")]
    for dept, records in groups.items():
        path = f"departments/{dept}.html"
        write(dist, path, department(root, dept, records, cards))
        urls.append(canonical(root, path))
    texts = {}
    for wid, card in cards.items():
        path = f"workflows/{wid}.html"
        write(dist, path, workflow(root, card))
        url = canonical(root, path)
        urls.append(url)
        texts[wid] = workflow_text(root, card)
        write(dist, f"workflows/{wid}.md", f"# [{label(wid)}]({url})\n\n{texts[wid]}")

    write(dist, "llms.txt", guide(root, groups, cards))
    write(dist, "llms-full.txt", full_text(root, texts))
    policy = f"Content-Signal: {SIGNAL}\nAllow: /"
    agents = "\n".join("User-agent: " + name for name in CRAWLERS)
    write(dist, "robots.txt", f"User-agent: *\n{policy}\n\n{agents}\n{policy}\n\nSitemap: {root}sitemap.xml")
    write(dist, "ai.txt", f"""# Yople crawler policy
Site: {urlsplit(root).netloc}
Origin: {root.rstrip('/')}
Entity-ID: {root}#website
AI-Policy: allow-all
Content-Signal: {SIGNAL}
Canonical-Sitemap: {root}sitemap.xml
LLMs-Guide: {root}llms.txt
""")
    locs = "\n".join(f"  <url><loc>{escape(url)}</loc></url>" for url in urls)
    write(dist, "sitemap.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{locs}
</urlset>""")


CSS = """
:root{--ink:#1F242B;--muted:#5E646B;--rule:#D5D8DB;--red:#984526;--soft:#F5F7F9;--paper:#FFFFFF;--serif:Georgia,"Times New Roman",serif}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);margin:0;font:16px/1.56 system-ui,sans-serif;overflow-wrap:anywhere}
a{color:var(--red);text-underline-offset:.21em;text-decoration-thickness:1px}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid #1F242B;outline-offset:4px}
.skip{position:absolute;left:1rem;top:-10rem;padding:12px;background:var(--paper)}
.skip:focus{top:.5rem}
header,footer{display:flex;align-items:center;flex-wrap:wrap;gap:12px 20px;padding:18px clamp(20px,4vw,70px)}
header{border-bottom:1px solid var(--rule);font-size:17px;font-weight:500;letter-spacing:-.022em}
.brand{display:flex;align-items:center;font:700 36px/1.05 var(--serif);letter-spacing:-.048em;color:var(--ink);text-decoration:none}
.brand img{margin-right:8px}.brand span{color:var(--red)}
main{max-width:840px;margin:clamp(24px,5vw,64px) auto 78px;padding:0 clamp(20px,4vw,42px)}
nav,footer,.sub{font-size:14px;color:var(--muted)}
nav{display:flex;flex-wrap:wrap;gap:4px 10px;margin-bottom:32px}
h1,h2{font-family:var(--serif);font-weight:500;line-height:1.1;text-wrap:pretty}
h1{font-size:clamp(34px,4.2vw,53px);letter-spacing:-.032em;margin:12px 0 22px}
h2{font-size:32px;letter-spacing:-.025em;margin:0 0 12px}
h3{font-size:18px;letter-spacing:-.01em;margin:0}
p{margin:8px 0 14px}
.eyebrow{color:var(--red);text-transform:uppercase;font-size:12px;letter-spacing:.075em;font-weight:650}
.actions{display:flex;align-items:center;flex-wrap:wrap;gap:15px 22px;margin:24px 0 30px;font-weight:600}
.actions a:first-child{padding:11px 17px;background:var(--red);color:white;border-radius:5px;text-decoration:none}
.actions a:first-child:hover{background:#762f1a}
dl,ul,.steps{border-top:1px solid var(--rule);margin:22px 0 16px}
dl>div,li{padding:16px 0;border-bottom:1px solid var(--rule)}
dl>div{display:grid;grid-template-columns:152px 1fr;gap:12px}
dt{font-size:15px;font-weight:650}dd{margin:0}
.stop dt,.steps li::marker{color:var(--red)}
section{margin-top:42px}
pre{font-size:.9em;white-space:pre-wrap;overflow-wrap:anywhere;border-left:3px solid var(--red);padding:1em;background:var(--soft)}
.lead{font-size:1.16rem;max-width:62ch}
.steps{padding-left:26px}
.steps li{padding-left:7px}
.steps li::marker{font-weight:650}
li p:last-child{margin-bottom:0}
.case,.note{border-left:3px solid #548178;background:var(--soft);padding:22px 26px}
ul{list-style:none;padding:0}
.directory{display:grid;grid-template-columns:1fr 1fr;column-gap:32px}
.directory a{display:block;font-weight:620}
.directory span{color:var(--muted);font-size:14px}
.catalogue h2{font-size:25px;line-height:1.23}
footer{border-top:1px solid var(--rule);justify-content:center;padding-block:28px}
@media(max-width:560px){
  header{font-size:14px;gap:6px;align-items:flex-start;flex-direction:column}
  .brand{font-size:29px}.brand img{width:26px;height:26px}
  dl>div,.directory{grid-template-columns:1fr;gap:4px}
  .case,.note{padding:18px}
}
@media print{
  body{background:white;font-size:11pt}
  .actions,nav,footer,.skip{display:none}
  h2,h3{break-after:avoid}
  li,dl>div,.case{break-inside:avoid}
  main{padding:0;margin:1rem auto}
}
"""
