"use client";

import { useState, useTransition } from "react";
import { changeRole } from "../../../app/admin/users/actions";
import { ActionLabel } from "../../shared/action-label";
import { useToast } from "../../shared/feedback";
import { roles, type Account } from "./roles";

export function RoleEditor({ user }: { user: Account }) {
  const [role, setRole] = useState<string>(user.role);
  const [pending, start] = useTransition();
  const notify = useToast();

  function confirm() {
    if (pending || role === user.role) return;
    start(async () => {
      const result = await changeRole(user.id, role);
      if (result.success) notify("success", result.success);
      else notify("error", result.error);
    });
  }

  return (
    <div className="grid gap-3 sm:w-72">
      <select
        className="auth-input capitalize"
        aria-label={"Role for " + user.email}
        value={role}
        disabled={pending}
        onChange={(event) => setRole(event.target.value)}
      >
        {roles.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
      {role !== user.role && (
        <div className="reveal-panel rounded-lg bg-campus-50 p-3 text-sm">
          <p role="status" className="wrap-anywhere">
            Change <strong>{user.email}</strong> from {user.role} to <strong>{role}</strong>?
            {" "}This signs them out of all sessions.
            {role === "admin" && " They will have full administrator access."}
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-4">
            <button className="room-button" disabled={pending} onClick={confirm}>
              <ActionLabel icon="check">{pending ? "Saving…" : "Confirm change"}</ActionLabel>
            </button>
            <button disabled={pending} onClick={() => setRole(user.role)}>
              <ActionLabel leading icon="back">Cancel</ActionLabel>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
