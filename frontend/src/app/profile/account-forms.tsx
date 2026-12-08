"use client";

import { useActionState } from "react";
import { changePassword, signOut } from "./actions";

export function SignOut() {
  const [error, action, pending] = useActionState(signOut, "");
  return <form action={action} className="mt-4 border-t border-ink/10 pt-2">
    <button disabled={pending} className="py-2 text-sm text-campus-700 underline underline-offset-4">{pending ? "Signing out…" : "Sign out"}</button>
    {error && <p role="alert">{error}</p>}
  </form>;
}

export function PasswordForm() {
  const [message, action, pending] = useActionState(changePassword, "");
  return <form action={action} className="mt-5 grid gap-4 rounded-xl border border-ink/15 bg-white p-6">
    <div><h2 className="text-xl font-semibold">Change password</h2>
    <p className="mt-1 text-sm text-ink-secondary">Changing your password signs out your other sessions.</p></div>
    <label className="grid gap-1">Current password<input className="auth-input" type="password" name="current_password" autoComplete="current-password" required/></label>
    <label className="grid gap-1">New password<input className="auth-input" type="password" name="new_password" autoComplete="new-password" required/></label>
    {message && <p role="status">{message}</p>}
    <button className="room-button justify-self-start" disabled={pending}>{pending ? "Saving…" : "Save password"}</button>
  </form>;
}
