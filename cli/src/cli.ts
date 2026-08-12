#!/usr/bin/env node

import { runCli } from "./cli/run.js";

const controller = new AbortController();
process.once("SIGINT", () => controller.abort(new Error("SIGINT")));
process.once("SIGTERM", () => controller.abort(new Error("SIGTERM")));

process.exitCode = await runCli(
  process.argv.slice(2),
  { stdin: process.stdin, stdout: process.stdout, stderr: process.stderr, env: process.env },
  controller.signal,
);
