# GitHub Profile Screening

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/made%20with-Streamlit-red.svg)](https://streamlit.io/)

> Ever seen a LinkedIn post for a great dev job and the comments are flooded with 1,000+ GitHub profiles? How does anyone even start to screen them?

This is a lightweight Streamlit app that acts like an ATS for GitHub, analyzing hundreds of profiles in one click.

---

**Watch it in action:**

![Demo Video](video.mp4)

---

## The Story

I saw a post on LinkedIn for a software engineering position. The recruiter asked interested candidates to drop their GitHub profile in the comments. Within a couple of hours, there were over a thousand comments.

We've all heard of Applicant Tracking Systems (ATS) for resumes. They were built to save manual work and help recruiters handle the sheer volume of applications. With the rise of AI and more people learning to code than ever before, the number of applicants for tech jobs has skyrocketed.

This project is an open-source solution to this problem: **an ATS for GitHub profiles.** It helps you quickly screen and rank candidates based on their public GitHub activity, saving you from the mind-numbing task of manually going through hundreds of profiles.

## Features

- **Bulk Profile Screening**: Screen multiple GitHub profiles at once.
- **Tech Stack Detection**: Automatically detect programming languages used.
- **Repository Metrics**: Aggregate stars, forks, and repo counts.
- **Scoring System**: Rank candidates by a composite score.
- **Filtering**: Filter by programming languages and minimum score.
- **Sorting**: Sort by score, followers, stars, forks, or repos.
- **CSV Export**: Download results for further analysis.

## Quick Start

Follow these steps to get the GitHub Profile Reviewer up and running on your local machine:

1.  **Clone the Repository:**

    ```bash
    git clone https://github.com/siddqamar/github-profile-screening.git
    cd github-profile-screening
    ```

    _(Please replace `your-username` with the actual repository URL)_

2.  **Create and Activate a Virtual Environment:**

    ```bash
    # On Windows
    python -m venv venv
    venv\Scripts\activate

    # On macOS and Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

    You'll know the environment is active when you see `(venv)` at the beginning of your command prompt.

3.  **Install Dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up your GitHub Token:**
    Create a `.env` file in the root of the project (copy from `.env.example`) and add your GitHub Personal Access Token.

    ```bash
    cp .env.example .env
    # Then open .env and add: GITHUB_TOKEN="your_github_token_here"
    ```

    Get your token from GitHub Settings > Developer settings > Personal access tokens (`read:user`, `public_repo` scopes).

5.  **Run the Application:**
    ```bash
    streamlit run app.py
    ```
    The application will open in your browser at `http://localhost:8501`.

## Usage

Once the application is running:

1.  Enter GitHub handles or profile URLs you want to analyze (one per line or comma-separated).
    Supported formats:
    - bare handle: `torvalds`
    - with @: `@torvalds`
    - full URL: `https://github.com/torvalds`
    - short URL: `github.com/torvalds`
2.  Click **Analyze Profiles**. Profiles are fetched in **parallel batches** (5 without a token, 10 with a token); the table and progress update after each batch.
3.  Use **Stop** / **Resume** on large lists (Stop applies between batches), **Retry failed** for errors only, and download a **partial CSV** anytime.
4.  Filter and sort results as needed. Missing fields show as `N/A`.

## Development

Quality tooling is intentionally light for this project: unit tests for pure logic, Ruff for lint/format, and GitHub Actions CI.

```bash
# Install runtime + dev dependencies
pip install -r requirements-dev.txt

# Lint
ruff check .
ruff format --check .

# Tests (no network; GitHub client is mocked)
pytest -q
```

What is covered:

- Username / URL parsing (`src/username_parse.py`)
- Parallel batch config and ETA helpers (`src/batching.py`)
- Scoring and repo analysis (`src/github_client.py`)
- Profile fetch happy path / not found (mocked client)

CI runs Ruff + pytest on Python 3.10–3.12 for pushes and PRs to `main` only.

## Contributing

Contributions are welcome! If you have any ideas, suggestions, or bug reports, please open an issue or submit a pull request. Please run `ruff check .` and `pytest` before opening a PR.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
