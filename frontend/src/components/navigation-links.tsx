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
        <span aria-hidden="true" className="menu-symbol" />
      </button>
      <div
        id="main-links"
        data-open={open}
        className="menu-panel w-full md:w-auto"
      >
        <div className="grid min-h-0 overflow-hidden md:flex md:gap-x-6 md:overflow-visible">
          {links.map(([href, label]) => (
            <Link
              key={href}
              href={href}
              onClick={() => setOpen(false)}
              aria-current={href === current ? "page" : undefined}
              className="focus-visible:-outline-offset-2 py-3 text-sm text-ink-secondary underline-offset-4 hover:underline aria-[current=page]:font-semibold aria-[current=page]:text-campus-700 aria-[current=page]:underline md:py-2"
            >
              {label}
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
