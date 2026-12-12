"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import {
  flaskAuthRequest,
  requireToken,
  saveSession,
  sessionCookieName,
} from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { failure, type Feedback } from "../../lib/feedback";

async function finish(success: string) {
  (await cookies()).delete(sessionCookieName);
  return { success, destination: "/login" };
}
export async function signOut(): Promise<Feedback> {
  const token = await requireToken("/profile");
  const response = await flaskAuthRequest("logout", {
    method: "POST",
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (!response?.ok && response?.status !== 401)
    return { error: "Could not sign out. Try again." };
  return finish("Signed out");
}

async function confirm(
  endpoint: "me" | "password",
  body: Record<string, FormDataEntryValue | null>,
): Promise<Feedback> {
  const token = await requireToken("/profile");
  const deleting = endpoint === "me";
  const response = await flaskAuthRequest(endpoint, {
    method: deleting ? "DELETE" : "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  }).catch(() => null);
  const login = authPageHref("/login", "/profile");
  if (!response)
    return {
      error:
        "Could not reach the account service. Check your account before retrying.",
    };
  if (response.status === 401) redirect(login);
  if (!response.ok) {
    const result = await failure(
      response,
      Object.keys(body),
      "Could not update your account. Try again.",
    );
    if (response.status === 403)
      return {
        errors: {
          [deleting ? "password" : "current_password"]:
            result.error ?? "Incorrect password.",
        },
      };
    return result;
  }
  if (deleting)
    return finish("Account deleted. Upcoming bookings were cancelled.");
  const session = await response.json().catch(() => null);
  if (!session || !(await saveSession(session))) redirect(login);
  return {
    success: "Password changed. You’re still signed in on this device.",
  };
}
export async function changePassword(form: FormData) {
  return confirm("password", {
    current_password: form.get("current_password"),
    new_password: form.get("new_password"),
  });
}
export async function deleteAccount(form: FormData): Promise<Feedback> {
  if (form.get("confirm") !== "on")
    return {
      errors: { confirm: "Confirm that you understand the consequences." },
    };
  return confirm("me", { password: form.get("password") });
}
