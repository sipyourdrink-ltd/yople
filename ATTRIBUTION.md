# Yople sources and credits

This distribution includes a portable snapshot of [Bernstein org-kit](https://github.com/sipyourdrink-ltd/bernstein-addons/tree/fc6ee35c6ff13cdbe4cb04c0eba61726c4a34eda/plugins/org-kit) and uses the [portable exporter](https://github.com/sipyourdrink-ltd/bernstein-addons/tree/fdab1a6d2b76d5cb20d9e17757168a7a4d16fade/plugins/org-kit). The source revision identifies the data. The exporter revision identifies the conversion code.

Yople reorganizes the material for reading and search. It adds a browser interface, summary projections, local and hosted MCP adapters, an OpenAPI document and examples. The public endpoint at `https://yople.org/mcp` runs separately from the downloadable catalog. A downloaded summary is a selection of fields. To compare the full record with the original snapshot, use the workflow JSON and its corresponding entry in the catalog index.

The ten [pilot cases](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/pilot.md) and the company and enterprise definitions are original Yople material. They extend a staged copy of the upstream directory and index. Upstream workflow bytes stay unchanged. For pilots, plan_hash is SHA-256 over the brief, stages and completion_nodes object encoded as compact UTF-8 JSON with sorted keys. Third-party references document related work and do not indicate endorsement.

This collection cites the [O*NET® 31.0 Database](https://www.onetcenter.org/database.html) from the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O*NET® is a trademark of USDOL/ETA. Yople selected and grouped occupational references, then wrote the fictional cases, thresholds, procedures and checks independently. USDOL/ETA has not approved, endorsed or tested these changes. The [source register](https://github.com/sipyourdrink-ltd/yople/blob/main/teamwork/references.json) identifies task IDs, activity codes, source versions and supplementary credits. No source instructions or raw task lists are distributed here.

The [practice](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/practice.md) and [fieldwork](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/fieldwork.md) collections are original Yople exercises under Apache-2.0. The fieldwork source notes identify the publishers, version evidence and scope of each reference. External manuals, assets and templates are excluded. The fictional settings, checks and expected outcomes come from Yople.

The [Atlas collection](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/atlas.md) adds 150 original Yople exercises with fictional inputs, comparison cases and answer keys. Its [source register](https://github.com/sipyourdrink-ltd/yople/blob/main/atlas/sources.json) records the project references and revisions used for topic context. These references do not imply endorsement.

Keep the following files with distributions.

- [LICENSE](LICENSE) contains the full Apache License, Version 2.0.
- [NOTICE](NOTICE) credits bernstein-addons, Copyright 2026 Alex Chernysh.
- [NOTICE-org-kit](NOTICE-org-kit) credits bernstein-org-kit, Copyright 2026 Alex Chernysh.

Section 4 of the license covers redistribution and notices of changes to files. Section 6 covers trademarks. Independently installed software and linked works keep their own licensing terms.

The English site notes were written for Yople. The [studio metadata repository](https://github.com/sipyourdrink-ltd/legal) identifies the studio and its general contact. This distribution does not include the studio’s shared policy documents, shared footer data or custom 404 artwork.
