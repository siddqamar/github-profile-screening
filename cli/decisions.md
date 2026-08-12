# CLI Decisions

This log records architecture and product decisions for the TypeScript CLI.
Each entry states the decision, its reason, and any execution-flow impact.

## D001: Isolated npm package

Decision: Place the CLI in `cli/` with its own package metadata, TypeScript configuration, ignore rules, documentation, tests, and build output.
Reason: The existing root remains a Python application while the CLI can be developed, tested, versioned, and published independently.
Flow impact: npm commands execute from `cli/`, and the CLI does not load Python modules at runtime.

## D002: Package and executable names

Decision: Use `github-profile-screening` as the npm package name and `gh-profile-screen` as the executable name.
Reason: The package remains discoverable by the project name while the executable is concise for repeated automation use.
Flow impact: npm links `gh-profile-screen` to `dist/cli.js` through the `bin` package field.

## D003: TypeScript port instead of a Python subprocess

Decision: Port the reusable backend behavior to TypeScript and leave the Streamlit application unchanged.
Reason: An npm-installed CLI should not require a Python runtime, virtual environment, or cross-process data protocol.
Flow impact: `runCli` calls TypeScript domain and GitHub modules directly.

## D004: Automation-safe streams and formats

Decision: Default stdout to JSON, support JSON Lines, CSV, and table formats, and reserve stderr for progress and diagnostics.
Reason: Agent runtimes and CI tools require deterministic parseable stdout.
Flow impact: `runCli` passes the result envelope to `serializeResult`, writes only that value to stdout, and sends operational messages to stderr.

## D005: Compatibility plus transport improvements

Decision: Preserve the current score formula and profile fields while adding complete repository pagination, bounded concurrency, cancellation, timeouts, robust retries, and structured failures.
Reason: Existing users keep comparable results while automation receives production-grade failure behavior.
Flow impact: `fetchUserProfile` calls every required repository page before `analyzeRepositories`, and `screenProfiles` collects per-profile failures without cancelling unrelated work.

## D006: Zero runtime dependencies

Decision: Use stable Node.js built-ins for argument parsing, HTTP, cancellation, filesystem access, and tests.
Reason: The CLI needs a small installation footprint and a minimal runtime supply-chain surface.
Flow impact: `parseArgs`, `fetch`, `AbortController`, and `node:test` provide infrastructure while TypeScript remains a development dependency.

## D007: Supported runtime

Decision: Support Node.js 22 and newer using ESM output.
Reason: Node.js 20 reached end of life in March 2026, while Node.js 22 and 24 are supported LTS lines in August 2026.
Flow impact: compiled files use NodeNext module resolution and explicit `.js` import specifiers.

## D008: Incremental commits are delegated to the maintainer

Decision: Complete and verify the CLI without writing Git metadata in the current sandbox.
Reason: The repository-level `.git` directory is intentionally outside the package and is not writable by the sandbox user, and the maintainer chose to commit the completed working tree.
Flow impact: implementation checkpoints remain visible in `decisions.md` and the final handoff will include the changed-file and verification summary.

## D009: Versioned result envelope and partial-failure exit code

Decision: Emit schema version `1.0`, preserve successful profiles when individual requests fail, and return exit code `2` for partial failure.
Reason: Automation can safely consume partial results while distinguishing them from complete success and fatal command failure.
Flow impact: `screenProfiles` stores results by input index, `serializeResult` emits the completed envelope, and `runCli` selects exit code `0` or `2` after writing stdout.

## D010: Bounded concurrency and ordered results

Decision: Default to five concurrent profiles without authentication and ten with authentication, cap user configuration at twenty-five, and preserve input order in output.
Reason: This maintains current application behavior, respects GitHub secondary limits, and makes results deterministic for automation.
Flow impact: `screenProfiles` workers claim shared input indexes and write outcomes back to the corresponding index before compacting the final arrays.

## D011: Retry and rate-limit policy

Decision: Retry network failures, timeouts, and server errors with bounded exponential delays, honor GitHub retry headers, and refuse rate-limit waits beyond sixty seconds.
Reason: Short transient failures should recover automatically, but an automation command should not silently sleep for an unbounded period.
Flow impact: `GitHubClient.requestJson` owns attempt timeouts and retry decisions, and converts exhaustion into structured profile failures.

## D012: Complete pagination with an optional cap

Decision: Fetch every repository page by default and provide `--max-repos` for workflows that need a fixed request budget.
Reason: The Python backend stops at one hundred repositories, which can undercount established profiles, while automation sometimes values bounded cost over completeness.
Flow impact: `GitHubClient.getUserRepositories` advances through linked pages before `analyzeRepositories` and applies the optional cap after collection.

## D013: Real executable tests use a mock GitHub server

Decision: Exercise the compiled CLI in a child process against a local HTTP server that reproduces GitHub response shapes.
Reason: This covers the real argument parser, process streams, exit codes, HTTP stack, aggregation, scoring, and serialization without consuming GitHub rate limits or relying on mutable public data.
Flow impact: the end-to-end test starts the mock server, spawns `dist/cli.js`, captures stdout and stderr, and validates both success and partial-failure paths.

## D014: Publish a machine-readable output schema

Decision: Ship a JSON Schema for the default result envelope and expose it through the npm package export map.
Reason: Agent frameworks and workflow authors can validate output independently of the implementation and detect future contract changes.
Flow impact: JSON output from `serializeResult` conforms to `schemas/screening-result.schema.json`, and consumers can resolve `github-profile-screening/schema`.

## D015: Test supported LTS runtimes in repository CI

Decision: Add a path-filtered repository workflow for Node.js 22 and 24.
Reason: The Python and TypeScript packages have independent toolchains, and every supported LTS line must compile, test, build, and produce an inspectable npm archive.
Flow impact: changes under `cli/` trigger type checking, the full test suite, compilation, and `npm pack --dry-run` without changing the Python CI job.

## D016: Require secure custom API roots

Decision: Require HTTPS for GitHub Enterprise API roots while permitting HTTP for loopback test servers.
Reason: Tokens must not cross an unencrypted remote connection, while end-to-end tests need an ephemeral local server.
Flow impact: `validateApiUrl` checks `--api-url` and `GITHUB_API_URL` before creating the GitHub client or making a request.

## D017: Link the package from repository-level documentation

Decision: Add a concise CLI section to the root README while keeping detailed CLI documentation inside `cli/`.
Reason: A monorepo package should be discoverable from the repository entry point without coupling its complete documentation to the Python application.
Flow impact: repository visitors follow the root link to `cli/README.md`, where install, usage, automation, architecture, and publishing guidance remain package-local.
