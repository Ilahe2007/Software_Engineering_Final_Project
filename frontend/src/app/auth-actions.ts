"use server";

import { failure, type Feedback } from "../lib/feedback";
import { flaskAuthRequest, saveSession } from "../lib/flask-auth";
import { authPageHref, safeReturnPath } from "../lib/return-path";

const unavailable = {
  error: "The account service is unavailable. Try again in a moment.",
};

async function authenticate(
  endpoint: "login" | "register",
  form: FormData,
): Promise<Feedback> {
  const fields =
    endpoint === "login"
      ? ["email", "password"]
      : ["email", "password", "full_name", "admin_password"];
  const response = await flaskAuthRequest(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(
      Object.fromEntries(fields.map((key) => [key, form.get(key)])),
    ),
  }).catch(() => null);
  if (!response || response.status >= 500) return unavailable;
  if (!response.ok) {
    const result = await failure(
      response,
      fields,
      "Check your details and try again.",
    );
    if (response.status === 409 && result.error)
      return { errors: { email: result.error } };
    return result;
  }
  const next = safeReturnPath(form.get("next"));
  if (endpoint === "register")
    return {
      success: "Account created. Sign in to continue.",
      destination: authPageHref("/login", next),
    };
  const session = await response.json().catch(() => null);
  if (!session || !(await saveSession(session))) return unavailable;
  return { success: "Signed in", destination: next ?? "/rooms" };
}
export async function signIn(form: FormData) {
  return authenticate("login", form);
}
export async function register(form: FormData) {
  return authenticate("register", form);
}
