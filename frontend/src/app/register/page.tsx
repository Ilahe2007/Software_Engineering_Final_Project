import type { Metadata } from "next";
import { AuthForm } from "../../components/auth/auth-form";
import { AuthPanel } from "../../components/auth/auth-panel";
import { safeReturnPath } from "../../lib/return-path";

export const metadata: Metadata = { title: "Create an account" };

export default async function RegisterPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string | string[] }>;
}) {
  const { next } = await searchParams;
  return (
    <AuthPanel
      title="Create an account"
      description="Set up your account to book campus rooms."
    >
      <AuthForm mode="register" next={safeReturnPath(next)} />
    </AuthPanel>
  );
}
