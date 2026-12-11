# scagent

Single-cell RNA-seq analysis for the agent you already use: Claude Code, Codex, OpenCode, or any
other MCP client. scagent is an MCP server. Your agent decides what to do and explains it; scagent
runs each step as a versioned, deterministic capability and keeps a durable record of the analysis.

Every analysis is kept beside its data, in a `scagent/` folder next to the dataset: the events,
the state, the graph of dataset versions, and every artifact and figure. Any conversation, in any
client, can list it and pick it up where the last one stopped.

## Get started

scagent runs inside your agent: you add it once, and the agent starts it whenever it needs it.
There is nothing to install by hand. You need [uv](https://docs.astral.sh/uv/), and
[Pixi](https://pixi.sh) to build the scientific environments. scagent runs on Linux (x86-64 or ARM)
and macOS 14+ on Apple silicon.

**1. Add scagent to your agent.**

```bash
# Claude Code
claude mcp add --scope user scagent -- uvx sc-agent mcp

# Codex
codex mcp add scagent -- uvx sc-agent mcp
```

OpenCode, in `opencode.json`:

```json
{
  "mcp": {
    "scagent": {
      "type": "local",
      "command": ["uvx", "sc-agent", "mcp"]
    }
  }
}
```

Claude Code can also install it as a plugin, which adds a `/scagent:setup` command:

```text
/plugin install scagent --marketplace sail-mskcc/scagent
```

Codex asks you to approve each scagent call; to allow them all, add
`default_tools_approval_mode = "approve"` under `[mcp_servers.scagent]` in `~/.codex/config.toml`.
Desktop apps that do not read your shell's `PATH` need the full path to `uvx` (see `which uvx`).

**2. Set up the machine once.**

```bash
uvx sc-agent setup
```

This builds the scientific environments the machine can run (RAPIDS single-cell, scVI and
CellBender where CUDA is available, the same steps on CPU otherwise) and checks each one. They take
several GB in `~/.scagent/envs`; `--envs-dir` puts them elsewhere and `--dry-run` shows the plan
first. If your group keeps a scagent site file on a shared cluster, `--site <site file>` uses its
already-built environments and reference models instead, so nothing is built. Until setup has run,
scagent still starts and tells your agent what is missing.

**3. Ask for an analysis of your data.**

Start your agent anywhere and point it at a dataset. The analysis is kept in a `scagent/` folder
beside that dataset; if the data folder is read-only, it goes in `~/.scagent/analyses` instead.
Ask about earlier work and the agent lists every analysis scagent knows about and reopens one.

On PyPI the package is called `sc-agent`; the command and everything else is `scagent`. The
version comes from the command you gave your agent: `uvx sc-agent mcp` keeps the version `uvx`
first fetched, `uvx sc-agent@latest mcp` checks for a newer release each time the agent starts it,
and `uvx sc-agent@0.2.0 mcp` pins one release for a reproducible analysis. If you also want the
`scagent` command in a terminal (to list analyses, for example), `uv tool install sc-agent` or
`pip install sc-agent` puts it on your `PATH`.

## What your agent gets

- **Tools** for every analysis step (QC, normalization, PCA, clustering, scVI, CellBender,
  doublets, CellTypist and SCimilarity annotation, figures, notebooks), plus tools to start, list
  and reopen analyses and to switch between dataset versions.
- **Skills**: the scientific guidance for each step, served through the MCP skills extension, as
  `skill://` resources, and through a `read_skill` tool, so every client can read them.
- **Long steps as tasks.** A step still running after a few seconds becomes an MCP task for clients
  that support tasks (Claude Code does); other clients get an id to follow with `get_execution`.
- **How each output was made.** `trace_lineage` lists every step from the source data to a figure,
  table or dataset, with its settings, versions and the QC reviews and decisions along the way,
  for explaining a result or writing methods.
- **Floors.** A few consequential steps check recorded evidence first, for example CellBender
  needs a validated raw droplet matrix, and refuse with the fix when it is missing.

## Files on your machine

| Where | What |
|---|---|
| `scagent/` beside each dataset | its analyses: events, state, versions, artifacts, figures |
| `~/.scagent/analyses.json` | where each analysis is, so earlier work can be found from anywhere |
| `~/.scagent/analyses/` | analyses of data in read-only folders |
| `~/.scagent/config.toml` | which environments `scagent setup` built, and machine settings |
| `~/.scagent/.env` | optional secrets: `TAVILY_API_KEY` enables web research |
| `~/.scagent/envs/` | the compute environments (or the `--envs-dir` you chose) |

`SCAGENT_HOME` moves `~/.scagent`. `scagent serve` runs the same server over HTTP at
`http://127.0.0.1:8765/mcp`.

## Development

```bash
git clone git@github.com:sail-mskcc/scagent.git && cd scagent
uv sync --all-extras
.venv/bin/scagent setup
.venv/bin/python -m pytest
```

Skills live in `skills/`, one folder each with `SKILL.md`, `capability.yaml`, and scripts. The core
in `src/scagent` names no skill; see `AGENTS.md` for the rules and checks.
