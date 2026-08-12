import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { analyzeRepositories, calculateProfileScore } from "../../src/domain/scoring.js";

describe("repository analysis", () => {
  it("aggregates and ranks repository data like the Python backend", () => {
    const result = analyzeRepositories([
      {
        name: "hot",
        description: "popular",
        stargazers_count: 100,
        forks_count: 10,
        language: "TypeScript",
        html_url: "https://github.com/user/hot",
        topics: ["cli"],
        updated_at: "2026-01-01T00:00:00Z",
      },
      {
        name: "other",
        description: null,
        stargazers_count: 50,
        forks_count: 5,
        language: "TypeScript",
        html_url: "https://github.com/user/other",
        topics: [],
        updated_at: "2026-01-02T00:00:00Z",
      },
    ]);

    assert.equal(result.total_stars, 150);
    assert.equal(result.total_forks, 15);
    assert.equal(result.repo_count, 2);
    assert.deepEqual(result.languages, ["TypeScript"]);
    assert.equal(result.language_counts.TypeScript, 2);
    assert.equal(result.top_repos[0]?.name, "hot");
  });
});

describe("profile scoring", () => {
  it("returns zero for a profile without repositories", () => {
    assert.equal(
      calculateProfileScore({
        has_repos: false,
        total_stars: 0,
        total_forks: 0,
        repo_count: 0,
        followers: 100,
      }),
      0,
    );
  });

  it("preserves the existing weighted formula", () => {
    assert.equal(
      calculateProfileScore({
        has_repos: true,
        total_stars: 500,
        total_forks: 0,
        repo_count: 0,
        followers: 0,
      }),
      20,
    );
  });

  it("caps the score at one hundred", () => {
    assert.equal(
      calculateProfileScore({
        has_repos: true,
        total_stars: 10_000,
        total_forks: 10_000,
        repo_count: 500,
        followers: 10_000,
      }),
      100,
    );
  });
});
