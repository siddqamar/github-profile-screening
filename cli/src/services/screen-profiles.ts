import type { ProfileFailure, ScreenedProfile, ScreeningResult } from "../domain/types.js";
import { GitHubClient, type GitHubClientOptions } from "../github/client.js";
import { toProfileFailure } from "../github/errors.js";
import { fetchUserProfile } from "./fetch-profile.js";

export interface ScreeningProgress {
  completed: number;
  total: number;
  username: string;
  succeeded: boolean;
}

export interface ScreenProfilesOptions extends GitHubClientOptions {
  concurrency?: number;
  maxRepositories?: number;
  onProgress?: (progress: ScreeningProgress) => void;
}

export async function screenProfiles(
  usernames: string[],
  options: ScreenProfilesOptions = {},
): Promise<ScreeningResult> {
  const startedAt = performance.now();
  const concurrency = Math.max(1, Math.min(options.concurrency ?? (options.token ? 10 : 5), 25));
  const client = new GitHubClient(options);
  const profiles = new Array<ScreenedProfile | undefined>(usernames.length);
  const errors = new Array<ProfileFailure | undefined>(usernames.length);
  let nextIndex = 0;
  let completed = 0;

  async function worker(): Promise<void> {
    while (nextIndex < usernames.length) {
      options.signal?.throwIfAborted();
      const index = nextIndex;
      nextIndex += 1;
      const username = usernames[index];
      if (username === undefined) {
        continue;
      }

      try {
        profiles[index] = await fetchUserProfile(client, username, options.maxRepositories);
      } catch (error) {
        errors[index] = toProfileFailure(username, error);
      } finally {
        completed += 1;
        options.onProgress?.({
          completed,
          total: usernames.length,
          username,
          succeeded: profiles[index] !== undefined,
        });
      }
    }
  }

  const workers = Array.from(
    { length: Math.min(concurrency, usernames.length) },
    async () => worker(),
  );
  await Promise.all(workers);

  const successfulProfiles = profiles.filter(
    (profile): profile is ScreenedProfile => profile !== undefined,
  );
  const profileErrors = errors.filter((error): error is ProfileFailure => error !== undefined);

  return {
    schema_version: "1.0",
    generated_at: new Date().toISOString(),
    profiles: successfulProfiles,
    errors: profileErrors,
    summary: {
      requested: usernames.length,
      succeeded: successfulProfiles.length,
      failed: profileErrors.length,
      duration_ms: Math.round(performance.now() - startedAt),
    },
  };
}
