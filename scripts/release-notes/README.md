# Release notes pipeline (Agent SDK, suggest mode)

Turns the commits since the last tag into a new `docs/CHANGELOG.md` section. It never commits or pushes:
the working-tree diff is the suggestion, reviewed and applied by a human.

```bash
uv run scripts/release-notes/generate_release_notes.py --version v0.2.0   # since the latest tag
uv run scripts/release-notes/generate_release_notes.py --since v0.1.0 --json-out notes.json
git diff docs/CHANGELOG.md                                                  # review
git add -N docs/CHANGELOG.md && git diff > release.patch                    # share as a patch
```

| Rubric item | How it's met |
|---|---|
| Schema validation | The SDK passes `schema.json` as `output_format` (the CLI's `--json-schema`), then the script validates again with `jsonschema` (`validate_against_schema`). It also checks commit coverage: every commit in the range is in an item or in `skipped_commits`, with no unknown or duplicate hashes. |
| Manual apply | Only `docs/CHANGELOG.md` changes. `git diff > release.patch` applies with `git apply` in another worktree (tested on `v0.1.0..HEAD`: 25 commits). |
| `--max-turns` capped | `MAX_TURNS = 8` (`max_turns` in `ClaudeAgentOptions`). Tools are read-only: `Bash(git log:*)`, `Bash(git show:*)`; Edit and Write are disallowed. |
| Secrets | Locally: a `claude auth login` session. CI (`.github/workflows/release-notes.yml`): `ANTHROPIC_API_KEY` from GitHub Secrets only. Nothing in the script, YAML or `.env`. |

Exit codes: `0` ok, `1` Claude failed, `2` schema invalid, `3` coverage failed, `4` no commits since the tag.

CI: run the **release-notes** workflow (Actions → release-notes → Run workflow) with a version. It uploads
`release.patch` and `release-notes.json` as an artifact and shows the diff in the job summary.
