import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

type AuthPanelProps = {
  title: string;
  description: string;
  children?: ReactNode;
};

export function AuthPanel({ title, description, children }: AuthPanelProps) {
  return (
    <div className="flex min-h-dvh flex-col bg-paper">
      <header className="mx-auto flex h-16 w-full max-w-6xl items-center px-6 sm:px-8">
        <Link
          href="/"
          className="inline-flex items-center gap-3 rounded-lg text-base font-medium tracking-[-0.01em] text-ink outline-offset-4 focus-visible:outline-2 focus-visible:outline-campus-700"
        >
          <Image src="/icon" alt="" width={32} height={32} unoptimized />
          UniSpace
        </Link>
      </header>

      <main className="flex flex-1 items-center justify-center px-6 py-8 sm:px-8 sm:py-12 [@media(max-height:760px)]:py-4">
        <section
          aria-labelledby="auth-title"
          className="w-full max-w-md rounded-2xl border border-ink/10 bg-white p-6 shadow-[0_1px_2px_rgba(0,0,0,0.04),0_8px_24px_rgba(0,0,0,0.04)] sm:p-8"
        >
          <h1
            id="auth-title"
            className="text-[2rem] leading-[1.15] font-medium tracking-[-0.02em] text-ink"
          >
            {title}
          </h1>
          <p className="mt-2 text-base leading-relaxed text-ink-secondary">
            {description}
          </p>
          {children}
        </section>
      </main>
    </div>
  );
}
