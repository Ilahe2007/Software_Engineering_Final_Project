export const sessionCookieName = "campus_rooms_session";

export function flaskAuthRequest(
  endpoint: "login" | "register" | "me",
  init: RequestInit = {},
): Promise<Response> {
  const origin = process.env.FLASK_API_ORIGIN || "http://127.0.0.1:5000";
  const url = new URL("/api/v1/auth/" + endpoint, origin);

  return fetch(url, {
    ...init,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
}
