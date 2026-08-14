import { setTimeout as delay } from "node:timers/promises";

import type { GitHubRepositoryResponse, GitHubUserResponse } from "../domain/types.js";
import { GitHubRequestError } from "./errors.js";

export interface GitHubClientOptions {
  token?: string;
  baseUrl?: string;
  requestTimeoutMs?: number;
  retries?: number;
  maxRateLimitWaitMs?: number;
  signal?: AbortSignal;
  fetchImplementation?: typeof fetch;
}

interface JsonResponse<T> {
  data: T;
  headers: Headers;
}

const DEFAULT_API_URL = "https://api.github.com";

export class GitHubClient {
  readonly #baseUrl: string;
  readonly #fetch: typeof fetch;
  readonly #headers: HeadersInit;
  readonly #maxRateLimitWaitMs: number;
  readonly #requestTimeoutMs: number;
  readonly #retries: number;
  readonly #signal: AbortSignal | undefined;

  public constructor(options: GitHubClientOptions = {}) {
    this.#baseUrl = (options.baseUrl ?? DEFAULT_API_URL).replace(/\/$/, "");
    this.#fetch = options.fetchImplementation ?? fetch;
    this.#requestTimeoutMs = options.requestTimeoutMs ?? 15_000;
    this.#retries = options.retries ?? 3;
    this.#maxRateLimitWaitMs = options.maxRateLimitWaitMs ?? 60_000;
    this.#signal = options.signal;
    this.#headers = {
      Accept: "application/vnd.github+json",
      "User-Agent": "github-profile-screening-cli",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options.token === undefined ? {} : { Authorization: `Bearer ${options.token}` }),
    };
  }

  public async getUser(username: string): Promise<GitHubUserResponse> {
    const response = await this.#requestJson<GitHubUserResponse>(
      `/users/${encodeURIComponent(username)}`,
    );
    return response.data;
  }

  public async getUserRepositories(
    username: string,
    maxRepositories?: number,
  ): Promise<GitHubRepositoryResponse[]> {
    const repositories: GitHubRepositoryResponse[] = [];
    let page = 1;

    while (maxRepositories === undefined || repositories.length < maxRepositories) {
      const remaining = maxRepositories === undefined ? 100 : maxRepositories - repositories.length;
      const perPage = Math.min(100, remaining);
      const response = await this.#requestJson<GitHubRepositoryResponse[]>(
        `/users/${encodeURIComponent(username)}/repos`,
        new URLSearchParams({ page: String(page), per_page: String(perPage), sort: "updated" }),
      );

      if (!Array.isArray(response.data)) {
        throw new GitHubRequestError("GitHub returned an invalid repository response", "invalid_response");
      }

      repositories.push(...response.data);
      if (response.data.length < perPage || !response.headers.has("link")) {
        break;
      }
      page += 1;
    }

    return maxRepositories === undefined ? repositories : repositories.slice(0, maxRepositories);
  }

  async #requestJson<T>(path: string, search?: URLSearchParams): Promise<JsonResponse<T>> {
    const url = new URL(`${this.#baseUrl}${path}`);
    if (search !== undefined) {
      url.search = search.toString();
    }

    for (let attempt = 0; attempt <= this.#retries; attempt += 1) {
      this.#signal?.throwIfAborted();
      const timeoutSignal = AbortSignal.timeout(this.#requestTimeoutMs);
      const signal = this.#signal === undefined
        ? timeoutSignal
        : AbortSignal.any([this.#signal, timeoutSignal]);

      try {
        const response = await this.#fetch(url, { headers: this.#headers, signal });
        if (response.ok) {
          return { data: (await response.json()) as T, headers: response.headers };
        }

        if (response.status === 404) {
          throw new GitHubRequestError("GitHub profile was not found", "not_found", 404);
        }

        if (response.status === 403 || response.status === 429) {
          const waitMs = rateLimitWaitMilliseconds(response.headers);
          if (waitMs !== undefined) {
            if (attempt === this.#retries || waitMs > this.#maxRateLimitWaitMs) {
              throw new GitHubRequestError(
                `GitHub rate limit exceeded${waitMs > this.#maxRateLimitWaitMs ? "; reset is beyond the configured wait limit" : ""}`,
                "rate_limited",
                response.status,
              );
            }
            await delay(waitMs, undefined, { signal: this.#signal });
            continue;
          }
          if (response.status === 429) {
            throw new GitHubRequestError("GitHub rate limit exceeded", "rate_limited", 429);
          }
        }

        if (response.status >= 500 && attempt < this.#retries) {
          await this.#retryDelay(attempt);
          continue;
        }

        throw new GitHubRequestError(
          `GitHub request failed with status ${response.status}`,
          "http_error",
          response.status,
        );
      } catch (error) {
        if (error instanceof GitHubRequestError) {
          throw error;
        }
        if (this.#signal?.aborted === true) {
          throw new GitHubRequestError("GitHub request was cancelled", "cancelled", undefined, {
            cause: error,
          });
        }
        if (error instanceof DOMException && error.name === "TimeoutError") {
          if (attempt < this.#retries) {
            await this.#retryDelay(attempt);
            continue;
          }
          throw new GitHubRequestError("GitHub request timed out", "timeout", undefined, {
            cause: error,
          });
        }
        if (attempt < this.#retries) {
          await this.#retryDelay(attempt);
          continue;
        }
        throw new GitHubRequestError("GitHub network request failed", "network_error", undefined, {
          cause: error,
        });
      }
    }

    throw new GitHubRequestError("GitHub request exhausted all retries", "network_error");
  }

  async #retryDelay(attempt: number): Promise<void> {
    const milliseconds = Math.min(250 * 2 ** attempt, 4_000);
    await delay(milliseconds, undefined, { signal: this.#signal });
  }
}

function rateLimitWaitMilliseconds(headers: Headers): number | undefined {
  const retryAfter = headers.get("retry-after");
  if (retryAfter !== null) {
    const seconds = Number.parseInt(retryAfter, 10);
    if (Number.isFinite(seconds)) {
      return Math.max(seconds * 1_000, 0);
    }
  }

  if (headers.get("x-ratelimit-remaining") === "0") {
    const resetSeconds = Number.parseInt(headers.get("x-ratelimit-reset") ?? "", 10);
    if (Number.isFinite(resetSeconds)) {
      return Math.max(resetSeconds * 1_000 - Date.now() + 1_000, 0);
    }
  }
  return undefined;
}
