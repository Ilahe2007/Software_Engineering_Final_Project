"use client";
import Link from "next/link";
import { useRef, useState } from "react";

export function NavigationLinks({
  links,
  current,
}: {
  links: string[][];
  current: string;
}) {
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  return (
    <div
      className="contents"
      onKeyDown={(event) => {
        if (open && event.key === "Escape") {
          setOpen(false);
          toggle.current?.focus();
        }
      }}
    >
      <button
        type="button"
        ref={toggle}
        aria-expanded={open}
        aria-controls="main-links"
        className="flex min-h-10 items-center gap-2 rounded-lg border border-ink/15 px-3 text-sm font-medium md:hidden"
        onClick={() => setOpen(!open)}
      >
        Menu
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          className={"size-4 " + (open ? "rotate-180" : "")}
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path d="m3 6 5 5 5-5" />
        </svg>
      </button>
      <div
        id="main-links"
        className={
          (open ? "grid" : "hidden") +
          " w-full border-t border-ink/10 pt-1 md:flex md:w-auto md:gap-x-6 md:border-0 md:pt-0"
        }
      >
        {links.map(([href, label]) => (
          <Link
            key={href}
            href={href}
            onClick={() => setOpen(false)}
            aria-current={href === current ? "page" : undefined}
            className="py-3 text-sm text-ink-secondary underline-offset-4 hover:underline aria-[current=page]:font-semibold aria-[current=page]:text-campus-700 aria-[current=page]:underline md:py-2"
          >
            {label}
          </Link>
        ))}
      </div>
    </div>
  );
}
