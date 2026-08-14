import type { ProfileErrorCode, ProfileFailure } from "../domain/types.js";

export class GitHubRequestError extends Error {
  public constructor(
    message: string,
    public readonly code: ProfileErrorCode,
    public readonly status?: number,
    options?: ErrorOptions,
  ) {
    super(message, options);
    this.name = "GitHubRequestError";
  }
}

export function toProfileFailure(username: string, error: unknown): ProfileFailure {
  if (error instanceof GitHubRequestError) {
    return error.status === undefined
      ? { username, code: error.code, message: error.message }
      : { username, code: error.code, message: error.message, status: error.status };
  }

  return {
    username,
    code: "network_error",
    message: error instanceof Error ? error.message : "Unknown GitHub request failure",
  };
}
