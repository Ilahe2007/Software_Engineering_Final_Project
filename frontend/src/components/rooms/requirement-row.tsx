import { Fragment } from "react";
import type { Requirement } from "./requirements";

export function RequirementRow({
  items,
  toggle,
  remove,
}: {
  items: Requirement[];
  toggle: (index: number) => void;
  remove: (index: number) => void;
}) {
  const groups: number[][] = [];
  items.forEach((item, index) => {
    if (!item.or) groups.push([]);
    groups[groups.length - 1].push(index);
  });

  function connector(index: number) {
    const word = items[index].or ? "OR" : "AND";
    return (
      <button
        type="button"
        onClick={() => toggle(index)}
        className="group/link grid min-h-10 place-items-center rounded-full focus-visible:outline-2 focus-visible:outline-campus-700"
      >
        <span className="rounded-full bg-campus-700 px-2.5 py-1 text-xs font-semibold text-white transition-colors group-hover/link:bg-campus-600">
          {word}
        </span>
        <span className="sr-only"> between {items[index - 1].label} and {items[index].label}</span>
      </button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Selected room requirements">
      {groups.map((group) => (
        <Fragment key={group[0]}>
          {group[0] > 0 && connector(group[0])}
          <div className={group.length > 1
            ? "flex min-w-0 flex-wrap items-center gap-1.5 rounded-3xl border border-campus-700 bg-campus-50 p-1"
            : "min-w-0"}>
            {group.map((index) => (
              <Fragment key={index}>
                {items[index].or && connector(index)}
                <button
                  type="button"
                  onClick={() => remove(index)}
                  className="inline-flex min-h-9 max-w-full items-center gap-2 rounded-full border border-ink/20 bg-white px-3 text-sm font-medium hover:border-campus-700 focus-visible:outline-2 focus-visible:outline-campus-700"
                >
                  <span className="sr-only">Remove </span>
                  <span className="wrap-anywhere">{items[index].label}</span>
                  <svg aria-hidden="true" viewBox="0 0 12 12" className="size-3 shrink-0 text-ink-muted" stroke="currentColor" strokeWidth="1.5">
                    <path d="M2 2l8 8M10 2l-8 8" />
                  </svg>
                </button>
              </Fragment>
            ))}
          </div>
        </Fragment>
      ))}
    </div>
  );
}
