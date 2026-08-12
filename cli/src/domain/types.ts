export interface RepositorySummary {
  name: string;
  description: string;
  stars: number;
  forks: number;
  language: string;
  url: string;
  topics: string[];
  updated_at: string;
}

export interface ScreenedProfile {
  username: string;
  name: string;
  bio: string;
  company: string;
  location: string;
  blog: string;
  twitter: string;
  public_repos: number;
  followers: number;
  following: number;
  created_at: string;
  avatar_url: string;
  profile_url: string;
  total_stars: number;
  total_forks: number;
  repo_count: number;
  languages: string[];
  language_counts: Record<string, number>;
  top_repos: RepositorySummary[];
  has_repos: boolean;
  score: number;
}

export type ProfileErrorCode =
  | "cancelled"
  | "http_error"
  | "invalid_response"
  | "network_error"
  | "not_found"
  | "rate_limited"
  | "timeout";

export interface ProfileFailure {
  username: string;
  code: ProfileErrorCode;
  message: string;
  status?: number;
}

export interface ScreeningSummary {
  requested: number;
  succeeded: number;
  failed: number;
  duration_ms: number;
}

export interface ScreeningResult {
  schema_version: "1.0";
  generated_at: string;
  profiles: ScreenedProfile[];
  errors: ProfileFailure[];
  summary: ScreeningSummary;
}

export interface GitHubUserResponse {
  name: string | null;
  bio: string | null;
  company: string | null;
  location: string | null;
  blog: string | null;
  twitter_username: string | null;
  public_repos: number | null;
  followers: number | null;
  following: number | null;
  created_at: string | null;
  avatar_url: string | null;
  html_url: string | null;
}

export interface GitHubRepositoryResponse {
  name: string | null;
  description: string | null;
  stargazers_count: number | null;
  forks_count: number | null;
  language: string | null;
  html_url: string | null;
  topics: string[] | null;
  updated_at: string | null;
}
