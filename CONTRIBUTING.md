# Contributing

Thanks for helping improve ai-agent-builder.

## Before you open a PR

- **Open an issue first** for anything non-trivial: a new skill, a behaviour change, a fix that touches multiple files. This keeps discussions separate from diffs and avoids duplicate work.
- For typo fixes and one-line clarifications, a PR without an issue is fine.

## Skill changes

Every skill PR must:

1. Run the validator and paste the output in the PR description:
   ```bash
   python3 skills/skill-creator/scripts/validate_skill.py skills/your-skill/
   ```
2. Explain *why* the guidance changed — "it was wrong in practice" is enough; link the issue or the test run that showed it.
3. Keep the SKILL.md under 500 lines. Move detail to `references/` if needed.
4. Bump the patch version in `.claude-plugin/plugin.json`.

## New skills

A new skill is worth adding if:
- It covers a distinct job that the existing five don't cover.
- The description clearly says "Use when X" with a concrete, non-overlapping trigger.
- You've tested it fires correctly in Claude Code on at least 3 prompts.

A skill that is a subset of an existing one is a PR against that skill, not a new file.

## Validator script changes

Add a test case to `_selftest()` for every new check you add. The selftest must pass:

```bash
python3 skills/skill-creator/scripts/validate_skill.py --selftest
```

## Commit style

One logical change per commit. Message format:

```
skill-creator: fix block-scalar description parsing

The validator misread multi-line `description: >` frontmatter as just ">".
Switched to a line-by-line parser that accumulates block values.
```

## Code style

Python in `scripts/` targets 3.8+. No dependencies beyond stdlib. No type stubs required, but type hints on public functions are welcome.
