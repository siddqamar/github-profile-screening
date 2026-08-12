# GitHub Profile Screening CLI

`gh-profile-screen` is the automation-first TypeScript interface for the GitHub Profile Screening project.
It accepts GitHub handles and profile URLs, fetches public profile and repository data, applies the existing project score, and emits deterministic machine-readable results.

The CLI is designed for agent runtimes such as Hermes Agent and OpenClaw, CI jobs, shell pipelines, and direct human use.

## Install

```console
npm install --global github-profile-screening
```

You can also run the package without a global installation by using `npx github-profile-screening`.

## Usage

```console
gh-profile-screen screen torvalds sindresorhus
gh-profile-screen screen --input candidates.txt --format jsonl
type candidates.txt | gh-profile-screen screen --format csv
gh-profile-screen screen torvalds --max-repos 200 --format table
```

JSON is the default output format.
Progress and diagnostics are written to stderr so stdout remains safe to parse or redirect.
The CLI reads authentication from `GITHUB_TOKEN`, then `GH_TOKEN`, and also supports `--token` when necessary.

Run `gh-profile-screen --help` for every option and the exit-code summary.

See [Automation](docs/automation.md) for the output and exit-code contract.
See [Architecture](docs/architecture.md) for module boundaries and execution flow.
See [Publishing](docs/publishing.md) for npm release preparation.

## Development

```console
npm install
npm run check
npm test
npm run build
```

Node.js 22 or newer is required.

## License

MIT
