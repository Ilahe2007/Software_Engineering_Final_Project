import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { AuthPanel } from "../components/auth-panel";
import { flaskAuthRequest, sessionCookieName } from "../lib/flask-auth";

export default async function Home() {
  const token = (await cookies()).get(sessionCookieName)?.value;
  if (!token) redirect("/rooms");

  const response = await flaskAuthRequest("me", {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect("/sign-in");

  const account = response?.ok ? await response.json().catch(() => null) : null;
  if (typeof account?.email !== "string") {
    return (
      <AuthPanel
        title="Session check unavailable"
        description="The account service could not be reached"
      >
        <Link
          href="/"
          className="mt-6 inline-block font-medium text-campus-700 underline underline-offset-3 transition-colors hover:text-campus-600"
        >
          Try again
        </Link>
      </AuthPanel>
    );
  }

  return (
    <AuthPanel title="Signed in" description="Your UniSpace session is active">
      <div className="mt-6 rounded-[10px] border border-ink/10 bg-campus-50 px-4 py-3">
        <p className="text-xs text-ink-muted">Account</p>
        <p className="mt-1 break-all font-mono text-sm font-medium text-campus-700">
          {account.email}
        </p>
      </div>
      <Link
        href="/rooms"
        className="mt-4 inline-block font-medium text-campus-700 underline"
      >
        Find a room
      </Link>
    </AuthPanel>
  );
}
