"use client";

import { useRowMotion } from "../../components/motion";
import Link from "next/link";
import { useState } from "react";

export type RoomUsage = {
  room_id: number;
  room_code: string;
  busy_minutes: number;
  free_minutes: number;
  utilization_percent: number;
};

const columns = [
  { key: "room_code", label: "Room", short: "Room" },
  { key: "busy_minutes", label: "Busy minutes", short: "Busy" },
  { key: "free_minutes", label: "Free minutes", short: "Free" },
  { key: "utilization_percent", label: "Utilization", short: "Utilization" },
] as const;

type SortKey = (typeof columns)[number]["key"];
const codes = new Intl.Collator("en", { numeric: true });

export function UtilizationTable({
  rooms,
  date,
}: {
  rooms: RoomUsage[];
  date: string;
}) {
  const [sort, setSort] = useState<SortKey>("utilization_percent");
  const [ascending, setAscending] = useState(false);

  const { body, capture } = useRowMotion();

  function sortBy(key: SortKey) {
    capture();
    setAscending(key === sort ? !ascending : key === "room_code");
    setSort(key);
  }

  const sorted = [...rooms].sort((a, b) => {
    const byCode = codes.compare(a.room_code, b.room_code);
    const difference = sort === "room_code" ? byCode : a[sort] - b[sort];
    return (ascending ? difference : -difference) || byCode;
  });

  return (
    <div className="overflow-x-auto rounded-xl border border-ink/10 bg-white">
      <table className="w-full text-right text-sm tabular-nums sm:text-base">
        <caption className="sr-only">
          Room utilization on {date}. Busy and free time in minutes.
        </caption>
        <thead className="bg-campus-50 text-xs text-ink-secondary sm:text-sm">
          <tr>
            {columns.map(({ key, label, short }) => (
              <th
                key={key}
                scope="col"
                className="px-1 first:pl-3 first:text-left last:pr-3 sm:px-3 sm:first:pl-5 sm:last:pr-5 lg:px-5"
                aria-sort={
                  sort === key
                    ? ascending
                      ? "ascending"
                      : "descending"
                    : undefined
                }
              >
                <button
                  type="button"
                  onClick={() => sortBy(key)}
                  aria-label={label}
                  className={`inline-flex min-h-12 cursor-pointer items-center gap-1 rounded-sm underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-campus-700 ${sort === key ? "font-semibold text-campus-700" : "font-medium"}`}
                >
                  <span className="sm:hidden">
                    {short}
                    {(key === "busy_minutes" || key === "free_minutes") && (
                      <span className="block font-normal">min</span>
                    )}
                  </span>
                  <span className="hidden sm:inline">{label}</span>
                  <span
                    aria-hidden="true"
                    className={sort === key ? "text-base" : "text-ink-muted"}
                  >
                    {sort === key ? (ascending ? "↑" : "↓") : "↕"}
                  </span>
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody
          ref={body}
          className="[&_td]:px-1 [&_td]:py-3 sm:[&_td]:px-3 lg:[&_td]:px-5"
        >
          {sorted.map((room) => (
            <tr
              key={room.room_id}
              className="border-t border-ink/10 transition-colors hover:bg-campus-50 focus-within:bg-campus-50"
            >
              <th
                scope="row"
                className="max-w-24 pr-1 pl-3 text-left font-mono font-medium text-campus-700 sm:pl-5"
              >
                <Link
                  className="inline-block wrap-anywhere rounded-sm py-2 underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-campus-700"
                  href={"/rooms/" + room.room_id + "?date=" + date}
                >
                  {room.room_code}
                </Link>
              </th>
              <td>{room.busy_minutes}</td>
              <td>{room.free_minutes}</td>
              <td className="w-1/3">
                <div className="flex flex-col-reverse items-end gap-1 pr-2 sm:flex-row sm:items-center sm:gap-3 lg:pr-0">
                  <div
                    className="h-1 w-full overflow-hidden rounded-sm bg-raised sm:h-2 sm:flex-1"
                    aria-hidden="true"
                  >
                    <div
                      className="usage-bar h-full origin-left bg-campus-600"
                      style={{
                        transform: `scaleX(${room.utilization_percent / 100})`,
                      }}
                    />
                  </div>
                  <span className="font-medium sm:w-16">
                    {room.utilization_percent}%
                  </span>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
