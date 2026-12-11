---
name: write-methods
description: Structure, draft, revise and edit the Methods section of a bioinformatics or computational biology manuscript. This skill uses writing rules and examples from published methods sections and a fixed six-step workflow. Use this when the user wants to write up an analysis, pipeline, model or protocol for a paper, or check and tighten an existing methods draft.
---

# Methods editor

## Skill files

Every path in this skill is relative to the skill folder, the folder that contains this `SKILL.md`. These files are always there:

- `<skill folder>/rules.md`: the writing rules. Steps 1 to 5 depend on them.
- `<skill folder>/examples.md`: examples from published papers, by rule ID.
- `<skill folder>/scripts/scagent_lineage.py`: the lineage script.

If you cannot open `rules.md` at all, the path is wrong .Look for it. I you still cannot find it, do not write a methods section without the rules.
.+

## Workflow

Work through the following six steps in order to create a methods section from scratch. 

1. **Structure.** Draft the headins: First comes data generation, then computation in the same order as the pipeline, next downstream analyses in the order of the results. A subsection answers one question a reader would look up.
2. **Facts.** Under each heading, collect notes. Inlucde inputs, tools with versions and citations, parameters, thresholds, n samples, tests, reagents and instruments. If something is missing that a rule asks for, add [TODO: what is missing] in place. Never guess.
3. **Draft.** Turn the notes into text. Start by stating the goal of each section, reference previous steps, justify choices, end paragraphs with the outputs. New method descriptpions go from an overview to model to algorithm to specific configurations.
4. **Edit.** Read the draft. Check the voice, abbreviations, vague quantifiers and notation; cite published protocols and avoid rewriting sections.
5. **Verify.** Recheck every number against its source and check that parts add up to totals. If the manuscript or results sections are provided, make sure that every figure panel has a method, and every number matches the results.
6. **Save.** Write the final methods section to a file, user provided, else `methods.md` in the working directory. Finish by stating the path.

## Query Rules

Rule descriptions in `<skill folder>/rules.md`:

```
grep '| structure |' <skill folder>/rules.md    # also: facts, draft, edit, verify
```

For examples for rules from published papers check `<skill folder>/examples.md` by rule ID:

```
grep '^F12 ' <skill folder>/examples.md
grep -E '^(F12|F13) ' <skill folder>/examples.md
```

## General instructions

* To revise an existing draft, run the same steps, but emphasize if rules are violated as the output.
* Write only what the sources show: code, logs, notes, or what the user told you. If you make comparison with an alternative, make sure some source says it.

## Optional: scagent lineage

[scagent](https://github.com/hussenmi/scagent-sdk) is an agentic workflow for standardised, reproducible single-cell and spatial analysis. If a figure or dataset you describe was made with scagent, trace it back to the raw data with `<skill folder>/scripts/scagent_lineage.py`. The output lists every step, its inputs, outputs and parameters, and the package versions. Important: The lineage steps are facts to fill in, not an outline. Several steps usually belong under one heading. Do not name scagent tools, skills or IDs in the text.

Pass a file path or one or more execution IDs:

```
# by file: the session is found from the path
python3 <skill folder>/scripts/scagent_lineage.py <path/to/figure.png>

# by execution ID: give the session folder
python3 <skill folder>/scripts/scagent_lineage.py f1e7b25b 99fbd475 --session <path/to/session>
```

