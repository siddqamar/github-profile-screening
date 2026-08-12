export const HELP = `Usage: gh-profile-screen screen [options] [profiles...]

Screen public GitHub profiles and emit automation-safe results.

Arguments:
  profiles                 GitHub handles or profile URLs

Options:
  -i, --input <file>       Read profiles from a file; use - for stdin (repeatable)
  -f, --format <format>    json, jsonl, csv, or table (default: json)
  -c, --concurrency <n>    Concurrent profiles, maximum 25 (default: 5 or 10)
      --max-repos <n>      Limit repositories analyzed per profile (default: all)
      --timeout <ms>       Timeout for each HTTP attempt (default: 15000)
      --retries <n>        Retry count from 0 to 10 (default: 3)
      --api-url <url>      GitHub API URL for GitHub Enterprise
      --token <token>      GitHub token; prefer GITHUB_TOKEN or GH_TOKEN
  -q, --quiet              Suppress progress on stderr
  -h, --help               Show help
  -v, --version            Show version

Exit codes:
  0  All profiles succeeded
  1  Fatal CLI or input error
  2  Valid output with one or more profile failures
  130  Cancelled by SIGINT
`;
