import { PageError } from "../../components/shared/feedback";
import { AccountNavigation } from "../../components/navigation/account-navigation";
import { redirect } from "next/navigation";
import { flaskAuthRequest, requireToken } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { DeleteAccount, PasswordForm, SignOut } from "../../components/profile/account-forms";

export const metadata = { title: "My account" };

export default async function Profile() {
  const token = await requireToken("/profile");
  const response = await flaskAuthRequest("me", {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", "/profile"));
  const account = response?.ok ? await response.json() : null;
  return (
    <>
      <AccountNavigation
        current="/profile"
        isAdmin={account?.role === "admin"}
      />
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-8 sm:py-12">
        <h1 className="text-4xl font-semibold tracking-tight">My account</h1>
        {account ? (
          <div className="flex max-w-xl flex-col gap-6">
            <section className="rounded-xl border border-ink/15 bg-white p-6">
              <dl className="grid grid-cols-[4rem_minmax(0,1fr)] items-baseline gap-x-4 gap-y-3 [&_dt]:text-sm [&_dt]:text-ink-secondary">
                <dt>Name</dt>
                <dd className="wrap-break-words text-xl font-medium">
                  {account.full_name}
                </dd>
                <dt>Email</dt>
                <dd className="break-all">{account.email}</dd>
                <dt>Role</dt>
                <dd className="capitalize">{account.role}</dd>
              </dl>
              <SignOut />
            </section>
            <PasswordForm />
            <DeleteAccount />
          </div>
        ) : (
          <PageError message="Could not load your account. Reload to try again." />
        )}
      </main>
    </>
  );
}
