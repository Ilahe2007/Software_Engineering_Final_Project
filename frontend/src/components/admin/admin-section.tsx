import { PageError } from "../shared/feedback";
import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { AccountNavigation } from "../navigation/account-navigation";
import { flaskAuthRequest, requireToken } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { AdminNavigation } from "./admin-navigation";

export async function AdminSection({
  path,
  title,
  children,
}: {
  path: string;
  title: string;
  children: ReactNode | ((adminId: number) => ReactNode);
}) {
  const token = await requireToken(path);
  const response = await flaskAuthRequest("me", {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", path));
  const account = response?.ok ? await response.json() : null;
  const isAdmin = account?.role === "admin";
  return (
    <>
      <AccountNavigation current="/admin" isAdmin={isAdmin} />
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 sm:px-5 sm:py-10">
        {isAdmin && <AdminNavigation current={path} />}
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
          {title}
        </h1>
        {isAdmin ? (
          typeof children === "function" ? children(account.id) : children
        ) : (
          <PageError
            message={
              account
                ? "Only administrators can access this page."
                : "Could not verify your account. Reload to try again."
            }
          />
        )}
      </main>
    </>
  );
}
