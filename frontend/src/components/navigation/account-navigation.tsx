import { cookies } from "next/headers";
import { flaskAuthRequest, sessionCookieName } from "../../lib/flask-auth";
import { NavigationLinks } from "./navigation-links";
import Image from "next/image";
import Link from "next/link";

const destinations = [
  ["/rooms", "Room finder"],
  ["/bookings", "My Bookings"],
  ["/notifications", "Notifications"],
  ["/profile", "My account"],
];

export async function AccountNavigation({
  current,
  isAdmin,
}: {
  current: "/rooms" | "/bookings" | "/notifications" | "/profile" | "/admin";
  isAdmin?: boolean;
}) {
  const token = (await cookies()).get(sessionCookieName)?.value;
  let signedIn = !!token;
  if (token && isAdmin === undefined) {
    const response = await flaskAuthRequest("me", {
      headers: { Authorization: "Bearer " + token },
    }).catch(() => null);
    if (response?.status === 401) signedIn = false;
    if (response?.ok) isAdmin = (await response.json()).role === "admin";
  }
  const links = !signedIn
    ? [
        ["/login", "Sign in"],
        ["/register", "Sign up"],
      ]
    : isAdmin
      ? [...destinations, ["/admin", "Admin"]]
      : destinations;
  return (
    <header className="border-b border-ink/15 bg-campus-50">
      <nav
        aria-label="Main navigation"
        className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-1 px-5 py-3"
      >
        <Link href="/rooms" className="flex items-center gap-3 font-medium">
          <Image src="/icon" alt="" width={32} height={32} unoptimized />
          UniSpace
        </Link>
        <NavigationLinks links={links} current={current} />
      </nav>
    </header>
  );
}
