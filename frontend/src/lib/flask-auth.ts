import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { authPageHref } from "./return-path";

export const sessionCookieName = "campus_rooms_session";

export async function requireToken(path: string) {
  const token = (await cookies()).get(sessionCookieName)?.value;
  if (!token) redirect(authPageHref("/login", path));
  return token;
}

export async function saveSession(data: { access_token?: string; expires_in?: number }) {
  const { access_token: token, expires_in: maxAge } = data;
  if (!token || typeof token !== "string" || typeof maxAge !== "number" || !Number.isSafeInteger(maxAge) || maxAge < 1) return false;
  (await cookies()).set(sessionCookieName, token, {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge,
  });
  return true;
}

export function flaskAuthRequest(
  endpoint: "login" | "register" | "me" | "logout" | "password",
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
