const localOrigin = "https://campus-rooms.invalid";

export function safeReturnPath(value: unknown): string | undefined {
  if (typeof value !== "string" || value.length > 2048) {
    return undefined;
  }

  // Accept normal frontend route segments before parsing the query and fragment.
  const [pathname] = value.split(/[?#]/, 1);
  if (!/^\/(?:[a-z0-9_-]+\/)*[a-z0-9_-]*$/i.test(pathname)) {
    return undefined;
  }
  if (/^\/(?:api|_next|login|sign-in|register)(?:\/|$)/i.test(pathname)) {
    return undefined;
  }

  const target = new URL(value, localOrigin);
  return target.pathname + target.search + target.hash;
}

export function authPageHref(
  path: "/login" | "/sign-in" | "/register",
  next?: string,
  registered = false,
): string {
  const params = new URLSearchParams();
  if (next) params.set("next", next);
  if (registered) params.set("registered", "1");
  return params.size ? path + "?" + params.toString() : path;
}
