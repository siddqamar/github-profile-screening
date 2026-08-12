import assert from "node:assert/strict";
import { createServer, type Server } from "node:http";
import { after, before, describe, it } from "node:test";

import { GitHubClient } from "../../src/github/client.js";
import { GitHubRequestError } from "../../src/github/errors.js";

describe("GitHubClient", () => {
  let server: Server;
  let baseUrl: string;
  let repositoryRequests = 0;

  before(async () => {
    server = createServer((request, response) => {
      const url = new URL(request.url ?? "/", "http://localhost");
      response.setHeader("content-type", "application/json");

      if (url.pathname === "/users/alice") {
        response.end(JSON.stringify({ name: "Alice" }));
        return;
      }
      if (url.pathname === "/users/limited") {
        response.statusCode = 429;
        response.end(JSON.stringify({ message: "rate limited" }));
        return;
      }
      if (url.pathname === "/users/alice/repos") {
        repositoryRequests += 1;
        const page = Number(url.searchParams.get("page"));
        if (page === 1) {
          response.setHeader("link", `<${baseUrl}/users/alice/repos?page=2>; rel="next"`);
          response.end(JSON.stringify(Array.from({ length: 100 }, (_, index) => repository(index))));
        } else {
          response.end(JSON.stringify([repository(100)]));
        }
        return;
      }
      response.statusCode = 404;
      response.end(JSON.stringify({ message: "Not Found" }));
    });
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    const address = server.address();
    if (address === null || typeof address === "string") {
      throw new Error("Mock server did not bind to a TCP port.");
    }
    baseUrl = `http://127.0.0.1:${address.port}`;
  });

  after(async () => {
    await new Promise<void>((resolve, reject) =>
      server.close((error) => (error === undefined ? resolve() : reject(error))),
    );
  });

  it("paginates through every repository page", async () => {
    const client = new GitHubClient({ baseUrl, retries: 0 });
    const repositories = await client.getUserRepositories("alice");
    assert.equal(repositories.length, 101);
    assert.equal(repositoryRequests, 2);
  });

  it("honors the repository cap", async () => {
    repositoryRequests = 0;
    const client = new GitHubClient({ baseUrl, retries: 0 });
    const repositories = await client.getUserRepositories("alice", 10);
    assert.equal(repositories.length, 10);
    assert.equal(repositoryRequests, 1);
  });

  it("classifies a 429 response as a rate-limit failure", async () => {
    const client = new GitHubClient({ baseUrl, retries: 0 });
    await assert.rejects(
      client.getUser("limited"),
      (error: unknown) => error instanceof GitHubRequestError && error.code === "rate_limited",
    );
  });
});

function repository(index: number) {
  return {
    name: `repo-${index}`,
    description: null,
    stargazers_count: index,
    forks_count: 0,
    language: "TypeScript",
    html_url: `https://github.com/alice/repo-${index}`,
    topics: [],
    updated_at: "2026-01-01T00:00:00Z",
  };
}
