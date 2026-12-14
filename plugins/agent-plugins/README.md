# Agent Plugins 1.0.0 schema provenance

The two JSON schemas in `schemas/1.0.0/` are unmodified copies from the
[Agent Plugins specification](https://agent-plugins.org/specification), pinned to
[upstream commit a22c4937fb463d79e4a9d361580aa56d2116a631](https://github.com/agentplugins/agent-plugins-spec/tree/a22c4937fb463d79e4a9d361580aa56d2116a631).
They matched the canonical HTTPS schema URLs byte for byte when checked on
14 December 2026.

| File | Canonical URL | SHA-256 |
| --- | --- | --- |
| `plugin.schema.json` | `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json` | `0a4aad95ce337878ad38802ebf0daa3fde76abe3f65400c86bcbb1ec0b3ab883` |
| `mcp.schema.json` | `https://agent-plugins.org/schemas/1.0.0/mcp.schema.json` | `6539175bfcdf43085855183e86da40ea94b166547a72b47ae9a0a390516d3acb` |

The upstream project licenses schemas and software under Apache-2.0; a copy is
in [LICENSE](LICENSE). The upstream specification and documentation use a
separate license, as recorded in its
[licensing notice](https://github.com/agentplugins/agent-plugins-spec/blob/a22c4937fb463d79e4a9d361580aa56d2116a631/LICENSE.md).
These schemas are development-time inputs and are not fetched by a client or
included in the installable plugin.

## Yople packaging

Root `plugin.json` and `mcp.json` are the portable manifests. `static/SKILL.md`
is the one authored skill; `skills/yople/SKILL.md` is its checked-in generated
copy so importing the Git repository works without a build or symlinks.
After editing the source, run:

```sh
python3 -B scripts/agent_plugin.py --sync-skill
python3 -B scripts/agent_plugin.py --check
```

Builds check this equality and fail on drift. They never silently edit source
files. The existing legacy skill ZIP and new plugin ZIP use identical skill
bytes. The plugin has one keyless hosted MCP server, no hooks and no executable
runtime. Its `catalog-snapshot.json` is a Yople packaging receipt, not an Agent
Plugins configuration file or a copy of the catalog. A client still needs to
support the portable format and permit the connector; a valid manifest alone
does not prove installation or a successful tool call.

`scripts/agent_plugin.py` uses the standard library to enforce the exact Yople
manifest, file and transport contract and check pinned schema hashes. Tests
also validate the manifests with `jsonschema.Draft202012Validator` against
these local official schemas. No JSON Schema reference is loaded over the
network during build or validation.
