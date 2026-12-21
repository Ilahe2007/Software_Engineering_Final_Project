"use client";

import { ActionLabel } from "../shared/action-label";
import Link from "next/link";
import { useState } from "react";
import { register, signIn } from "../../app/auth-actions";
import { useFeedback } from "../shared/feedback";
import { passwordGuide } from "../../lib/feedback";
import { authPageHref } from "../../lib/return-path";

type AuthFormProps = {
  mode: "sign-in" | "register";
  next?: string;
};

const fields = {
  admin_password: {
    label: "Admin password (optional)",
    type: "password",
    autoComplete: "off",
  },
  full_name: { label: "Full name", type: "text", autoComplete: "name" },
  email: { label: "Email", type: "email", autoComplete: "email" },
  password: {
    label: "Password",
    type: "password",
    autoComplete: "current-password",
  },
} as const;

export function AuthForm({ mode, next }: AuthFormProps) {
  const isRegister = mode === "register";
  const { submit, pending, errors } = useFeedback(
    isRegister ? register : signIn,
  );
  const [values, setValues] = useState({
    full_name: "",
    admin_password: "",
    email: "",
    password: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const fieldNames = isRegister
    ? (["full_name", "email", "password", "admin_password"] as const)
    : (["email", "password"] as const);

  return (
    <>
      <form
        method="post"
        onSubmit={submit}
        noValidate
        className="mt-6 space-y-5"
      >
        {next && <input type="hidden" name="next" value={next} />}
        {fieldNames.map((name) => {
          const field = fields[name];
          const error = errors[name];
          const isPassword = name === "password";
          const passwordGuidance = isPassword && isRegister;
          const describedBy =
            [
              passwordGuidance ? "password-guide" : null,
              name === "admin_password" ? "admin-guide" : null,
              error ? name + "-error" : null,
            ]
              .filter(Boolean)
              .join(" ") || undefined;

          return (
            <div key={name}>
              <label
                htmlFor={name}
                className="mb-2 block text-sm font-medium text-ink"
              >
                {field.label}
              </label>
              <div className="relative">
                <input
                  id={name}
                  name={name}
                  type={isPassword && showPassword ? "text" : field.type}
                  autoComplete={
                    passwordGuidance ? "new-password" : field.autoComplete
                  }
                  required={name !== "admin_password"}
                  value={values[name]}
                  onChange={(event) =>
                    setValues({ ...values, [name]: event.target.value })
                  }
                  aria-invalid={error ? true : undefined}
                  aria-describedby={describedBy}
                  className={isPassword ? "auth-input pr-12" : "auth-input"}
                />
                {isPassword && (
                  <button
                    type="button"
                    aria-controls={name}
                    aria-label={
                      showPassword ? "Hide password" : "Show password"
                    }
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-1 right-1 inline-flex w-10 items-center justify-center rounded-lg text-ink-secondary transition-colors hover:bg-campus-50 hover:text-campus-700 focus-visible:outline-2 focus-visible:outline-campus-700"
                  >
                    {showPassword ? (
                      <svg
                        aria-hidden="true"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth={1.5}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="size-4.5"
                      >
                        <path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49" />
                        <path d="M14.084 14.158a3 3 0 0 1-4.242-4.242" />
                        <path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143" />
                        <path d="m2 2 20 20" />
                      </svg>
                    ) : (
                      <svg
                        aria-hidden="true"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth={1.5}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="size-4.5"
                      >
                        <path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" />
                        <circle cx="12" cy="12" r="3" />
                      </svg>
                    )}
                  </button>
                )}
              </div>
              {passwordGuidance && (
                <p
                  id="password-guide"
                  className="mt-2 text-sm leading-relaxed text-ink-secondary"
                >
                  {passwordGuide}
                </p>
              )}
              {name === "admin_password" && (
                <p id="admin-guide" className="mt-2 text-sm text-ink-secondary">
                  Leave blank to register as a student.
                </p>
              )}
              {error && (
                <p
                  id={name + "-error"}
                  className="mt-2 text-sm leading-relaxed font-medium text-red-800"
                  role="alert"
                >
                  {error}
                </p>
              )}
            </div>
          );
        })}
        <button
          type="submit"
          disabled={pending}
          className="w-full rounded-[10px] bg-campus-700 px-4 py-3 text-base font-medium text-white transition-colors hover:bg-campus-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-campus-700 disabled:cursor-wait disabled:opacity-70"
        >
          <ActionLabel icon={isRegister ? "add" : "next"}>
            {isRegister
              ? pending
                ? "Creating account…"
                : "Create account"
              : pending
                ? "Signing in…"
                : "Sign in"}
          </ActionLabel>
        </button>
      </form>
      <p className="mt-6 border-t border-ink/8 pt-5 text-center text-sm text-ink-secondary">
        {isRegister ? "Already have an account?" : "New to UniSpace?"}{" "}
        <Link
          href={authPageHref(isRegister ? "/login" : "/register", next)}
          className="rounded font-medium text-campus-700 underline underline-offset-3 transition-colors hover:text-campus-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-campus-700"
        >
          {isRegister ? "Sign in" : "Create an account"}
        </Link>
      </p>
    </>
  );
}
