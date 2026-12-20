import type { Metadata } from "next";
import { AuthForm } from "../../components/auth/auth-form";
import { AuthPanel } from "../../components/auth/auth-panel";
import { safeReturnPath } from "../../lib/return-path";

export const metadata: Metadata = { title: "Sign in" };

export default async function SignInPage({
  searchParams,
}: {
  searchParams: Promise<{
    next?: string | string[];
  }>;
}) {
  const { next } = await searchParams;
  return (
    <AuthPanel title="Sign in" description="Access your campus room bookings.">
      <AuthForm mode="sign-in" next={safeReturnPath(next)} />
    </AuthPanel>
  );
}
