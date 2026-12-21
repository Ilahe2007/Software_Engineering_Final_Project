"use client";

import { ActionLabel } from "../shared/action-label";
import Link from "next/link";
import { useState } from "react";
import { useFeedback, FieldError } from "../shared/feedback";
import { fieldProps } from "../../lib/feedback";
import { catalogLabel, type Room, type Slot } from "../../lib/rooms";
import { bookRoom } from "../../app/rooms/[id]/submit";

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
  const { result, submit, pending, errors } = useFeedback(bookRoom);
  const [from, setFrom] = useState(start);
  const [until, setUntil] = useState(end);
  const [title, setTitle] = useState("");
  const [attendees, setAttendees] = useState("1");
  const [requireType, setRequireType] = useState(false);
  const [equipment, setEquipment] = useState<string[]>([]);
  const endError =
    from && until && until <= from
      ? "End time must be after start time."
      : errors.end;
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
      {result.success ? (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-4 p-6"
        >
          <strong>Booking confirmed</strong>
          <Link href="/bookings" className="room-button">
            <ActionLabel icon="calendar">My Bookings</ActionLabel>
          </Link>
        </div>
      ) : (
        <form noValidate onSubmit={submit} className="p-5 sm:p-6">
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
                {...fieldProps("start", errors.start)}
                value={from}
                onChange={(e) => setFrom(e.target.value)}
                required
              />
              <FieldError name="start" message={errors.start} />
            </label>
            <label className="sm:col-span-3">
              End time
              <input
                className="auth-input font-mono"
                type="time"
                name="end"
                {...fieldProps("end", endError)}
                value={until}
                onChange={(e) => setUntil(e.target.value)}
                required
              />
              <FieldError name="end" message={endError} />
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
                      <ActionLabel leading icon="clock">
                        {slot.start.slice(11)} – {slot.end.slice(11)}
                      </ActionLabel>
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
                {...fieldProps("title", errors.title)}
                maxLength={120}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
              <FieldError name="title" message={errors.title} />
            </label>
            <label className="sm:col-span-2">
              Attendees
              <input
                className="auth-input"
                name="attendees"
                {...fieldProps("attendees", errors.attendees)}
                type="number"
                min={1}
                max={room.capacity}
                value={attendees}
                onChange={(e) => setAttendees(e.target.value)}
                required
              />
              <FieldError name="attendees" message={errors.attendees} />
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
                      {...fieldProps("room_type", errors.room_type)}
                      value={room.room_type}
                      checked={requireType}
                      onChange={(e) => setRequireType(e.target.checked)}
                    />{" "}
                    {catalogLabel(room.room_type)}
                  </label>
                )}
                {room.equipment.map((item) => (
                  <label key={item}>
                    <input
                      type="checkbox"
                      name="equipment"
                      {...fieldProps("equipment", errors.equipment)}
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
                    {catalogLabel(item)}
                  </label>
                ))}
              </div>
              <FieldError name="room_type" message={errors.room_type} />
              <FieldError name="equipment" message={errors.equipment} />
            </fieldset>
          </fieldset>
          <button className="room-button mt-6" disabled={pending || !available}>
            <ActionLabel icon="check">
              {pending ? "Confirming…" : "Confirm booking"}
            </ActionLabel>
          </button>
        </form>
      )}
    </section>
  );
}
