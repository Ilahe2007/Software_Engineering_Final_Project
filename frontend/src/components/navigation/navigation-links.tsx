"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import { useSlidingIndicator } from "../shared/motion";

export function NavigationLinks({
  links,
  current,
}: {
  links: string[][];
  current: string;
}) {
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  const { container, bar } = useSlidingIndicator("nav-indicator:main", current);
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
        aria-label="Toggle navigation menu"
        className="hidden min-h-10 items-center justify-center rounded-lg border border-ink/15 px-3 text-sm font-medium max-md:flex"
        onClick={() => setOpen(!open)}
      >
        <span aria-hidden="true" className="menu-symbol" />
      </button>
      <div
        id="main-links"
        data-open={open}
        className="menu-panel w-full md:block md:w-auto md:visible md:opacity-100"
      >
        <div
          ref={container}
          className="menu-links relative flex flex-col gap-1 md:flex-row md:items-center md:gap-7 md:overflow-visible"
        >
          <a
            href="https://youtu.be/GGbdGz6OdPw"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="YouTube"
            title="YouTube"
            onClick={() => setOpen(false)}
            className="focus-visible:-outline-offset-2 inline-flex items-center gap-2 py-3 text-sm font-normal text-ink-secondary hover:text-campus-700 md:py-2"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 24 24"
              className="h-5 w-5 fill-current"
            >
              <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814ZM9.545 15.568V8.432L15.818 12l-6.273 3.568Z" />
            </svg>
            <span className="md:hidden">YouTube</span>
          </a>
          {links.map(([href, label]) => {
            const active = href === current;
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setOpen(false)}
                aria-current={active ? "page" : undefined}
                className={
                  "focus-visible:-outline-offset-2 py-3 text-sm underline-offset-4 hover:underline md:py-2 md:hover:no-underline " +
                  (active
                    ? "font-bold text-campus-700 underline md:no-underline"
                    : "font-normal text-ink-secondary hover:text-campus-700")
                }
              >
                {label}
              </Link>
            );
          })}
          <span
            ref={bar}
            aria-hidden="true"
            className="pointer-events-none absolute top-0 left-0 hidden h-0.5 rounded-full bg-campus-700 md:block"
          />
        </div>
      </div>
    </div>
  );
}
