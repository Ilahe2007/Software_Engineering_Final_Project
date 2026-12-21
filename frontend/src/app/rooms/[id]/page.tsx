import { ActionLabel } from "../../../components/shared/action-label";
import { PageError, FieldError } from "../../../components/shared/feedback";
import { fieldProps } from "../../../lib/feedback";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  apiMessage,
  campusTime,
  catalogLabel,
  roomFilters,
  roomRequest,
  type Query,
  type RoomDay,
} from "../../../lib/rooms";

export const metadata = { title: "Room details" };

export default async function RoomDetails({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Query>;
}) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const query = await searchParams;
  const filters = roomFilters(query);
  const date = filters.get("date")!;
  const response = await roomRequest(
    "rooms/" + id + "/availability?" + new URLSearchParams({ date }),
  ).catch(() => null);
  if (response?.status === 404) notFound();
  const back = (
    <Link href={"/rooms?" + filters} className="text-campus-700 underline">
      ← Room finder
    </Link>
  );
  if (response?.status === 400) {
    const error = "Choose a valid date to see room availability.";
    return (
      <>
        {back}
        <form className="mt-5 grid max-w-sm gap-2">
          <label htmlFor="date">Date</label>
          <input
            id="date"
            className="auth-input"
            name="date"
            type="date"
            required
            {...fieldProps("date", error)}
          />
          <FieldError name="date" message={error} />
          <button className="room-button">
            <ActionLabel icon="calendar">Show day</ActionLabel>
          </button>
        </form>
      </>
    );
  }
  if (!response?.ok)
    return (
      <>
        {back}
        <PageError
          message={
            response
              ? await apiMessage(response)
              : "Room availability is unavailable. Please try again."
          }
        />
      </>
    );
  const { room, free, busy }: RoomDay = await response.json();
  const nextMinute = campusTime(1);
  const slots = [
    ...free.map((slot) => ({ ...slot, available: true })),
    ...busy.map((slot) => ({ ...slot, available: false })),
  ].sort((a, b) => a.start.localeCompare(b.start));
  const selectedStart = date + "T" + filters.get("start");
  const selectedEnd = date + "T" + filters.get("end");
  // Position each interval on the clock, including simultaneous busy entries.
  const minute = (value: string) =>
    (Date.parse(value + "Z") - Date.parse(date + "T00:00Z")) / 60000;
  const first = Math.min(...slots.map((slot) => minute(slot.start)));
  const last = Math.max(...slots.map((slot) => minute(slot.end)));
  const position = (value: number) => (100 * (value - first)) / (last - first);
  const ticks = [
    first,
    ...Array.from({ length: 24 }, (_, hour) => hour * 60).filter(
      (value) => value % 120 === 0 && value > first + 45 && value < last - 45,
    ),
    last,
  ];
  return (
    <>
      {back}
      <header className="my-6">
        <h1 className="font-mono text-4xl font-medium text-campus-700">
          {room.code}
        </h1>
        {room.name && <p className="mt-1 text-xl">{room.name}</p>}
        <p className="mt-3">
          Building {room.building}
          {room.floor !== null && " · Floor " + room.floor} · {room.capacity}{" "}
          seats · {catalogLabel(room.room_type ?? "")}
        </p>
        <p className="mt-1 text-ink-secondary">
          Equipment:{" "}
          {room.equipment.map(catalogLabel).join(", ") || "None listed"}
        </p>
      </header>
      {query.booked === "1" && (
        <p role="status" className="mb-4 font-medium text-campus-700">
          Booking confirmed.
        </p>
      )}
      <section className="rounded-xl border border-campus-700/20 bg-white p-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h2 className="text-2xl font-semibold">Daily availability</h2>
          <form className="flex items-end gap-2">
            {[...filters]
              .filter(([key]) => key !== "date")
              .map(([key, value]) => (
                <input key={key} type="hidden" name={key} value={value} />
              ))}
            <label className="grid gap-1 text-sm">
              Date
              <input
                className="auth-input"
                type="date"
                name="date"
                defaultValue={date}
                required
              />
            </label>
            <button className="room-button">
              <ActionLabel icon="calendar">Show day</ActionLabel>
            </button>
          </form>
        </div>
        {last > first && (
          <div className="mt-6 hidden sm:block" aria-hidden="true">
            <div className="relative h-6 font-mono text-xs tabular-nums text-ink-secondary">
              {ticks.map((value) => (
                <span
                  key={value}
                  className="absolute"
                  style={{
                    left: position(value) + "%",
                    transform:
                      value === first
                        ? undefined
                        : value === last
                          ? "translateX(-100%)"
                          : "translateX(-50%)",
                  }}
                >
                  {String(Math.floor(value / 60) % 24).padStart(2, "0")}:
                  {String(value % 60).padStart(2, "0")}
                </span>
              ))}
            </div>
            <div className="relative h-6 overflow-hidden rounded-sm bg-campus-100">
              {busy.map((slot, i) => (
                <span
                  key={i}
                  className="absolute inset-y-0 bg-ink-secondary"
                  style={{
                    left: position(minute(slot.start)) + "%",
                    width:
                      position(minute(slot.end)) -
                      position(minute(slot.start)) +
                      "%",
                  }}
                />
              ))}
            </div>
            <div className="mt-2 flex gap-4 text-xs text-ink-secondary">
              <span>■ Busy</span>
              <span>
                <span className="text-campus-100">■</span> Free
              </span>
            </div>
          </div>
        )}
        <ol className="mt-4 grid gap-2">
          {slots.map((slot, i) => {
            const start =
              selectedStart >= slot.start &&
              selectedEnd <= slot.end &&
              selectedStart < selectedEnd &&
              selectedStart >= nextMinute
                ? selectedStart
                : [slot.start, nextMinute].sort()[1];
            const end =
              start === selectedStart &&
              selectedEnd <= slot.end &&
              selectedEnd > start
                ? selectedEnd
                : slot.end;
            const bookingQuery = new URLSearchParams({
              date,
              start: start.slice(11),
              end: end.slice(11),
            });
            return (
              <li
                key={i}
                className={
                  "grid gap-2 border-l-2 p-3 sm:grid-cols-[10rem_1fr_auto] sm:items-center " +
                  (slot.available
                    ? "border-campus-700 bg-campus-50"
                    : "border-ink-muted bg-paper/50")
                }
              >
                <span className="font-mono">
                  {slot.start.slice(11)} – {slot.end.slice(11)}
                </span>
                <span>
                  {slot.available ? "Free" : "Busy"}
                  {slot.kind && " · " + slot.kind}
                </span>
                {slot.available && start < end && (
                  <Link
                    className="text-campus-700 underline"
                    href={"/rooms/" + id + "/book?" + bookingQuery}
                  >
                    Book this slot
                  </Link>
                )}
              </li>
            );
          })}
        </ol>
      </section>
    </>
  );
}
