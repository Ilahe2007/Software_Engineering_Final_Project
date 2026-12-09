import Link from "next/link";

const sections = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/rooms", label: "Room catalog" },
  { href: "/admin/import", label: "Academic import" },
  { href: "/admin/schedule", label: "Schedule" },
  { href: "/admin/audit-log", label: "Audit log" },
];

export function AdminNavigation({ current }: { current: string }) {
  return (
    <nav
      aria-label="Administration"
      className="mb-6 flex flex-wrap gap-x-5 border-b border-ink/15"
    >
      {sections.map(({ href, label }) => (
        <Link
          key={href}
          href={href}
          aria-current={current === href ? "page" : undefined}
          className="border-b-2 border-transparent py-3 text-sm text-ink-secondary hover:text-campus-700 aria-[current=page]:border-campus-700 aria-[current=page]:font-semibold aria-[current=page]:text-campus-700"
        >
          {label}
        </Link>
      ))}
    </nav>
  );
}
