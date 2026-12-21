"use client";

import { ActionLabel } from "../shared/action-label";
import { useState } from "react";
import { FieldError, useFeedback } from "../shared/feedback";
import { fieldProps, passwordGuide } from "../../lib/feedback";
import { changePassword, deleteAccount, signOut } from "../../app/profile/actions";

export function SignOut() {
  const { submit, pending } = useFeedback(signOut);
  return (
    <form
      method="post"
      onSubmit={submit}
      className="mt-4 border-t border-ink/10 pt-2"
    >
      <button
        className="py-2 text-sm text-campus-700 underline underline-offset-4"
        disabled={pending}
      >
        <ActionLabel leading icon="logout">{pending ? "Signing out…" : "Sign out"}</ActionLabel>
      </button>
    </form>
  );
}

function PasswordField({
  name,
  label,
  error,
}: {
  name: string;
  label: string;
  error?: string;
}) {
  const fresh = name === "new_password";
  return (
    <div className="grid gap-1">
      <label className="text-sm font-medium" htmlFor={name}>
        {label}
      </label>
      <input
        className="auth-input"
        type="password"
        name={name}
        id={name}
        autoComplete={fresh ? "new-password" : "current-password"}
        required
        {...fieldProps(name, error, fresh ? "password-guide" : undefined)}
      />
      <FieldError name={name} message={error} />
      {fresh && (
        <p id="password-guide" className="text-sm text-ink-secondary">
          {passwordGuide} Choose a different password from your current one.
        </p>
      )}
    </div>
  );
}

export function PasswordForm() {
  const { submit, pending, errors } = useFeedback(changePassword);
  return (
    <form
      method="post"
      noValidate
      onSubmit={submit}
      className="grid gap-4 rounded-xl border border-ink/15 bg-white p-6"
    >
      <div>
        <h2 className="text-xl font-semibold">Change password</h2>
        <p className="mt-1 text-sm text-ink-secondary">
          Changing your password signs out your other sessions.
        </p>
      </div>
      <PasswordField
        name="current_password"
        label="Current password"
        error={errors.current_password}
      />
      <PasswordField
        name="new_password"
        label="New password"
        error={errors.new_password}
      />
      <button className="room-button justify-self-start" disabled={pending}>
        <ActionLabel icon="check">{pending ? "Saving…" : "Save password"}</ActionLabel>
      </button>
    </form>
  );
}

export function DeleteAccount() {
  const [open, setOpen] = useState(false);
  return (
    <section className="border-t border-ink/15 pt-4">
      {open ? (
        <ConfirmDeletion close={() => setOpen(false)} />
      ) : (
        <button
          className="py-2 text-sm text-red-800 underline underline-offset-4"
          onClick={() => setOpen(true)}
        >
          <ActionLabel leading icon="trash">Delete account</ActionLabel>
        </button>
      )}
    </section>
  );
}
function ConfirmDeletion({ close }: { close: () => void }) {
  const { submit, pending, errors } = useFeedback(deleteAccount);
  return (
    <form
      method="post"
      noValidate
      onSubmit={submit}
      className="reveal-panel grid gap-4 rounded-xl border border-red-200 bg-white p-6"
    >
      <h2 className="text-xl font-semibold">Delete account?</h2>
      <p>
        This removes your name and email, cancels upcoming bookings and signs
        you out everywhere. Past bookings and audit records are kept.
      </p>
      <PasswordField
        name="password"
        label="Confirm your password"
        error={errors.password}
      />
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          name="confirm"
          required
          {...fieldProps("confirm", errors.confirm)}
        />{" "}
        I understand this cannot be undone.
      </label>
      <FieldError name="confirm" message={errors.confirm} />
      <div className="flex flex-wrap gap-4">
        <button
          className="rounded-lg bg-red-800 px-4 py-3 text-white"
          disabled={pending}
        >
          <ActionLabel icon="trash">{pending ? "Deleting…" : "Delete my account"}</ActionLabel>
        </button>
        <button type="button" onClick={close} disabled={pending}>
          <ActionLabel leading icon="back">Keep account</ActionLabel>
        </button>
      </div>
    </form>
  );
}
