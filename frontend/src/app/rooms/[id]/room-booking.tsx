"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import type { Room, Slot } from "../../../lib/rooms";
import { bookRoom } from "./submit";

export function RoomBooking({
  room,
  date,
  start,
  end,
  free,
}: {
  room: Room;
  date: string;
  start: string;
  end: string;
  free: Slot[];
}) {
  const [result, action, pending] = useActionState(bookRoom, {
    message: "",
    confirmed: false,
  });
  const [from, setFrom] = useState(start);
  const [until, setUntil] = useState(end);
  const [title, setTitle] = useState("");
  const [attendees, setAttendees] = useState("1");
  const [requireType, setRequireType] = useState(false);
  const [equipment, setEquipment] = useState<string[]>([]);
  const available =
    from < until &&
    free.some(
      (slot) =>
        slot.start <= date + "T" + from && slot.end >= date + "T" + until,
    );
  return (
    <section className="max-w-2xl overflow-hidden rounded-xl border border-ink/15 bg-white">
      <header className="grid gap-4 border-b border-ink/10 bg-campus-50 p-5 sm:grid-cols-2 sm:items-center sm:p-6">
        <div>
          <h2 className="font-mono text-2xl font-medium text-campus-700">
            {room.code}
          </h2>
          <p className="mt-1 text-sm text-ink-secondary">
            Building {room.building} · {room.capacity} seats
          </p>
        </div>
        <div className="border-l-2 border-campus-700/30 pl-4">
          <time className="font-mono text-sm" dateTime={date}>
            {date}
          </time>
          <p className="font-mono text-lg tabular-nums">
            {from && until ? from + " – " + until : "Choose a time"}
          </p>
          <p className="text-xs text-ink-secondary">Campus time</p>
        </div>
      </header>
      {result.confirmed ? (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-4 p-6"
        >
          <strong>Booking confirmed</strong>
          <Link href="/bookings" className="room-button">
            My Bookings
          </Link>
        </div>
      ) : (
        <form action={action} className="p-5 sm:p-6">
          <fieldset
            disabled={pending}
            className="grid gap-4 sm:grid-cols-6 [&>label]:grid [&>label]:min-w-0 [&>label]:gap-1 [&>label]:text-sm"
          >
            <input type="hidden" name="room_id" value={room.id} />
            <input type="hidden" name="date" value={date} />
            <label className="sm:col-span-3">
              Start time
              <input
                className="auth-input font-mono"
                type="time"
                name="start"
                value={from}
                onChange={(e) => setFrom(e.target.value)}
                required
              />
            </label>
            <label className="sm:col-span-3">
              End time
              <input
                className="auth-input font-mono"
                type="time"
                name="end"
                value={until}
                onChange={(e) => setUntil(e.target.value)}
                required
              />
            </label>
            {!available && (
              <div className="rounded-lg bg-campus-50 p-3 text-sm sm:col-span-full">
                <p>
                  {free.length
                    ? "Choose an available interval for this day."
                    : "No free intervals remain for this day."}
                </p>
                <div className="flex flex-wrap gap-3">
                  {free.map((slot) => (
                    <button
                      key={slot.start}
                      type="button"
                      className="font-mono text-campus-700 underline"
                      onClick={() => {
                        setFrom(slot.start.slice(11));
                        setUntil(slot.end.slice(11));
                      }}
                    >
                      {slot.start.slice(11)} – {slot.end.slice(11)}
                    </button>
                  ))}
                </div>
              </div>
            )}
            <label className="sm:col-span-4">
              Event title
              <input
                className="auth-input"
                name="title"
                maxLength={120}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            </label>
            <label className="sm:col-span-2">
              Attendees
              <input
                className="auth-input"
                name="attendees"
                type="number"
                min={1}
                max={room.capacity}
                value={attendees}
                onChange={(e) => setAttendees(e.target.value)}
                required
              />
            </label>
            <fieldset className="sm:col-span-full [&_input]:accent-campus-700 [&_label]:inline-flex [&_label]:min-h-10 [&_label]:items-center [&_label]:gap-2">
              <legend className="text-sm font-medium">
                Requirements{" "}
                <span className="font-normal text-ink-secondary">
                  (optional)
                </span>
              </legend>
              <div className="flex flex-wrap gap-4">
                {room.room_type && (
                  <label>
                    <input
                      type="checkbox"
                      name="room_type"
                      value={room.room_type}
                      checked={requireType}
                      onChange={(e) => setRequireType(e.target.checked)}
                    />{" "}
                    {room.room_type.replaceAll("_", " ")}
                  </label>
                )}
                {room.equipment.map((item) => (
                  <label key={item}>
                    <input
                      type="checkbox"
                      name="equipment"
                      value={item}
                      checked={equipment.includes(item)}
                      onChange={(e) =>
                        setEquipment(
                          e.target.checked
                            ? [...equipment, item]
                            : equipment.filter((value) => value !== item),
                        )
                      }
                    />{" "}
                    {item}
                  </label>
                ))}
              </div>
            </fieldset>
          </fieldset>
          {result.message && (
            <p role="alert" className="mt-4">
              {result.message}
            </p>
          )}
          <button className="room-button mt-6" disabled={pending || !available}>
            {pending ? "Confirming…" : "Confirm booking"}
          </button>
        </form>
      )}
    </section>
  );
}
