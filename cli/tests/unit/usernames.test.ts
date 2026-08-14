import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { extractUsername, parseUsernames } from "../../src/domain/usernames.js";

describe("GitHub username parsing", () => {
  const cases: ReadonlyArray<readonly [string, string | undefined]> = [
    ["torvalds", "torvalds"],
    ["@torvalds", "torvalds"],
    ["https://github.com/torvalds", "torvalds"],
    ["www.github.com/sindresorhus/repositories", "sindresorhus"],
    ["https://github.com/topics/typescript", undefined],
    ["-invalid", undefined],
    ["invalid-", undefined],
    ["", undefined],
  ];

  for (const [input, expected] of cases) {
    it(`extracts ${JSON.stringify(input)}`, () => {
      assert.equal(extractUsername(input), expected);
    });
  }

  it("deduplicates usernames while preserving input order", () => {
    assert.deepEqual(
      parseUsernames("torvalds, @sindresorhus\nhttps://github.com/torvalds"),
      ["torvalds", "sindresorhus"],
    );
  });
});
