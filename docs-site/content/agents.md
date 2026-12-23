# Use Claude or another assistant

## Start without installation

**We recommend Claude.** You can also use another assistant with web access.

Open [Yople](https://yople.org/), choose **Quick start → Agent prompt** and select **Copy prompt**. Paste it into a conversation with an assistant that can fetch public web pages. A record page supplies its exact JSON address in the prompt.

Try this narrow task first.

```text
Read https://yople.org/graphs/harvest-network.json.
Identify the two parallel draft tasks and list the inputs each needs.
Name the first reviewer and the checks they perform.
Cite the graph and take no external action.
```

If web access is unavailable, attach the single public JSON record from the [offline archive](offline.md).

## Portable agent plugin

The [Yople agent plugin](https://yople.org/yople-agent-plugin.zip) combines a small workflow-finding skill with the existing read-only MCP connection. The 1.10.0 package follows [Agent Plugins 1.0](https://agent-plugins.org/specification): `plugin.json`, `mcp.json` and `skills/yople/SKILL.md` are at the archive root. It finds reference material, reads sources and review boundaries, then offers a link or something to copy. It does not execute workflows.

1. Download the plugin and [SHA256SUMS](https://yople.org/SHA256SUMS). Follow the [checksum instructions](verification.md), using the line for `yople-agent-plugin.zip`. Extract it into a new folder and review its skill and manifests.
2. In VS Code, use **Chat: Install Plugin from Source** and select that folder. Use the same agent harness to verify it. If you already use Copilot CLI, its equivalent is `copilot plugin install ./yople-agent-plugin` from the parent of the extracted folder. Existing client access and organization policy still apply.
3. Ask: **Find the Harvest Network graph, read its sources, explain the parallel steps and first human review, then give me its canonical link. Do not execute it.** Inspect the tool activity and open the returned record.

To remove the test installation, use **Plugins → Yople → Uninstall** in VS Code, or `copilot plugin uninstall yople` in Copilot CLI. Confirm it is absent from the installed list. Keep unrelated plugins and shared marketplaces.

For a cloud client that supports the full package, [Perplexity Computer](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin) accepts it through **Plugins → Add custom → Upload plugin or skill**. Inspect both the skill and connector after upload, then connect explicitly: an accepted ZIP can still have an unavailable connector. A plan with Computer and applicable workspace permission are required. **Uninstall** disables the plugin; **Delete** also removes the custom bundle and may remove its connector.

See the [client compatibility and verification matrix](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/agent-plugins.md) for official setup links, version boundaries and recorded evidence. Documented support does not prove installation or a successful tool call in your account.

## Connect Claude

In Claude, open **Plugins** (or **Customize → Connectors** in the earlier layout) and add a custom web connector named **Yople**. Use the address below and select no sign-in. Availability depends on your plan and workspace settings. See [Claude’s connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). This connects MCP; it does not install the portable plugin or its skill.

```text
https://yople.org/mcp
```

For local setup, we recommend Claude Code. Run this command in the project where you want the connector available.

```sh
claude mcp add --transport http yople https://yople.org/mcp
```

Remove this project connection with `claude mcp remove yople` when it is no longer needed. In Claude's web interface, remove the custom connector separately; removing a skill or plugin need not disconnect it.

The optional [standalone Yople Skill](https://yople.org/yople-skill.zip) contains [plain instructions](https://yople.org/SKILL.md) and works with public files. Installing the skill alone does not configure a connector. Claude's native plugin format is distinct from Agent Plugins 1.0; use its documented connector/skill path unless your client confirms portable-package support. Yople is independent of Anthropic.

For ChatGPT, the [official custom MCP path](https://developers.openai.com/plugins/deploy/connect-chatgpt) is **Plugins → + → Add custom MCP server**. Enter `https://yople.org/mcp`, select no authentication, review the connection warning and create the plugin. Inspect its discovered tools. This verifies the MCP connection only; a complete Yople package also needs its skill. Account and workspace policies apply.

## Find a graph with MCP

Use a Streamable HTTP client. The hosted MCP endpoint accepts JSON-RPC over POST. A browser GET receives 405. For a browsable service, open the [public API](https://api.yople.org/).

| Tool | Example arguments |
| --- | --- |
| `search_library` | `{"kind":"graph","query":"harvest","limit":3}` |
| `get_record` | `{"kind":"graph","id":"harvest-network"}` |
| `search_workflows` | `{"query":"news","limit":1}` |
| `get_workflow` | `{"id":"seed-to-news-draft"}` |
| `export_record` | `{"kind":"graph","id":"harvest-network","format":"yaml"}` |

These are the available tool contracts. Installation, `tools/list` and a health check are separate from a successful `tools/call`. The [verification matrix](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/agent-plugins.md#verification-record) records actual client observations. `export_record` returns the same [portable representation](formats.md) as Download and the REST API; formats are `json`, `yaml` and `md`.

Use a [singular kind](records.md) in the library tools. Search the library for up to ten results or the workflow subset for up to three. Follow the ID from the result. For a company or enterprise, request the same ID with kind `graph` to see the schedule.

## If the client cannot connect

Use the [public API](api.md) or [public JSON record](https://yople.org/graphs/harvest-network.json) directly, or open the record in Yople and copy it. If network access is unavailable, use the [offline archive and optional stdio adapter](offline.md#optional-local-mcp). The portable plugin does not silently start a local server or create a proxy. A client refusal, missing entitlement or usage limit remains a client limitation; the reference files remain usable.

Compare the catalog `snapshot` and the selected record's `sha256` across the [public library](https://yople.org/library.json), API, MCP result and extracted ZIP. Use the record digest when an individual MCP result has no snapshot. Protocol, API, product and plugin versions identify different things and need not match. See [download verification](verification.md).

Keep names, files, credentials and internal project state out of queries. Only send public terms and catalog IDs. An assistant can share conversation content with its provider even when using a local connector. See [Yople privacy](https://yople.org/privacy).
