import { analyzeRepositories, calculateProfileScore } from "../domain/scoring.js";
import type { ScreenedProfile } from "../domain/types.js";
import type { GitHubClient } from "../github/client.js";

export async function fetchUserProfile(
  client: GitHubClient,
  username: string,
  maxRepositories?: number,
): Promise<ScreenedProfile> {
  const user = await client.getUser(username);
  const repositories = await client.getUserRepositories(username, maxRepositories);
  const analysis = analyzeRepositories(repositories);

  const profileWithoutScore: Omit<ScreenedProfile, "score"> = {
    username,
    name: user.name ?? "",
    bio: user.bio ?? "",
    company: user.company ?? "",
    location: user.location ?? "",
    blog: user.blog ?? "",
    twitter: user.twitter_username ?? "",
    public_repos: user.public_repos ?? 0,
    followers: user.followers ?? 0,
    following: user.following ?? 0,
    created_at: user.created_at ?? "",
    avatar_url: user.avatar_url ?? "",
    profile_url: user.html_url ?? "",
    ...analysis,
  };

  return {
    ...profileWithoutScore,
    score: calculateProfileScore(profileWithoutScore),
  };
}
