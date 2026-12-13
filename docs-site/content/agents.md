# Use Claude or another assistant

## Start without installation

Open [Yople](https://yople.org/), choose **Quick start → Agent prompt** and select **Copy prompt**. Paste it into a conversation with an assistant that can fetch public web pages. A record page supplies its exact JSON address in the prompt.

Try this narrow task first.

```text
Read https://yople.org/graphs/harvest-network.json.
Identify the two parallel draft tasks and list the inputs each needs.
Name the first reviewer and the checks they perform.
Cite the graph and take no external action.
```

If web access is unavailable, attach the single public JSON record from the [offline archive](offline.md).

## Connect Claude

In Claude, open **Customize → Connectors** and add a custom web connector named **Yople**. Use the address below and select no sign-in. Availability depends on your plan and workspace settings. See [Claude’s connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

```text
https://yople.org/mcp
```

For Claude Code, run this command in the project where you want the connector available.

```sh
claude mcp add --transport http yople https://yople.org/mcp
```

The optional [Yople Skill](https://yople.org/yople-skill.zip) contains [plain instructions](https://yople.org/SKILL.md) for selecting records, checking evidence and stopping at a review. It can also work from public files. Installing the Skill does not configure a connector. Yople is independent of Anthropic.

## Find a graph with MCP

Use a Streamable HTTP client. The hosted MCP endpoint accepts JSON-RPC over POST. A browser GET receives 405. For a browsable service, open the [public API](https://api.yople.org/).

| Tool | Example arguments |
| --- | --- |
| `search_library` | `{"kind":"graph","query":"harvest","limit":3}` |
| `get_record` | `{"kind":"graph","id":"harvest-network"}` |
| `search_workflows` | `{"query":"news","limit":1}` |
| `get_workflow` | `{"id":"seed-to-news-draft"}` |

Use a [singular kind](records.md) in the two library tools. Search the library for up to ten results or the workflow subset for up to three. Follow the ID from the result. For a company or enterprise, request the same ID with kind `graph` to see the schedule.

Keep names, files, credentials and internal project state out of queries. Only send public terms and catalog IDs. An assistant can share conversation content with its provider even when using a local connector. See [Yople privacy](https://yople.org/privacy).
