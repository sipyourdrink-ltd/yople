# Yople.

**Your people. Human or otherwise.**

An open library of **161 workflows, 50 roles, 16 operating procedures and 173 scenarios** across **32 departments**. Pick a task, see who owns each step, check what should stop the work and try a fictional case before giving it to a team. Use one file, keep a complete offline copy or connect an AI client.

[Browse Yople](https://yople.org/) · [Download ZIP](https://yople.org/yople.zip) · [API & MCP](https://yople.org/agents.html) · [Source and credits](ATTRIBUTION.md)

## Try one task

- [Check an agent delegation](https://yople.org/workflows/agent-delegation-boundaries.html). Compare the proposed scope with every parent mandate.
- [Turn a short lead into a sourced news draft](https://yople.org/workflows/seed-to-news-draft.html). Follow the evidence through the headline and body.
- [Browse astronomy](https://yople.org/departments/astronomy.html). Choose a case, step through the work, then compare your assessment with the reference answer.

The [directory](https://yople.org/departments/) works without JavaScript. Browser search runs locally. The reader includes the answers for offline use, so cases are for practice, not secure exams. A workflow does not execute a task, grant permission, provide professional advice or remove any human approval requirement.

## For agents

Start with [departments.json](https://yople.org/departments.json), select a department and follow the relative JSON paths. For exact lookups use [index.json](https://yople.org/index.json). Pin its revision for reproducible results and compare file digests before use. The index records checksums, not signatures.

- [OpenAPI 3.1](https://yople.org/openapi.json) describes the public GET routes. [API catalog](https://yople.org/.well-known/api-catalog) and [llms.txt](https://yople.org/llms.txt) provide discovery.
- Set a Streamable HTTP MCP client to `https://yople.org/mcp`. Call `search_workflows` with `{"query":"news","limit":3}`, then `get_workflow` with `{"id":"seed-to-news-draft"}`. Use public keywords only. The endpoint accepts POST requests. Opening it as a web page returns 405.
- For local stdio access, extract the archive and run `python -B catalog_mcp.py` in the Yople directory with the optional requirements installed. It also provides `catalog://index` and `catalog://workflows/{id}` resources.

The site and adapters rank short queries differently. The two included 24-query pilot sets are regression examples for local search. Check the suggested case before relying on it. No model subscription or Bernstein installation is required.

## Build from source

Use Python 3.12. Building the reader requires only its standard library. The HTTP tests use Node.js 24.

```sh
python -B scripts/build.py
python -B scripts/verify_dist.py
python -B -m unittest discover -s tests -v
node edge/site-test.mjs
node edge/test.mjs dist
```

Open `dist/index.html` or serve the directory locally with `python -m http.server 8000 --bind 127.0.0.1 --directory dist`. To run the extra local MCP checks from a source checkout, use a fresh virtual environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -B dist/verify.py --mcp
python -B dist/smoke_mcp.py
```

This edition is an independent snapshot of Bernstein org-kit. Upstream code and executable plugins stay in [bernstein-addons](https://github.com/sipyourdrink-ltd/bernstein-addons). The library packages reference material only. See [operations](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/operations.md), [contributing](https://github.com/sipyourdrink-ltd/yople/blob/main/CONTRIBUTING.md), [private reporting](https://github.com/sipyourdrink-ltd/yople/blob/main/SECURITY.md) and [site terms](https://yople.org/legal/terms/).

## License

[Apache-2.0](LICENSE). Keep [NOTICE](NOTICE), [NOTICE-org-kit](NOTICE-org-kit) and [source attribution](ATTRIBUTION.md) with copies.
