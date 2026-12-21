"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, type ReactNode } from "react";
import { RequirementRow } from "./requirement-row";
import {
  matchValue,
  reconcile,
  requirements,
  type Requirement,
} from "./requirements";

export function FilterPanel({
  query,
  expanded,
  summary,
  children,
  actions,
}: {
  query: string;
  expanded: boolean;
  summary: ReactNode;
  children: ReactNode;
  actions: ReactNode;
}) {
  const router = useRouter();
  const form = useRef<HTMLFormElement>(null);
  const [open, setOpen] = useState(expanded);
  const applied = requirements(new URLSearchParams(query));
  const [draft, setDraft] = useState(applied);
  const items = open ? draft : applied;
  const match = matchValue(draft);

  function update(next: Requirement[]) {
    if (open) {
      setDraft(next);
      return;
    }
    // Changes made from the results list apply immediately.
    const params = new URLSearchParams(query);
    for (const item of applied) params.delete(item.field);
    for (const item of next) params.append(item.field, item.value);
    params.delete("match");
    const value = matchValue(next);
    if (value) params.set("match", value);
    router.push("/rooms?" + params, { scroll: false });
  }

  function remove(index: number) {
    const item = items[index];
    const next = items.filter((_, i) => i !== index);
    if (open && form.current) {
      for (const field of form.current.elements) {
        if (
          !(
            field instanceof HTMLInputElement ||
            field instanceof HTMLSelectElement
          )
        )
          continue;
        if (field.name !== item.field) continue;
        if (field.type === "checkbox" && field instanceof HTMLInputElement) {
          if (field.value === item.value) field.checked = false;
        } else {
          field.value = next
            .filter((part) => part.field === item.field)
            .map((part) => part.value)
            .join(", ");
        }
      }
    }
    update(reconcile(items, next));
  }

  const row = items.length > 0 && (
    <RequirementRow
      items={items}
      toggle={(index) =>
        update(
          items.map((item, i) =>
            i === index ? { ...item, or: !item.or } : item,
          ),
        )
      }
      remove={remove}
    />
  );

  return (
    <form
      action="/rooms"
      ref={form}
      className="my-6 space-y-4"
      onReset={() => setDraft(applied)}
      onChange={(event) =>
        setDraft(
          reconcile(draft, requirements(new FormData(event.currentTarget))),
        )
      }
    >
      {match && <input type="hidden" name="match" value={match} />}
      <details
        open={open}
        onToggle={(event) => setOpen(event.currentTarget.open)}
        className="group rounded-xl border border-ink/15 bg-white"
      >
        {summary}
        <div className="space-y-5 border-t border-ink/10 p-4 sm:p-6">
          {children}
          {open && row}
          <p className="text-sm text-ink-secondary">
            {items.length < 2
              ? "Select two or more requirements to combine them with AND or OR."
              : "Tap AND or OR to switch. Choose any one option in each outlined group."}{" "}
            Date and time always apply.
          </p>
          {actions}
        </div>
      </details>
      {!open && row}
    </form>
  );
}
