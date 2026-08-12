import type {
  GitHubRepositoryResponse,
  RepositorySummary,
  ScreenedProfile,
} from "./types.js";

export interface RepositoryAnalysis {
  total_stars: number;
  total_forks: number;
  repo_count: number;
  languages: string[];
  language_counts: Record<string, number>;
  top_repos: RepositorySummary[];
  has_repos: boolean;
}

export function analyzeRepositories(repositories: GitHubRepositoryResponse[]): RepositoryAnalysis {
  const languageCounts: Record<string, number> = {};
  let totalStars = 0;
  let totalForks = 0;

  for (const repository of repositories) {
    totalStars += repository.stargazers_count ?? 0;
    totalForks += repository.forks_count ?? 0;
    if (repository.language !== null) {
      languageCounts[repository.language] = (languageCounts[repository.language] ?? 0) + 1;
    }
  }

  const topRepos = [...repositories]
    .sort((left, right) => {
      const starDifference = (right.stargazers_count ?? 0) - (left.stargazers_count ?? 0);
      return starDifference !== 0
        ? starDifference
        : (right.forks_count ?? 0) - (left.forks_count ?? 0);
    })
    .slice(0, 5)
    .map(
      (repository): RepositorySummary => ({
        name: repository.name ?? "",
        description: repository.description ?? "",
        stars: repository.stargazers_count ?? 0,
        forks: repository.forks_count ?? 0,
        language: repository.language ?? "",
        url: repository.html_url ?? "",
        topics: repository.topics ?? [],
        updated_at: repository.updated_at ?? "",
      }),
    );

  return {
    total_stars: totalStars,
    total_forks: totalForks,
    repo_count: repositories.length,
    languages: Object.keys(languageCounts),
    language_counts: languageCounts,
    top_repos: topRepos,
    has_repos: repositories.length > 0,
  };
}

export function calculateProfileScore(
  profile: Pick<
    ScreenedProfile,
    "followers" | "has_repos" | "repo_count" | "total_forks" | "total_stars"
  >,
): number {
  if (!profile.has_repos) {
    return 0;
  }

  const stars = Math.min(profile.total_stars / 1_000, 1) * 0.4;
  const forks = Math.min(profile.total_forks / 500, 1) * 0.2;
  const repositories = Math.min(profile.repo_count / 50, 1) * 0.2;
  const followers = Math.min(profile.followers / 500, 1) * 0.2;
  return Math.round((stars + forks + repositories + followers) * 10_000) / 100;
}
