const GITHUB_USERNAME = /^[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}$/;

const GITHUB_URL =
  /(?:https?:\/\/)?(?:www\.)?github\.com\/([a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38})/i;

const NON_USER_PATHS = new Set([
  "about",
  "account",
  "blog",
  "collections",
  "contact",
  "customer-stories",
  "enterprise",
  "events",
  "explore",
  "features",
  "gist",
  "issues",
  "join",
  "login",
  "logout",
  "marketplace",
  "new",
  "notifications",
  "organizations",
  "orgs",
  "pricing",
  "pulls",
  "search",
  "security",
  "settings",
  "site",
  "sponsors",
  "stars",
  "topics",
  "trending",
  "users",
  "watchings",
]);

export function extractUsername(raw: string): string | undefined {
  let value = raw.trim();
  if (value.length === 0) {
    return undefined;
  }

  const urlMatch = GITHUB_URL.exec(value);
  const urlCandidate = urlMatch?.[1];
  if (urlCandidate !== undefined) {
    return NON_USER_PATHS.has(urlCandidate.toLowerCase()) ? undefined : urlCandidate;
  }

  value = value.replace(/^[<>"'()[\]{}.,;]+|[<>"'()[\]{}.,;]+$/g, "");
  if (value.startsWith("@")) {
    value = value.slice(1);
  }

  const candidate = value.split(/[/?#]/, 1)[0]?.trim();
  return candidate !== undefined && GITHUB_USERNAME.test(candidate) ? candidate : undefined;
}

export function parseUsernames(input: string): string[] {
  const unique = new Set<string>();
  for (const item of input.replaceAll(",", "\n").split("\n")) {
    const username = extractUsername(item);
    if (username !== undefined) {
      unique.add(username);
    }
  }
  return [...unique];
}
