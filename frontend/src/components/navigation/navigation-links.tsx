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
