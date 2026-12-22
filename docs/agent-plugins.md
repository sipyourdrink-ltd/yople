# Yople agent plugin

The Yople 1.10.0 plugin packages a small skill and one read-only connection to `https://yople.org/mcp`. It helps an assistant find a workflow, inspect its sources and graph, and offer a canonical link or copyable material. It neither executes workflows nor creates another catalog service. Start with the [installation guide](https://docs.yople.org/agents/).

## Package and versions

Download [yople-agent-plugin.zip](https://yople.org/yople-agent-plugin.zip) with [SHA256SUMS](https://yople.org/SHA256SUMS). Compare its digest before extracting into a new folder. The archive has `plugin.json`, `mcp.json` and `skills/yople/SKILL.md` at its root. The portable MCP declaration is `type: streamable-http`, `url: https://yople.org/mcp`, without credentials or fixed headers. There are no hooks or automatic workflow launches.

| Identifier | Value or source | What it identifies |
| --- | --- | --- |
| Product / plugin version | `1.10.0` | This product and plugin release |
| Agent Plugins format | `1.0.0` in both manifest schema URLs | Package structure, not catalog contents |
| API contract | `1.1.0` in [API OpenAPI](https://api.yople.org/openapi.json) | Public API contract |
| Hosted MCP server | `1.2.0` in discovery / `serverInfo` | Server implementation version |
| MCP protocol | Negotiated by the client | Wire protocol; not product version |
| Catalog snapshot | `library.json.snapshot` | Public record set |
| Record digest | Each catalog record's `sha256` | Original JSON bytes for that record |
| Artifact digest / commit | `SHA256SUMS` / release metadata | Exact downloaded bytes / source revision |

These identifiers have separate lifecycles. Compare the catalog snapshot and exact record digest across the [site library](https://yople.org/library.json), [API health](https://api.yople.org/v1/health), MCP results and extracted `yople.zip`. A record response without a snapshot can still be compared by kind, ID and digest; do not invent a missing field. Hash the original JSON bytes, not a reformatted API envelope. The [verification guide](https://docs.yople.org/verification/) explains this distinction.

The root schemas are [plugin.schema.json](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) and [mcp.schema.json](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json). The [Agent Plugins specification](https://agent-plugins.org/specification) and [Agent Skills format](https://agentskills.io/specification) define the portable package. Native `.claude-plugin` or `.codex-plugin` formats are client-specific; renaming their files does not convert their fields to this format.

## Install and remove through a client

Use an existing client and its normal permissions. Downloading the package does not create a subscription or grant tool access.

### Local installation

Extract the archive into a fresh folder named `yople-agent-plugin` and inspect its contents. In [VS Code](https://code.visualstudio.com/docs/agent-customization/agent-plugins), run **Chat: Install Plugin from Source**, select that folder, and inspect the skill and MCP server in the same agent harness. Use its **Uninstall** action afterward and confirm the entry is gone.

If you already use [Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing), run these commands from the folder containing the extracted plugin. Use the installed name reported by the list command if it differs. Do not install a duplicate over an existing Yople connection.

```sh
copilot plugin install ./yople-agent-plugin
copilot plugin list
# After the explicit read-only verification below:
copilot plugin uninstall yople
copilot plugin list
```

[Codex and ChatGPT desktop](https://developers.openai.com/plugins/build/plugins) also document local/repository marketplace installation. Follow that client's current setup; a marketplace entry alone is not an installed, enabled or successfully called plugin. Preserve shared marketplaces when removing a test installation.

### Cloud installation

[Perplexity Computer](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin) supports **Plugins → Add custom → Upload plugin or skill** for the ZIP. Verify that both the skill and hosted connector appear, then connect explicitly. A plan with Computer and applicable organization permission are required. Upload success can hide a skipped connector. **Uninstall** disables the plugin; **Delete** removes the custom bundle and can remove its otherwise unused custom connector.

[ChatGPT's custom MCP setup](https://developers.openai.com/plugins/deploy/connect-chatgpt) uses **Plugins → + → Add custom MCP server**, the Yople URL and no authentication. Inspect discovered tools after the normal warning and connection steps. This path connects a server; it does not by itself prove that the complete Yople skill package is installed. Remove only the test connection through the client's plugin interface.

[Claude's native connector path](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) likewise connects MCP separately from the [standalone skill](https://yople.org/yople-skill.zip). In Claude Code, use `claude mcp add --transport http yople https://yople.org/mcp`; remove that connection with `claude mcp remove yople`. A plugin or skill removal may leave the connector connected; check its connection settings separately.

## Documented compatibility

Checked 14 December 2026 against the [official compatible-client list](https://agent-plugins.org/compatible-clients). All fourteen entries below document Agent Skills and Streamable HTTP; the client link leads to its official setup documentation. A product-family listing does not establish every local, cloud or account configuration. **Unknown** means no Yople receipt is recorded here; it is neither a failure count nor a compatibility claim.

| Client | Offline stdio documented | Account entitlement | Install → tools/call → uninstall evidence |
| --- | --- | --- | --- |
| [VS Code](https://code.visualstudio.com/docs/agent-customization/agent-plugins) | Yes | Unknown | Unknown |
| [Cursor](https://cursor.com/docs/plugins) | Yes | Unknown | Unknown |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/plugins) | Yes | Unknown | Unknown |
| [ChatGPT and Codex](https://developers.openai.com/plugins) | Local surfaces | Codex CLI: observed in the test session; ChatGPT web: Unknown | [Codex CLI 0.177.1 with Yople 1.3.1: installed, called, removed](client-receipts/codex-20261215.md). ChatGPT web: Unknown. |
| [Kiro](https://kiro.dev/docs/powers/) | Yes | Unknown | Unknown |
| [Hermes Agent](https://hermesagent.com/docs/developer-guide/plugins) | Yes | Unknown | Unknown |
| [OpenClaw](https://docs.openclaw.ai/plugins/bundles) | Yes | Unknown | Unknown |
| [Grok Bot](https://docs.grok.com/grok-bot/skills-routines-and-automations) | Yes | Unknown | Unknown |
| [NanoClaw](https://github.com/nanocoai/nanoclaw/blob/main/docs/templates.md) | Yes | Unknown | Unknown |
| [OpenHands](https://docs.openhands.dev/overview/agent-plugins) | Yes | Unknown | Unknown |
| [Perplexity Computer](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin) | Not listed | Unknown | Unknown |
| [Google Antigravity](https://antigravity.google/docs/plugins/) | Yes | Unknown | Unknown |
| [Devin](https://docs.devin.ai/cli/extensibility/plugins/overview) | Yes | Unknown | Unknown |
| [Command Code](https://commandcode.ai/docs/plugins) | Yes | Unknown | Unknown |

### Other native and personal-agent surfaces

Keep these separate from the portable list. General support for plugins or connectors does not establish that this exact package installs or that a Yople tool runs.

| Surface | Documented capability / access condition | Actual entitlement | Yople installation / call / removal |
| --- | --- | --- | --- |
| [Claude / Claude Code](https://support.claude.com/en/articles/13837440-use-plugins-in-claude) | Native plugins and remote connectors; organization policy applies. Portable Agent Plugins 1.0 support is not established by this list. | Unknown | Unknown |
| [Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) | Account plugins, skills and connectors; Pro/Max/Ultra/Team, supported billing country and Team enablement; Enterprise private beta. Israel is listed, but physical location does not prove billing eligibility. | Unknown | Unknown |
| Other personal agents or client variants | Verify the exact product, transport and official installation route before use. No inherited compatibility from a similar client. | Unknown | Unknown |

Duet shares existing plan usage; plugin support does not guarantee remaining quota or a successful call. Do not change models, enable usage credits, turn on organization access or activate background routines to obtain a test result. A client limitation leaves the explicit fallback below available.

## Verification record

A clean check records client/version, exact package digest, install result, discovered skill/tools, actual call names, returned IDs and snapshots/digests, and removal readback. Keep private account identifiers, local paths, credentials and conversations out of public receipts. The [Codex CLI receipt](client-receipts/codex-20261215.md) covers the released 1.3.1 package and two tool names. Other native-client observations remain Unknown.

| Available tool | Synthetic example | Native-client successful-call receipt |
| --- | --- | --- |
| `search_library` | `{"kind":"graph","query":"harvest","limit":3}` | [Codex CLI 0.177.1 / Yople 1.3.1](client-receipts/codex-20261215.md) |
| `get_record` | `{"kind":"graph","id":"harvest-network"}` | [Codex CLI 0.177.1 / Yople 1.3.1](client-receipts/codex-20261215.md), including missing-ID error and recovery |
| `search_workflows` | `{"query":"news","limit":1}` | Unknown |
| `get_workflow` | `{"id":"seed-to-news-draft"}` | Unknown |
| `export_record` | `{"kind":"graph","id":"harvest-network","format":"json"}` | Unknown |

Advertising tools does not prove successful calls. Initialization, `tools/list`, HTTP health and a successful `tools/call` are distinct evidence. To verify the main journey, explicitly request a search, read the returned record and its graph/sources, then open or copy its canonical link. Preserve exact returned IDs and case. Inspect the inputs, parallel groups and human review stops without running the workflow. Record only the calls observed. The additive `export_record` tool provides JSON, YAML and Markdown; installation proof for an older client session does not establish that this new tool was called.

## Fallback and removal boundaries

If installation, permission or quota prevents a call, record the refusal and use [public API GET requests](https://docs.yople.org/api/) or a [public JSON graph](https://yople.org/graphs/harvest-network.json). For offline use, download [yople.zip](https://yople.org/yople.zip) and follow the [existing stdio setup](https://docs.yople.org/offline/#optional-local-mcp). A skill can also work from an attached public record. These paths reuse the same catalog; they do not create a proxy or bypass a client restriction.

The portable plugin does not silently launch stdio when the hosted connection fails. Remove only the installation and connector you created for the test; preserve shared services and other plugins. Keep public keywords and catalog IDs in queries. Read [privacy](https://yople.org/privacy) before sending any conversation context through an assistant provider.
