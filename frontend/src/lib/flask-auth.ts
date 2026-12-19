import { cookies, headers } from "next/headers";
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

// The browser's IP as reported by the hosting proxy in front of this server.
// x-real-ip is set by the proxy itself; in x-forwarded-for only the last entry
// is added by the proxy, earlier entries can be sent by the client.
async function visitorIp(): Promise<string | null> {
  const incoming = await headers();
  const realIp = incoming.get("x-real-ip")?.trim();
  if (realIp) return realIp;
  const lastHop = incoming.get("x-forwarded-for")?.split(",").pop()?.trim();
  return lastHop || null;
}

// Flask limits login, register and password attempts per IP. All requests come
// from this server, so it passes the visitor's IP on, together with a secret
// that only this server and Flask know. Without FLASK_PROXY_SECRET nothing is
// added and Flask counts this server's own IP.
async function forwardedFor(): Promise<Record<string, string>> {
  const secret = process.env.FLASK_PROXY_SECRET;
  const ip = secret ? await visitorIp() : null;
  return secret && ip ? { "X-Proxy-Secret": secret, "X-Client-IP": ip } : {};
}

export async function flaskAuthRequest(
  endpoint: "login" | "register" | "me" | "logout" | "password",
  init: RequestInit = {},
): Promise<Response> {
  const origin = process.env.FLASK_API_ORIGIN || "http://127.0.0.1:5000";
  const url = new URL("/api/v1/auth/" + endpoint, origin);
  const forwarded = await forwardedFor();
  const requestHeaders = new Headers(init.headers);
  for (const [name, value] of Object.entries(forwarded)) requestHeaders.set(name, value);

  return fetch(url, {
    ...init,
    headers: requestHeaders,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
}
