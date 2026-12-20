"use client";

import { useState } from "react";

const eventLabels: Record<string, string> = {
  BookingCreated: "Booking created",
  BookingCancelled: "Booking cancelled",
  BookingRescheduled: "Booking rescheduled",
  SchedulePublished: "Schedule published",
};

export type AuditRecord = {
  event_id: string;
  event_type: string;
  occurred_at: string;
  actor_user_id: number;
  details: {
    booking?: { id: number; user_id: number; room_id: number };
    schedule?: { id: number; assignment_count: number };
  };
};

export function AuditRow({
  record,
  time,
}: {
  record: AuditRecord;
  time: string;
}) {
  const [open, setOpen] = useState(false);
  const { booking, schedule } = record.details;
  const reference = booking ? "Booking" : schedule ? "Schedule" : "Event";
  const target = booking ?? schedule;
  const id = target ? "#" + target.id : record.event_id;

  return (
    <>
      <tr
        data-open={open}
        className="grid grid-cols-[1fr_auto] items-center gap-x-2 gap-y-1 border-t border-ink/10 px-4 pt-4 pb-3 first:border-0 hover:bg-campus-50 data-[open=true]:bg-campus-50 md:table-row md:[&_td]:px-4 md:[&_td]:py-3"
      >
        <td className="col-span-2 font-mono text-xs text-ink-secondary md:text-sm">
          <time dateTime={record.occurred_at}>{time}</time>
        </td>
        <td className="font-medium wrap-anywhere">
          {eventLabels[record.event_type] ?? record.event_type}
        </td>
        <td className="text-right md:text-left">
          <span className="md:hidden">Actor </span>
          <span className="font-mono">#{record.actor_user_id}</span>
        </td>
        <td className="wrap-anywhere">
          {reference} <span className="font-mono">{id}</span>
        </td>
        <td className="text-right">
          <button
            className="group -my-2 -mr-2 inline-flex min-h-10 cursor-pointer items-center gap-1 rounded-lg px-2 text-ink-secondary transition-colors hover:bg-campus-100 hover:text-campus-700 focus-visible:outline-2 focus-visible:outline-campus-700 aria-expanded:font-medium aria-expanded:text-campus-700"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            Details
            <span className="sr-only">
              {" "}
              for {reference} {id}
            </span>
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="size-4 motion-safe:transition-[rotate] group-aria-expanded:rotate-180"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <path d="m4 6 4 4 4-4" />
            </svg>
          </button>
        </td>
      </tr>
      <tr aria-hidden={!open} className="block bg-campus-50 md:table-row">
        <td colSpan={5} className="block px-4 py-0 md:table-cell">
          <div className="audit-panel" data-open={open}>
            <div className="min-h-0 overflow-hidden">
              <dl className="flex flex-wrap gap-x-8 gap-y-3 border-t border-ink/10 pt-3 pb-4 text-xs [&_dt]:text-ink-secondary [&_dd]:mt-1 [&_dd]:font-mono">
                <div>
                  <dt>Event name</dt>
                  <dd>{record.event_type}</dd>
                </div>
                <div className="min-w-0">
                  <dt>Event ID</dt>
                  <dd className="wrap-anywhere">{record.event_id}</dd>
                </div>
                {booking && (
                  <>
                    <div>
                      <dt>User ID</dt>
                      <dd>#{booking.user_id}</dd>
                    </div>
                    <div>
                      <dt>Room ID</dt>
                      <dd>#{booking.room_id}</dd>
                    </div>
                  </>
                )}
                {schedule && (
                  <div>
                    <dt>Assignments</dt>
                    <dd>{schedule.assignment_count}</dd>
                  </div>
                )}
              </dl>
            </div>
          </div>
        </td>
      </tr>
    </>
  );
}
