export { analyzeRepositories, calculateProfileScore } from "./domain/scoring.js";
export type {
  ProfileFailure,
  RepositorySummary,
  ScreenedProfile,
  ScreeningResult,
  ScreeningSummary,
} from "./domain/types.js";
export { extractUsername, parseUsernames } from "./domain/usernames.js";
export { GitHubClient, type GitHubClientOptions } from "./github/client.js";
export { GitHubRequestError } from "./github/errors.js";
export { serializeResult, type OutputFormat } from "./output/serialize.js";
export { fetchUserProfile } from "./services/fetch-profile.js";
export {
  screenProfiles,
  type ScreenProfilesOptions,
  type ScreeningProgress,
} from "./services/screen-profiles.js";
