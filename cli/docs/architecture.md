# CLI Architecture

The CLI is an independent npm package inside the existing repository.
It ports reusable backend behavior to TypeScript instead of starting Streamlit or invoking Python as a subprocess.
This keeps installation portable and gives automation tools a stable JavaScript API as well as a command-line executable.

## Module boundaries

- `domain` owns input parsing, profile types, repository analysis, and scoring.
- `github` owns HTTP requests, pagination, authentication, retries, timeouts, and rate-limit interpretation.
- `services` owns bounded-concurrency profile screening and partial-failure collection.
- `output` owns JSON, JSON Lines, CSV, and table serialization.
- `cli` owns argument parsing, stdin and file input, signals, exit codes, stdout, and stderr.
- `index` exposes supported library entry points for programmatic automation.

## Execution flow

```text
runCli
  -> parseCliArguments
  -> readRawInputs
  -> parseUsernames
  -> screenProfiles
       -> createGitHubClient
       -> mapWithConcurrency
            -> fetchUserProfile
                 -> GitHubClient.getUser
                 -> GitHubClient.getUserRepos
                 -> analyzeRepositories
                 -> calculateProfileScore
  -> createScreeningResult
  -> serializeResult
  -> stdout
```

Signals flow from `runCli` through one `AbortSignal` to orchestration and every HTTP request.
One profile failure is captured as structured data and does not discard successful profiles.
A fatal configuration, input, or serialization failure stops the command before emitting an invalid result.

## Compatibility boundary

The TypeScript score and public result fields remain compatible with the Python backend.
The CLI improves transport behavior by supporting complete pagination, bounded concurrency, timeouts, cancellation, and explicit failures.
The Streamlit presentation layer remains independent and unchanged.
