"use client";

import Link from "next/link";
import { useSlidingIndicator } from "../shared/motion";

const sections = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/rooms", label: "Room catalog" },
  { href: "/admin/import", label: "Academic import" },
  { href: "/admin/schedule", label: "Schedule" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/audit-log", label: "Audit log" },
];

export function AdminNavigation({ current }: { current: string }) {
  const { container, bar } = useSlidingIndicator<HTMLElement>(
    "nav-indicator:admin",
    current,
  );
  return (
    <nav
      ref={container}
      aria-label="Administration"
      className="relative flex flex-wrap gap-x-6 gap-y-2 border-b border-ink/15"
    >
      {sections.map(({ href, label }) => {
        const active = current === href;
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            className={
              "border-b-2 border-transparent py-3 text-sm " +
              (active
                ? "font-bold text-campus-700"
                : "font-normal text-ink-secondary hover:text-campus-700")
            }
          >
            {label}
          </Link>
        );
      })}
      <span
        ref={bar}
        aria-hidden="true"
        className="pointer-events-none absolute top-0 left-0 h-0.5 rounded-full bg-campus-700"
      />
    </nav>
  );
}
