<div align="center">

# GitHub Profile Screening

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![GitHub API](https://img.shields.io/badge/GitHub_API-181717?style=for-the-badge&logo=github&logoColor=white)](https://docs.github.com/en/rest)
[![Ruff](https://img.shields.io/badge/Ruff-261230?style=for-the-badge&logo=ruff&logoColor=white)](https://docs.astral.sh/ruff/)
[![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)

<br />

[![Vibe Coding](https://img.shields.io/badge/⚡_Vibe_Coding-ready-a855f7?style=for-the-badge)](#)
[![Built with Grok](https://img.shields.io/badge/Built_with-Grok-111111?style=for-the-badge)](#)
[![Codex Friendly](https://img.shields.io/badge/Codex-friendly-10a37f?style=for-the-badge)](#)
[![Open Source](https://img.shields.io/badge/Open_Source-❤️-ef4444?style=for-the-badge)](#)

<br />

> Ever seen a LinkedIn post for a great dev job and the comments are flooded with 1,000+ GitHub profiles?  
> How does anyone even start to screen them?

Lightweight Streamlit app that acts like an **ATS for GitHub** — analyze many profiles in one run and rank candidates by public activity.

<br />

### Watch it in action

![Demo](animation.gif)

</div>

---

## The Story

I saw a LinkedIn post for a software engineering role. The recruiter asked people to drop their GitHub profile in the comments. Within a few hours there were over a thousand replies.

Applicant Tracking Systems exist for resumes. This project is an open-source take on the same idea for **public GitHub profiles**: bulk-screen, score, filter, and export so you are not opening hundreds of tabs by hand.

## Features

- **Bulk screening** — many profiles in one run
- **Flexible input** — bare handles, `@handles`, and `github.com` URLs
- **Progressive analysis** — live progress, Stop / Resume, retry failed, partial CSV
- **Parallel batches** — faster fetches (5 workers without a token, 10 with a token)
- **Tech stack detection** — languages used across repos
- **Repository metrics** — stars, forks, repo counts
- **Scoring** — composite score for ranking
- **Filter & sort** — by language, min score, followers, stars, forks, repos
- **CSV export** — full or partial results; missing fields show as `N/A`

## Automation CLI

The repository also contains an independent TypeScript package in [`cli/`](cli/README.md) for agents, CI jobs, and shell automation.
It emits JSON by default and supports JSON Lines, CSV, and human-readable table output without requiring Python or Streamlit.

```bash
cd cli
npm install
npm run build
node dist/cli.js screen torvalds --format json
```

The npm package is named `github-profile-screening`, and its installed executable is `gh-profile-screen`.

## Quick Start

1. **Clone**

   ```bash
   git clone https://github.com/siddqamar/github-profile-screening.git
   cd github-profile-screening
   ```

2. **Virtual environment**

   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install**

   ```bash
   pip install -r requirements.txt
   ```

4. **GitHub token (recommended)**

   Create a `.env` from `.env.example` and set a Personal Access Token (`read:user`, `public_repo`). Without a token the app still works but rate limits are lower.

   ```bash
   cp .env.example .env
   # GITHUB_TOKEN=your_token_here
   ```

5. **Run**

   ```bash
   streamlit run app.py
   ```

   Open `http://localhost:8501`.

## Usage

1. Paste handles or profile URLs (one per line or comma-separated):
   - bare: `torvalds`
   - `@torvalds`
   - `https://github.com/torvalds`
   - `github.com/torvalds`
2. Click **Analyze Profiles**. Profiles fetch in **parallel batches**; the table and progress update after each batch.
3. Use **Stop** / **Resume** (Stop applies between batches), **Retry failed**, and download a **partial CSV** anytime.
4. Filter and sort as needed. Missing fields show as `N/A`.

## Contributing

See **[CONTRIBUTING.md](CONTRIBUTING.md)**.
