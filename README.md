# scagent

Single-cell RNA-seq analysis for the agent you already use (Claude Code, Codex, OpenCode or any
MCP client). Your agent decides and explains; scagent runs each step as tested, versioned code and
keeps a record of the analysis in a `scagent/` folder beside your data.

## Get started

You need [uv](https://docs.astral.sh/uv/) and [Pixi](https://pixi.sh), on Linux or macOS 14+
(Apple silicon).

**1. Add it to your agent.**

```bash
claude mcp add --scope user scagent -- uvx sc-agent mcp   # Claude Code
codex mcp add scagent -- uvx sc-agent mcp                 # Codex
```

OpenCode, in `opencode.json`:

```json
{ "mcp": { "scagent": { "type": "local", "command": ["uvx", "sc-agent", "mcp"] } } }
```

In Claude Code you can instead run `/plugin install scagent --marketplace sail-mskcc/scagent`. To
stop Codex asking before each call, set `default_tools_approval_mode = "approve"` under
`[mcp_servers.scagent]` in `~/.codex/config.toml`.

**2. Set up the machine once.**

```bash
uvx sc-agent setup
```

This builds the scientific environments (GPU where CUDA is available, CPU otherwise) in
`~/.scagent/envs`. Use `--dry-run` to see the plan, or `--site <file>` to use a group's shared
environments.

**3. Ask your agent to analyse a dataset.** Earlier analyses can be listed and reopened from any
conversation.

The package is `sc-agent` on PyPI; the command is `scagent`. Use `uvx sc-agent@latest mcp` to
always get the newest release, or `uvx sc-agent@0.3.1 mcp` to pin one.

## What your agent gets

- Tools for each step: QC, normalization, PCA, clustering, scVI, CellBender, doublets,
  CellTypist and SCimilarity annotation, figures and notebooks.
- Scientific guidance for each step, as MCP skills or through `read_skill`.
- `trace_lineage`, which shows how any figure, table or dataset was made, for explaining results
  or writing methods.
- Checks before consequential steps, which refuse with the fix when evidence is missing.
- Long steps that run in the background.

## Files

Analyses live in `scagent/` beside each dataset, or in `~/.scagent/analyses/` when the data
folder is read-only. `~/.scagent` also holds the environments, `config.toml`, the analysis index,
and an optional `.env` (`TAVILY_API_KEY` enables web research). Set `SCAGENT_HOME` to move it.

## Development

```bash
git clone git@github.com:sail-mskcc/scagent.git && cd scagent
uv sync --all-extras
.venv/bin/scagent setup
.venv/bin/python -m pytest
```

Each skill is a folder in `skills/`. See `AGENTS.md` for the rules and checks.
