# Automation Contract

JSON is the default format because it is deterministic and easy for agents and workflow runners to parse.
The command never mixes logs or progress messages into stdout.

## Input channels

The `screen` command accepts handles and GitHub profile URLs as positional arguments.
The `--input` option reads newline-separated or comma-separated values from a UTF-8 file.
When no positional arguments or input file are supplied, redirected stdin is read automatically.

## Output formats

- `json` emits one versioned result envelope.
- `jsonl` emits one profile or error record per line followed by a summary record.
- `csv` emits one flat row per successful profile.
- `table` emits a compact human-readable summary.

All progress, warnings, and diagnostics are written to stderr.

## Exit codes

- `0` means every requested profile succeeded.
- `1` means a fatal CLI, configuration, input, or unexpected failure occurred.
- `2` means valid output was emitted but one or more requested profiles failed.
- `130` means the operation was cancelled with an interrupt signal.

Automation should consume stdout even when the process exits with code `2` because successful partial results remain valid.
The versioned JSON envelope conforms to `schemas/screening-result.schema.json`, which is also exported by the npm package as `github-profile-screening/schema`.

## Authentication

The CLI reads `GITHUB_TOKEN` first and `GH_TOKEN` second.
Passing `--token` is supported but environment variables are safer because process arguments may be visible to other local users.
GitHub Enterprise users can set `GITHUB_API_URL` or pass `--api-url` with an HTTPS API root.

## Agent example

```console
gh-profile-screen screen --input candidates.txt --format json > screening-result.json
```

An agent should parse the JSON envelope, inspect `summary.failed`, and use the `errors` array for retries or explanations.
For streaming workflows, `jsonl` emits completed profile records first, error records next, and one final summary record.
