import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { parseCliArguments, validateApiUrl } from "../../src/cli/arguments.js";

describe("CLI arguments", () => {
  it("uses JSON by default", () => {
    const options = parseCliArguments(["screen", "alice"]);
    assert.equal(options.format, "json");
    assert.deepEqual(options.usernames, ["alice"]);
  });

  it("accepts HTTPS and loopback API roots", () => {
    assert.equal(
      parseCliArguments(["screen", "alice", "--api-url", "https://github.example/api/v3"]).apiUrl,
      "https://github.example/api/v3",
    );
    assert.equal(
      parseCliArguments(["screen", "alice", "--api-url", "http://127.0.0.1:1234"]).apiUrl,
      "http://127.0.0.1:1234",
    );
  });

  it("rejects insecure remote API roots", () => {
    assert.throws(
      () => parseCliArguments(["screen", "alice", "--api-url", "http://example.com"]),
      /must use HTTPS/,
    );
  });

  it("validates an API root supplied by the environment", () => {
    assert.equal(
      validateApiUrl("https://github.example/api/v3", "GITHUB_API_URL"),
      "https://github.example/api/v3",
    );
    assert.throws(
      () => validateApiUrl("not-a-url", "GITHUB_API_URL"),
      /valid absolute URL/,
    );
  });

  it("rejects an unknown command", () => {
    assert.throws(() => parseCliArguments(["fetch", "alice"]), /Unknown command/);
  });
});
