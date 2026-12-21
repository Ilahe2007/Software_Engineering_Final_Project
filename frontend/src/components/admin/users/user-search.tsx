"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ActionLabel } from "../../shared/action-label";
import { roles } from "./roles";

export function UserSearch({
  initialQuery,
  initialRole,
}: {
  initialQuery: string;
  initialRole: string;
}) {
  const router = useRouter();
  const [query, setQuery] = useState(initialQuery);
  const [role, setRole] = useState(initialRole);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  function search(text: string, selectedRole: string) {
    window.clearTimeout(timer.current);
    const filters = new URLSearchParams();
    if (text.trim()) filters.set("q", text.trim());
    if (selectedRole) filters.set("role", selectedRole);
    const url = filters.size ? "/admin/users?" + filters : "/admin/users";
    router.replace(url, { scroll: false });
  }

  return (
    <form
      action="/admin/users"
      className="flex flex-wrap items-end gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        search(query, role);
      }}
    >
      <label className="grid min-w-0 flex-[1_1_16rem] gap-1 text-sm">
        Name or email
        <input
          type="search"
          name="q"
          className="auth-input"
          value={query}
          onChange={(event) => {
            const text = event.target.value;
            setQuery(text);
            window.clearTimeout(timer.current);
            timer.current = window.setTimeout(() => search(text, role), 500);
          }}
        />
      </label>
      <label className="grid gap-1 text-sm">
        Role
        <select
          name="role"
          className="auth-input capitalize"
          value={role}
          onChange={(event) => {
            setRole(event.target.value);
            search(query, event.target.value);
          }}
        >
          <option value="">All roles</option>
          {roles.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <button className="room-button">
        <ActionLabel icon="search">Search</ActionLabel>
      </button>
      {(query || role) && (
        <button
          type="button"
          className="p-3 text-campus-700 underline underline-offset-4"
          onClick={() => {
            setQuery("");
            setRole("");
            search("", "");
          }}
        >
          <ActionLabel leading icon="refresh">
            Clear
          </ActionLabel>
        </button>
      )}
    </form>
  );
}
