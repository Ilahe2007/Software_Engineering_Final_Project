import { AccountNavigation } from "../../components/navigation/account-navigation";
import type { ReactNode } from "react";

export default async function RoomsLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen">
      <AccountNavigation current="/rooms" />
      <main className="mx-auto max-w-6xl px-5 py-8 sm:py-12">{children}</main>
    </div>
  );
}
