import type { ProfileFailure, ScreenedProfile, ScreeningResult } from "../domain/types.js";

export type OutputFormat = "csv" | "json" | "jsonl" | "table";

export function serializeResult(result: ScreeningResult, format: OutputFormat): string {
  switch (format) {
    case "json":
      return JSON.stringify(result, null, 2);
    case "jsonl":
      return serializeJsonLines(result);
    case "csv":
      return serializeCsv(result.profiles);
    case "table":
      return serializeTable(result.profiles, result.errors);
  }
}

function serializeJsonLines(result: ScreeningResult): string {
  return [
    ...result.profiles.map((profile) => JSON.stringify({ type: "profile", profile })),
    ...result.errors.map((error) => JSON.stringify({ type: "error", error })),
    JSON.stringify({
      type: "summary",
      schema_version: result.schema_version,
      generated_at: result.generated_at,
      summary: result.summary,
    }),
  ].join("\n");
}

const CSV_FIELDS = [
  "username",
  "name",
  "bio",
  "company",
  "location",
  "blog",
  "twitter",
  "public_repos",
  "followers",
  "following",
  "created_at",
  "avatar_url",
  "profile_url",
  "total_stars",
  "total_forks",
  "repo_count",
  "languages",
  "language_counts",
  "top_repos",
  "has_repos",
  "score",
] as const satisfies readonly (keyof ScreenedProfile)[];

function serializeCsv(profiles: ScreenedProfile[]): string {
  const rows = profiles.map((profile) =>
    CSV_FIELDS.map((field) => {
      const value = profile[field];
      return csvCell(typeof value === "object" ? JSON.stringify(value) : String(value));
    }).join(","),
  );
  return [CSV_FIELDS.join(","), ...rows].join("\n");
}

function csvCell(value: string): string {
  return /[",\r\n]/.test(value) ? `"${value.replaceAll('"', '""')}"` : value;
}

function serializeTable(profiles: ScreenedProfile[], errors: ProfileFailure[]): string {
  const rows = [
    ["USERNAME", "SCORE", "REPOS", "STARS", "FOLLOWERS", "LANGUAGES", "STATUS"],
    ...profiles.map((profile) => [
      profile.username,
      profile.score.toFixed(2),
      String(profile.repo_count),
      String(profile.total_stars),
      String(profile.followers),
      profile.languages.join(", ") || "-",
      "ok",
    ]),
    ...errors.map((error) => [error.username, "-", "-", "-", "-", "-", error.code]),
  ];
  const widths = rows[0]?.map((_, column) =>
    Math.min(40, Math.max(...rows.map((row) => row[column]?.length ?? 0))),
  ) ?? [];
  return rows
    .map((row) =>
      row
        .map((cell, column) => {
          const width = widths[column] ?? 0;
          return truncate(cell ?? "", width).padEnd(width);
        })
        .join("  "),
    )
    .join("\n");
}

function truncate(value: string, width: number): string {
  return value.length <= width ? value : `${value.slice(0, Math.max(0, width - 3))}...`;
}
