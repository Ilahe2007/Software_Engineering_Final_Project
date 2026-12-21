"use client";

import { ActionLabel } from "../shared/action-label";
import { useToast, PageError } from "../shared/feedback";
import Link from "next/link";
import { useState, useTransition } from "react";
import { loadNotifications } from "../../app/notifications/load";

const campusDate = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Baku",
  dateStyle: "long",
});
const campusClock = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Baku",
  timeStyle: "short",
});

export function NotificationList({
  initial,
}: {
  initial: Awaited<ReturnType<typeof loadNotifications>>;
}) {
  const notify = useToast();
  const [items, setItems] = useState(initial?.items ?? []);
  const [offset, setOffset] = useState(initial ? initial.next : 0);
  const [failed, setFailed] = useState(!initial);
  const [pending, startTransition] = useTransition();

  function loadMore() {
    if (offset === null || pending) return;
    startTransition(async () => {
      const page = await loadNotifications(offset);
      setFailed(!page);
      if (!page) {
        if (failed)
          notify("error", "Could not load notifications. Please try again.");
        return;
      }
      // Offset pagination can repeat an item if a new event arrives between requests.
      setItems((previous) => {
        const seen = new Set(previous.map((item) => item.event_id));
        return [
          ...previous,
          ...page.items.filter((item) => !seen.has(item.event_id)),
        ];
      });
      setOffset(page.next);
    });
  }

  return (
    <>
      {items.length > 0 && (
        <ul
          aria-label="Recent notifications"
          className="overflow-hidden rounded-xl border border-ink/15 bg-white"
        >
          {items.map((item, index) => {
            const instant = new Date(item.occurred_at);
            const day = campusDate.format(instant);
            const beginsDay =
              index === 0 ||
              campusDate.format(new Date(items[index - 1].occurred_at)) !== day;
            return (
              <li key={item.event_id}>
                {beginsDay && (
                  <div className="flex items-baseline justify-between gap-3 border-y border-ink/10 bg-campus-50 px-4 py-2 sm:px-6">
                    <h2 className="text-sm font-medium">{day}</h2>
                    <span className="text-xs text-ink-secondary">
                      Baku time
                    </span>
                  </div>
                )}
                <div className="grid grid-cols-[3rem_minmax(0,1fr)] gap-3 border-b border-ink/10 px-4 py-4 sm:grid-cols-[4rem_minmax(0,1fr)] sm:px-6">
                  <time
                    dateTime={item.occurred_at}
                    aria-label={
                      day + ", " + campusClock.format(instant) + " Baku time"
                    }
                    className="pt-1 font-mono text-sm tabular-nums text-ink-secondary"
                  >
                    {campusClock.format(instant)}
                  </time>
                  <div>
                    <p className="wrap-break-words leading-relaxed">
                      {item.message}
                    </p>
                    <div className="mt-1 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm">
                      <span className="text-ink-secondary">
                        {item.event_type.replace(/([a-z])([A-Z])/g, "$1 $2")}
                      </span>
                      {item.booking_id != null && (
                        <Link
                          className="text-campus-700 underline underline-offset-4"
                          href="/bookings"
                        >
                          My Bookings
                        </Link>
                      )}
                    </div>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {!failed && !items.length && (
        <p className="rounded-xl bg-white p-5">
          You have no notifications yet.
        </p>
      )}
      {failed && (
        <PageError message="Could not load notifications. Please try again." />
      )}
      {offset !== null && (
        <button
          className="room-button mt-4"
          onClick={loadMore}
          disabled={pending}
        >
          <ActionLabel icon={failed ? "refresh" : "down"}>
            {pending ? "Loading…" : failed ? "Try again" : "Load more"}
          </ActionLabel>
        </button>
      )}
    </>
  );
}
