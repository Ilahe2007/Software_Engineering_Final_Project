"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { flaskAuthRequest, sessionCookieName } from "../lib/flask-auth";
import { authPageHref, safeReturnPath } from "../lib/return-path";

const authFields = ["full_name", "email", "password"] as const;
type AuthField = (typeof authFields)[number];

export type AuthFormState = {
  message?: string;
  errors?: Partial<Record<AuthField, string>>;
};

type FlaskAuthResponse = {
  message?: string;
  details?: Partial<Record<AuthField, string>>;
  access_token?: string;
  expires_in?: number;
};

const unavailable: AuthFormState = {
  message: "The account service is unavailable. Try again in a moment.",
};

async function submitAuthForm(
  endpoint: "login" | "register",
  fields: readonly AuthField[],
  form: FormData,
) {
  const body = Object.fromEntries(
    fields.map((field) => {
      const value = form.get(field);
      return [field, typeof value === "string" ? value : ""];
    }),
  );

  try {
    const response = await flaskAuthRequest(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!data || typeof data !== "object") return null;
    return { response, data: data as FlaskAuthResponse };
  } catch {
    return null;
  }
}

function formError(data: FlaskAuthResponse, fallback: string): AuthFormState {
  const errors: AuthFormState["errors"] = {};
  for (const field of authFields) {
    const message = data.details?.[field];
    if (typeof message === "string") errors[field] = message;
  }
  if (Object.keys(errors).length) return { errors };

  return {
    message: typeof data.message === "string" ? data.message : fallback,
  };
}

export async function signIn(
  _previousState: AuthFormState,
  form: FormData,
): Promise<AuthFormState> {
  const result = await submitAuthForm("login", ["email", "password"], form);
  if (!result || result.response.status >= 500) return unavailable;

  const { response, data } = result;
  if (!response.ok)
    return formError(data, "Sign in failed. Check your details and try again.");

  const { access_token: token, expires_in: maxAge } = data;
  if (
    typeof token !== "string" ||
    !token ||
    typeof maxAge !== "number" ||
    !Number.isSafeInteger(maxAge) ||
    maxAge < 1
  ) {
    return unavailable;
  }

  (await cookies()).set(sessionCookieName, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge,
  });
  redirect(safeReturnPath(form.get("next")) ?? "/");
}

export async function register(
  _previousState: AuthFormState,
  form: FormData,
): Promise<AuthFormState> {
  const result = await submitAuthForm("register", authFields, form);
  if (!result || result.response.status >= 500) return unavailable;

  const { response, data } = result;
  if (response.status === 409) {
    return {
      errors: {
        email: data.message ?? "An account with this email already exists.",
      },
    };
  }
  if (!response.ok)
    return formError(data, "We couldn’t create your account. Try again.");

  redirect(authPageHref("/sign-in", safeReturnPath(form.get("next")), true));
}
