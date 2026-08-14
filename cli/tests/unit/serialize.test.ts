import assert from "node:assert/strict";
import { describe, it } from "node:test";

import type { ScreeningResult } from "../../src/domain/types.js";
import { serializeResult } from "../../src/output/serialize.js";

const result: ScreeningResult = {
  schema_version: "1.0",
  generated_at: "2026-08-12T00:00:00.000Z",
  profiles: [
    {
      username: "alice",
      name: "Alice, Example",
      bio: "Builder",
      company: "Example",
      location: "Earth",
      blog: "",
      twitter: "",
      public_repos: 1,
      followers: 2,
      following: 3,
      created_at: "2020-01-01T00:00:00Z",
      avatar_url: "https://example.com/avatar.png",
      profile_url: "https://github.com/alice",
      total_stars: 4,
      total_forks: 5,
      repo_count: 1,
      languages: ["TypeScript"],
      language_counts: { TypeScript: 1 },
      top_repos: [],
      has_repos: true,
      score: 1.24,
    },
  ],
  errors: [],
  summary: { requested: 1, succeeded: 1, failed: 0, duration_ms: 10 },
};

describe("result serialization", () => {
  it("emits a versioned JSON envelope", () => {
    assert.equal(JSON.parse(serializeResult(result, "json")).schema_version, "1.0");
  });

  it("emits profile and summary JSON Lines records", () => {
    const lines = serializeResult(result, "jsonl").split("\n").map((line) => JSON.parse(line));
    assert.equal(lines[0].type, "profile");
    assert.equal(lines[1].type, "summary");
  });

  it("escapes CSV fields", () => {
    const csv = serializeResult(result, "csv");
    assert.match(csv, /"Alice, Example"/);
  });

  it("renders a compact table", () => {
    const table = serializeResult(result, "table");
    assert.match(table, /USERNAME/);
    assert.match(table, /alice/);
  });
});
