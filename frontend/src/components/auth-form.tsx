"use client";

import Link from "next/link";
import { useActionState, useEffect, useRef, useState } from "react";
import { register, signIn, type AuthFormState } from "../app/auth-actions";
import { authPageHref } from "../lib/return-path";

type AuthFormProps = {
  mode: "sign-in" | "register";
  next?: string;
  registered?: boolean;
};

const initialState: AuthFormState = {};
const fields = {
  full_name: { label: "Full name", type: "text", autoComplete: "name" },
  email: { label: "Email", type: "email", autoComplete: "email" },
  password: {
    label: "Password",
    type: "password",
    autoComplete: "current-password",
  },
} as const;

export function AuthForm({ mode, next, registered = false }: AuthFormProps) {
  const isRegister = mode === "register";
  const [state, action, pending] = useActionState(
    isRegister ? register : signIn,
    initialState,
  );
  const [values, setValues] = useState({
    full_name: "",
    email: "",
    password: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const fieldNames = isRegister
    ? (["full_name", "email", "password"] as const)
    : (["email", "password"] as const);

  useEffect(() => {
    if (state.errors)
      formRef.current
        ?.querySelector<HTMLInputElement>('[aria-invalid="true"]')
        ?.focus();
  }, [state]);

  return (
    <>
      <form ref={formRef} action={action} noValidate className="mt-6 space-y-5">
        {next && <input type="hidden" name="next" value={next} />}
        {registered && !state.message && !state.errors && (
          <p
            role="status"
            className="rounded-[10px] bg-campus-50 px-4 py-3 text-sm font-medium text-campus-700"
          >
            Account created. Sign in to continue
          </p>
        )}
        {state.message && (
          <p
            role="alert"
            className="rounded-[10px] border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
          >
            {state.message}
          </p>
        )}
        {fieldNames.map((name) => {
          const field = fields[name];
          const error = state.errors?.[name];
          const isPassword = name === "password";
          const passwordGuidance = isPassword && isRegister;
          const describedBy =
            [
              passwordGuidance ? "password-guide" : null,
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
                  required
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
                  Use 10–128 characters. Avoid common passwords and your email
                  address.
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
          {isRegister
            ? pending
              ? "Creating account…"
              : "Create account"
            : pending
              ? "Signing in…"
              : "Sign in"}
        </button>
      </form>
      <p className="mt-6 border-t border-ink/8 pt-5 text-center text-sm text-ink-secondary">
        {isRegister ? "Already have an account?" : "New to UniSpace?"}{" "}
        <Link
          href={authPageHref(isRegister ? "/sign-in" : "/register", next)}
          className="rounded font-medium text-campus-700 underline underline-offset-3 transition-colors hover:text-campus-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-campus-700"
        >
          {isRegister ? "Sign in" : "Create an account"}
        </Link>
      </p>
    </>
  );
}
