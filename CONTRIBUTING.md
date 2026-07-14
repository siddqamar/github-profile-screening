# Contributing

Thanks for helping improve **GitHub Profile Screening**. This guide is for people who want to report bugs, propose features, or open pull requests.

Keep the README user-facing. Development process, commit style, and PR rules live here.

---

## Ways to contribute

- Fix bugs
- Add or improve features
- Improve docs (README, this guide, comments)
- Add or tighten tests
- Clean up tooling (lint, CI, deps)

If you are unsure whether a change fits the project, open an **issue** first.

---

## Issues

### Before opening

1. Search existing issues for duplicates.
2. Confirm the problem on the latest `main` (or `dev` if that is the active branch).
3. For bugs, try to reproduce with a **minimal** set of usernames/URLs.

### Bug reports

Use a clear title, for example:

- `bug: score shows 0 for profiles with public repos`
- `bug: Stop does not halt between batches`

Include:

| Section | What to write |
| --- | --- |
| **Summary** | One or two sentences: what is wrong |
| **Expected** | What should happen |
| **Actual** | What happens instead |
| **Steps to reproduce** | Numbered steps someone else can follow |
| **Environment** | OS, Python version, browser (if UI) |
| **Token?** | Running with / without `GITHUB_TOKEN` (yes/no) |
| **Logs / screenshots** | Errors, traceback, or UI shot if useful |

**Reproduce template:**

```markdown
## Summary
...

## Expected
...

## Actual
...

## Steps to reproduce
1. ...
2. ...
3. ...

## Environment
- OS:
- Python:
- Browser (if relevant):
- GITHUB_TOKEN: yes / no

## Notes
...
```

### Feature requests

Use a clear title, for example:

- `feat: filter results by min followers`
- `feat: export only failed rows`

Include:

- **Problem** — what is hard or missing today
- **Proposal** — what you want and why
- **Scope** — out of scope / non-goals if known
- **Alternatives** — other options you considered (optional)

---

## Pull requests

### Rules (required)

1. **One concern per PR** when possible (feature *or* fix *or* docs *or* chore).
2. **PR title** uses the same type prefix as commits (`feat:`, `fix:`, `docs:`, `chore:`, …).
3. **PR body** clearly states **what** changed and **why**.
4. **Every PR must document local checks** you ran before opening it (see [Local checks](#local-checks-required-before-every-pr)).
5. Link related issues (`Closes #123` / `Fixes #123` / `Related to #123`).
6. Do not commit secrets, tokens, `.env`, or large generated junk (`venv/`, `__pycache__/`, etc.).
7. Prefer small, reviewable diffs over huge mixed patches.

### PR title

Same style as commits:

```text
feat: parallel profile fetch in batches of 5–10
fix: handle empty bio as N/A in CSV export
docs: clarify supported username formats
chore: run CI only on main
```

### PR body template

```markdown
## Summary
What this PR does and why.

## Changes
- …
- …

## Related
Closes #…

## Tested (required)
- [x] `ruff check .`
- [x] `ruff format --check .`
- [x] `pytest -q`
- [x] Manual: … (if UI/behavior changed)

## Notes
Anything reviewers should know (follow-ups, risks, screenshots).
```

PRs that omit the **Tested** section, or claim checks without running them, will be asked to update before merge.

---

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/)-style prefixes.

### Types

| Type | Use when |
| --- | --- |
| `feat` | New user-facing capability |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `chore` | Tooling, CI, deps, cleanup (no product behavior) |
| `test` | Tests only |
| `refactor` | Internal restructure with no intended behavior change |
| `perf` | Performance improvement |

### Format

```text
type: short imperative summary

Why: …
How: …
```

Or, if Why/How does not fit well, use bullets:

```text
type: short imperative summary

- detail one
- detail two
- detail three
```

### Examples (this project)

```text
feat: accept flexible GitHub handle and URL input

Why: Users paste mixed formats (@handle, full URLs, bare names).
How: Normalize via extract_username; skip reserved non-user paths; show N/A for empty fields.
```

```text
feat: stream profile analysis progressively with stop/resume

Why: Large lists blocked the UI and lost partial work.
How: Job queue in session_state; live progress/ETA; Stop, Resume, Retry failed, partial CSV.
```

```text
chore: add pytest, ruff, and main-only CI

- Extract pure helpers into src/
- Unit tests for parse, scoring, batching, mocked fetch
- Ruff + GitHub Actions on push/PR to main
```

### Guidelines

- **Subject line**: imperative mood (`add`, not `added`); ~72 characters or less.
- **One logical change per commit** when practical.
- Prefer **Why** (motivation) and **How** (approach); use bullets for multi-step or multi-file detail.
- Do not put secrets or huge paste dumps in commit messages.

---

## Local checks (required before every PR)

Install dev dependencies once:

```bash
pip install -r requirements-dev.txt
```

Run **all** of the following and record them in the PR:

```bash
ruff check .
ruff format --check .
pytest -q
```

| Check | Purpose |
| --- | --- |
| `ruff check .` | Lint |
| `ruff format --check .` | Format consistency |
| `pytest -q` | Unit tests (no network; GitHub client is mocked) |

If you change UI or job-control behavior, also note a short **manual** check (for example: analyze 3 mixed formats; Stop mid-batch; export partial CSV).

### What tests cover today

- Username / URL parsing — `src/username_parse.py`
- Parallel batch config and ETA helpers — `src/batching.py`
- Scoring and repo analysis — `src/github_client.py`
- Profile fetch happy path / not found / no repos — mocked client

CI (GitHub Actions) runs Ruff + pytest on Python **3.10–3.12** for pushes and PRs to **`main`**. Local checks still matter: CI is the safety net, not a substitute for running tests before you open a PR.

---

## Development setup

```bash
git clone https://github.com/siddqamar/github-profile-screening.git
cd github-profile-screening

python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements-dev.txt   # includes runtime + pytest + ruff
cp .env.example .env                  # optional; add GITHUB_TOKEN for higher rate limits
streamlit run app.py
```

### Project layout (high level)

| Path | Role |
| --- | --- |
| `app.py` | Streamlit UI and job orchestration |
| `src/` | Pure helpers (parse, batching, client, display) |
| `tests/` | Unit tests |
| `requirements.txt` | Runtime deps |
| `requirements-dev.txt` | Runtime + test/lint deps |
| `pyproject.toml` | Pytest / Ruff config |
| `.github/workflows/ci.yml` | CI on `main` |

### Code expectations

- Keep **pure logic** in `src/` so it stays unit-testable.
- Prefer small, named helpers over large opaque blocks in `app.py`.
- Match existing style; Ruff is the source of truth for lint/format.
- Add or update tests when you change parse, batch, score, or fetch behavior.
- Avoid network calls in unit tests; mock the GitHub client.

---

## Branch and review tips

- Branch from the current development branch (`dev` or `main` as used by maintainers).
- Name branches by intent: `feat/…`, `fix/…`, `docs/…`, `chore/…`.
- Respond to review comments with new commits or a clear force-push only when rewriting is agreed.
- Keep discussion in the PR; update the description if the design changes mid-review.

---

## Code of conduct (lightweight)

- Be respectful and constructive.
- Assume good intent; disagree with ideas, not people.
- No harassment, spam, or off-topic noise in issues/PRs.

Questions? Open an issue with a clear title and context. Thanks for contributing.
