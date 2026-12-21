import type { ReactNode } from "react";

const paths = {
  add: "M12 5v14M5 12h14",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
  calendar: "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16m-12 5 3 3 5-5",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l4 2",
  check: "m4 12 5 5L20 6",
  close: "M6 6l12 12M6 18 18 6",
  back: "M20 12H4m7-7-7 7 7 7",
  next: "M4 12h16m-7-7 7 7-7 7",
  down: "M12 4v16m-7-7 7 7 7-7",
  edit: "m4 16 13-13 4 4L8 20l-5 1zM14 6l4 4",
  trash: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15m-8 4v7m4-7v7",
  upload: "M12 16V3m-6 6 6-6 6 6M4 15v6h16v-6",
  download: "M12 3v13m-6-6 6 6 6-6M4 15v6h16v-6",
  publish: "M3 10 21 3l-7 18-3-8-8-3Zm8 3L21 3",
  logout: "M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5",
  refresh: "M20 10a8 8 0 1 0-1 7M20 4v6h-6",
};

export function ActionLabel({
  icon,
  leading = false,
  children,
}: {
  icon: keyof typeof paths;
  leading?: boolean;
  children: ReactNode;
}) {
  return (
    <span className="action-label" data-leading={leading}>
      <svg
        aria-hidden="true"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d={paths[icon]} />
      </svg>
      {children}
    </span>
  );
}
