import { parseArgs } from "node:util";

import type { OutputFormat } from "../output/serialize.js";

export interface CliArguments {
  apiUrl?: string;
  concurrency?: number;
  format: OutputFormat;
  help: boolean;
  inputFiles: string[];
  maxRepositories?: number;
  quiet: boolean;
  requestTimeoutMs: number;
  retries: number;
  token?: string;
  usernames: string[];
  version: boolean;
}

const FORMATS = new Set<OutputFormat>(["csv", "json", "jsonl", "table"]);

export function parseCliArguments(args: string[]): CliArguments {
  const parsed = parseArgs({
    args,
    allowPositionals: true,
    strict: true,
    options: {
      "api-url": { type: "string" },
      concurrency: { type: "string", short: "c" },
      format: { type: "string", short: "f", default: "json" },
      help: { type: "boolean", short: "h", default: false },
      input: { type: "string", short: "i", multiple: true, default: [] },
      "max-repos": { type: "string" },
      quiet: { type: "boolean", short: "q", default: false },
      retries: { type: "string", default: "3" },
      timeout: { type: "string", default: "15000" },
      token: { type: "string" },
      version: { type: "boolean", short: "v", default: false },
    },
  });

  const positionals = [...parsed.positionals];
  if (positionals[0] === "screen") {
    positionals.shift();
  } else if (positionals.length > 0 && !parsed.values.help && !parsed.values.version) {
    throw new Error(`Unknown command "${positionals[0]}". Expected "screen".`);
  }

  const rawFormat = parsed.values.format ?? "json";
  if (!FORMATS.has(rawFormat as OutputFormat)) {
    throw new Error(`Invalid format "${rawFormat}". Expected json, jsonl, csv, or table.`);
  }

  const rawApiUrl = parsed.values["api-url"];
  if (rawApiUrl !== undefined) {
    validateApiUrl(rawApiUrl, "--api-url");
  }

  return {
    ...(rawApiUrl === undefined ? {} : { apiUrl: rawApiUrl }),
    ...(parsed.values.concurrency === undefined
      ? {}
      : { concurrency: positiveInteger(parsed.values.concurrency, "concurrency", 25) }),
    format: rawFormat as OutputFormat,
    help: parsed.values.help ?? false,
    inputFiles: parsed.values.input ?? [],
    ...(parsed.values["max-repos"] === undefined
      ? {}
      : { maxRepositories: positiveInteger(parsed.values["max-repos"], "max-repos") }),
    quiet: parsed.values.quiet ?? false,
    requestTimeoutMs: positiveInteger(parsed.values.timeout ?? "15000", "timeout"),
    retries: nonNegativeInteger(parsed.values.retries ?? "3", "retries", 10),
    ...(parsed.values.token === undefined ? {} : { token: parsed.values.token }),
    usernames: positionals,
    version: parsed.values.version ?? false,
  };
}

export function validateApiUrl(value: string, source: string): string {
  let apiUrl: URL;
  try {
    apiUrl = new URL(value);
  } catch {
    throw new Error(`${source} must be a valid absolute URL.`);
  }
  if (apiUrl.protocol !== "https:" && !isLoopbackHttp(apiUrl)) {
    throw new Error(`${source} must use HTTPS unless it targets a loopback address.`);
  }
  return value;
}

function isLoopbackHttp(url: URL): boolean {
  return url.protocol === "http:" && ["127.0.0.1", "::1", "localhost"].includes(url.hostname);
}

function positiveInteger(value: string, name: string, maximum?: number): number {
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed) || parsed < 1 || (maximum !== undefined && parsed > maximum)) {
    const upperBound = maximum === undefined ? "" : ` and no greater than ${maximum}`;
    throw new Error(`--${name} must be a positive integer${upperBound}.`);
  }
  return parsed;
}

function nonNegativeInteger(value: string, name: string, maximum: number): number {
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed) || parsed < 0 || parsed > maximum) {
    throw new Error(`--${name} must be an integer from 0 to ${maximum}.`);
  }
  return parsed;
}
