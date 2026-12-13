# Contributing to Yople

A helpful change solves one recognizable problem. Examples include a misleading search result, an ambiguous stop condition or a keyboard interaction that fails on a narrow screen.

## Report a problem

Use the project’s issue tracker if available, or send a short note to the [studio](mailto:hey@sipyourdrink.ltd). Include the workflow ID or page path, what you expected and what happened. For a search problem, add a **fictional** query and a better match. For accessibility feedback, list the browser, input method and affected step.

Identify where the problem occurred. A search in the [browser](https://yople.org/), a call to the local stdio adapter and a request to the public endpoint at `https://yople.org/mcp` can give different results. Use a synthetic example. Do not paste a private conversation, customer file, request headers or unedited logs into a report.

Public reports and pull requests can be copied. Remove identifying details, private records, secrets and customer examples. Follow [SECURITY.md](SECURITY.md) for sensitive concerns.

## Prepare a change

1. Start from the [project instructions](README.md). Edit source files, rebuild and review the diff. Hand edits to generated cards or checksums can disappear in the next build.
2. Keep a workflow traceable to its source. For changes to imported process definitions, identify the [org-kit source](https://github.com/sipyourdrink-ltd/bernstein-addons/tree/main/plugins/org-kit) and revision. Include a synthetic case, an expected outcome and the specific evidence a human should check.
3. Keep suggestions separate from execution. Examples should state where to stop or seek review. Include a case that can proceed when the evidence supports it. Keep public examples and answer keys out of blind evaluations.
4. For a UI change, try both a narrow viewport and keyboard navigation. For changes to data handling, describe the new requests, storage or logging and update the [privacy page](static/legal/privacy/index.html) in the same change.
5. For MCP changes, test search and lookup locally with fictional inputs. Keep the public Worker read-only and stateless. Avoid recording queries and results in application logs, caches or diagnostics. Verify that browser searches and local stdio calls work without a request to the public endpoint.
6. In the pull request, describe the problem, the files you changed, how you tested the result and any remaining limitations. A small before-and-after example is useful.

If you change the legal pages, run `python3 -B -m unittest discover -s tests -p 'test_legal.py'` from the repository root. Check the [release review notes](docs/legal-review.md) before changing any operator or provider statement.

## Rights and attribution

Submit material you wrote or have permission to contribute. Identify third-party sources, licenses and required notices. Unless you explicitly state otherwise, contributions intentionally submitted for inclusion are covered by section 5 of the [Apache License 2.0](LICENSE), subject to any applicable separate agreement. See [attribution](ATTRIBUTION.md) for the snapshot and its upstream notices.
