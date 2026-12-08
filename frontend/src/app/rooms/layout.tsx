import Link from "next/link";
import Image from "next/image";
import { cookies } from "next/headers";
import { sessionCookieName } from "../../lib/flask-auth";
import type { ReactNode } from "react";

export default async function RoomsLayout({
  children,
}: {
  children: ReactNode;
}) {
  const signedIn = (await cookies()).has(sessionCookieName);
  return (
    <div className="min-h-screen">
      <header className="border-b border-campus-700/20 bg-campus-50">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <Link
            href="/rooms"
            className="flex items-center gap-3 font-medium text-ink"
          >
            <Image src="/icon" alt="" width={32} height={32} unoptimized />
            UniSpace
          </Link>
          <div className="flex items-center gap-4 text-sm">
          {signedIn && <Link className="underline underline-offset-4" href="/notifications">Notifications</Link>}
          <Link
            href={signedIn ? "/profile" : "/login"}
            className="text-sm underline underline-offset-4"
          >
            {signedIn ? "My account" : "Sign in"}
          </Link>
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-8 sm:py-12">{children}</main>
    </div>
  );
}
