import Image from "next/image";
import Link from "next/link";

const destinations = [
  ["/rooms", "Room finder"],
  ["/bookings", "My Bookings"],
  ["/notifications", "Notifications"],
  ["/profile", "My account"],
];

export function AccountNavigation({
  current,
  isAdmin = false,
}: {
  current: "/notifications" | "/profile" | "/admin";
  isAdmin?: boolean;
}) {
  const links = isAdmin ? [...destinations, ["/admin", "Admin"]] : destinations;
  return (
    <header className="border-b border-ink/15 bg-campus-50">
      <nav
        aria-label="Main navigation"
        className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-8 gap-y-2 px-5 py-3"
      >
        <Link href="/rooms" className="flex items-center gap-3 font-medium">
          <Image src="/icon" alt="" width={32} height={32} unoptimized />
          UniSpace
        </Link>
        <div className="flex flex-wrap gap-x-4 sm:gap-x-6">
          {links.map(([href, label]) => (
            <Link
              key={href}
              href={href}
              aria-current={href === current ? "page" : undefined}
              className="py-2 text-sm text-ink-secondary underline-offset-4 hover:underline aria-[current=page]:font-semibold aria-[current=page]:text-campus-700 aria-[current=page]:underline"
            >
              {label}
            </Link>
          ))}
        </div>
      </nav>
    </header>
  );
}
