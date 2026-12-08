"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { flaskAuthRequest, requireToken, saveSession, sessionCookieName } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { apiMessage } from "../../lib/rooms";

export async function signOut() {
  const token = await requireToken("/profile");
  const response = await flaskAuthRequest("logout", {
    method: "POST", headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (!response?.ok && response?.status !== 401) return "Sign out failed. Please try again.";
  (await cookies()).delete(sessionCookieName);
  redirect("/login");
}

export async function changePassword(previous: string, form: FormData) {
  const token = await requireToken("/profile");
  const response = await flaskAuthRequest("password", {
    method: "POST",
    headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
    body: JSON.stringify({ current_password: form.get("current_password"), new_password: form.get("new_password") }),
  }).catch(() => null);
  if (!response) return "Could not reach the account service. Please try again.";
  if (response.status === 401) redirect(authPageHref("/login", "/profile"));
  if (!response.ok) return apiMessage(response);
  if (!(await saveSession(await response.json()))) redirect(authPageHref("/login", "/profile"));
  return "Password changed. You’re still signed in on this device.";
}
