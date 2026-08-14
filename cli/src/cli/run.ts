import { readFile } from "node:fs/promises";

import { parseUsernames } from "../domain/usernames.js";
import { serializeResult } from "../output/serialize.js";
import { screenProfiles } from "../services/screen-profiles.js";
import { parseCliArguments, validateApiUrl } from "./arguments.js";
import { HELP } from "./help.js";
import { readRawInputs } from "./input.js";

export interface CliIO {
  stdin: NodeJS.ReadableStream & { isTTY?: boolean };
  stdout: NodeJS.WritableStream & { isTTY?: boolean };
  stderr: NodeJS.WritableStream & { isTTY?: boolean };
  env: NodeJS.ProcessEnv;
}

export async function runCli(args: string[], io: CliIO, signal?: AbortSignal): Promise<number> {
  try {
    const options = parseCliArguments(args);
    if (options.help) {
      io.stdout.write(HELP);
      return 0;
    }
    if (options.version) {
      io.stdout.write(`${await packageVersion()}\n`);
      return 0;
    }

    const rawInput = await readRawInputs(options.usernames, options.inputFiles, io.stdin);
    const usernames = parseUsernames(rawInput);
    if (usernames.length === 0) {
      throw new Error("No valid GitHub profiles were provided. Run with --help for usage.");
    }

    const token = options.token ?? io.env.GITHUB_TOKEN ?? io.env.GH_TOKEN;
    const environmentApiUrl = io.env.GITHUB_API_URL;
    const apiUrl = options.apiUrl ??
      (environmentApiUrl === undefined
        ? undefined
        : validateApiUrl(environmentApiUrl, "GITHUB_API_URL"));
    const showProgress = !options.quiet && io.stderr.isTTY === true;
    const result = await screenProfiles(usernames, {
      ...(token === undefined ? {} : { token }),
      ...(apiUrl === undefined ? {} : { baseUrl: apiUrl }),
      ...(options.concurrency === undefined ? {} : { concurrency: options.concurrency }),
      ...(options.maxRepositories === undefined
        ? {}
        : { maxRepositories: options.maxRepositories }),
      requestTimeoutMs: options.requestTimeoutMs,
      retries: options.retries,
      ...(signal === undefined ? {} : { signal }),
      ...(showProgress
        ? {
            onProgress: ({ completed, total, username, succeeded }) => {
              io.stderr.write(
                `[${completed}/${total}] @${username} ${succeeded ? "complete" : "failed"}\n`,
              );
            },
          }
        : {}),
    });

    io.stdout.write(`${serializeResult(result, options.format)}\n`);
    return result.errors.length === 0 ? 0 : 2;
  } catch (error) {
    if (signal?.aborted === true) {
      io.stderr.write("Cancelled.\n");
      return 130;
    }
    io.stderr.write(`Error: ${error instanceof Error ? error.message : String(error)}\n`);
    return 1;
  }
}

async function packageVersion(): Promise<string> {
  const packageJson = JSON.parse(
    await readFile(new URL("../../package.json", import.meta.url), "utf8"),
  ) as { version?: unknown };
  if (typeof packageJson.version !== "string") {
    throw new Error("Package version is missing.");
  }
  return packageJson.version;
}
