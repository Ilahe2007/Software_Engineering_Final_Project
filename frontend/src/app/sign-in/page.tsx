import type { Metadata } from "next";
import { AuthForm } from "../../components/auth-form";
import { AuthPanel } from "../../components/auth-panel";
import { safeReturnPath } from "../../lib/return-path";

export const metadata: Metadata = { title: "Sign in" };

export default async function SignInPage({
  searchParams,
}: {
  searchParams: Promise<{
    next?: string | string[];
    registered?: string | string[];
  }>;
}) {
  const { next, registered } = await searchParams;
  return (
    <AuthPanel title="Sign in" description="Access your campus room bookings.">
      <AuthForm
        mode="sign-in"
        next={safeReturnPath(next)}
        registered={registered === "1"}
      />
    </AuthPanel>
  );
}
