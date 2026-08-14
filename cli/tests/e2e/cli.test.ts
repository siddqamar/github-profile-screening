import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer, type Server } from "node:http";
import { fileURLToPath } from "node:url";
import { after, before, describe, it } from "node:test";

describe("gh-profile-screen executable", () => {
  let server: Server;
  let baseUrl: string;

  before(async () => {
    server = createServer((request, response) => {
      response.setHeader("content-type", "application/json");
      if (request.url === "/users/alice") {
        response.end(
          JSON.stringify({
            name: "Alice",
            bio: "CLI builder",
            company: null,
            location: "Earth",
            blog: "",
            twitter_username: null,
            public_repos: 1,
            followers: 20,
            following: 2,
            created_at: "2020-01-01T00:00:00Z",
            avatar_url: "https://example.com/alice.png",
            html_url: "https://github.com/alice",
          }),
        );
        return;
      }
      if (request.url?.startsWith("/users/alice/repos?") === true) {
        response.end(
          JSON.stringify([
            {
              name: "cli",
              description: "A CLI",
              stargazers_count: 10,
              forks_count: 2,
              language: "TypeScript",
              html_url: "https://github.com/alice/cli",
              topics: ["cli"],
              updated_at: "2026-01-01T00:00:00Z",
            },
          ]),
        );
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

  it("runs the built executable and emits clean JSON", async () => {
    const result = await runCli(["screen", "alice", "--api-url", baseUrl, "--retries", "0"]);
    assert.equal(result.code, 0, result.stderr);
    assert.equal(result.stderr, "");
    const payload = JSON.parse(result.stdout);
    assert.equal(payload.schema_version, "1.0");
    assert.equal(payload.profiles[0].username, "alice");
    assert.equal(payload.profiles[0].languages[0], "TypeScript");
    assert.equal(payload.summary.succeeded, 1);
  });

  it("returns exit code two with structured partial failures", async () => {
    const result = await runCli(["screen", "missing", "--api-url", baseUrl, "--retries", "0"]);
    assert.equal(result.code, 2, result.stderr);
    const payload = JSON.parse(result.stdout);
    assert.equal(payload.errors[0].code, "not_found");
    assert.equal(payload.summary.failed, 1);
  });

  it("accepts redirected stdin and emits JSON Lines", async () => {
    const result = await runCli(
      ["screen", "--api-url", baseUrl, "--retries", "0", "--format", "jsonl"],
      "@alice\n",
    );
    assert.equal(result.code, 0, result.stderr);
    const records = result.stdout.trim().split("\n").map((line) => JSON.parse(line));
    assert.equal(records[0].type, "profile");
    assert.equal(records[1].type, "summary");
  });
});

async function runCli(
  args: string[],
  input?: string,
): Promise<{ code: number; stdout: string; stderr: string }> {
  const executable = fileURLToPath(new URL("../../../dist/cli.js", import.meta.url));
  const child = spawn(process.execPath, [executable, ...args], {
    stdio: [input === undefined ? "ignore" : "pipe", "pipe", "pipe"],
    windowsHide: true,
  });
  let stdout = "";
  let stderr = "";
  const childStdout = child.stdout;
  const childStderr = child.stderr;
  if (childStdout === null || childStderr === null) {
    throw new Error("CLI child process pipes were not created.");
  }
  childStdout.setEncoding("utf8");
  childStderr.setEncoding("utf8");
  childStdout.on("data", (chunk: string) => {
    stdout += chunk;
  });
  childStderr.on("data", (chunk: string) => {
    stderr += chunk;
  });
  if (input !== undefined && child.stdin !== null) {
    child.stdin.end(input);
  }
  const code = await new Promise<number>((resolve, reject) => {
    child.once("error", reject);
    child.once("exit", (exitCode) => resolve(exitCode ?? 1));
  });
  return { code, stdout, stderr };
}
