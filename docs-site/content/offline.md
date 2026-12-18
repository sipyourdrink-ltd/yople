# Work offline

Download [yople.zip](https://yople.org/yople.zip) and [SHA256SUMS](https://yople.org/SHA256SUMS) together. Before opening the archive, follow the [checksum instructions](verification.md). Extract it and open `Yople/index.html` to browse workflows locally.

Run these commands from inside the extracted **Yople** directory with Python 3.12. The checks use the Python standard library.

```sh
python -B verify.py
python -B check_examples.py answers/controls.json
```

The first command checks the indexed files. The second compares eleven synthetic discrepancies with their corrected examples. Neither check evaluates real work.

## Choose your files

| Location | Purpose |
| --- | --- |
| `library.json` | All six public record types with canonical links and file digests |
| `departments.json` | Entry point for finding scenarios by department |
| `graphs/` | Plans with dependencies and review boundaries |
| `organizations.json` | Company definitions and handoff examples |
| `answers/` | Public practice keys and paired controls |

Keep the archive intact for the planner. You can also copy one Markdown record into a project with its source link and notices. See [source and license](https://yople.org/attribution).

## Optional local MCP

The adapter uses standard input and output. To install its dependencies, use a connected machine first or supply an offline package mirror. These commands use a POSIX shell.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -B verify.py --mcp
python -B catalog_mcp.py
```

The last command starts the server. In an MCP client, choose stdio, set the command to the absolute path of the environment's Python interpreter and use two arguments, `-B` and the absolute path to `catalog_mcp.py`. The adapter reads the local catalog. The AI client may still use its own network connection.

Try [composing a team](compose.md) or [checking the next task](readiness.md).
