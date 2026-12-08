"use client";

import { useActionState } from "react";
import type { Room } from "../../../lib/rooms";
import { bookRoom } from "./submit";

export function RoomBooking({ room, date, start, end }: {room: Room; date: string; start: string; end: string}) {
  const [message, action, pending] = useActionState(bookRoom, "");
  return <section id="booking" className="mt-6 rounded-xl border border-campus-700/20 bg-white p-5">
    <h2 className="text-2xl font-semibold">Book <span className="font-mono font-medium text-campus-700">{room.code}</span></h2>
    <p className="mb-5 mt-2 text-sm text-ink-secondary"><time className="font-mono" dateTime={date}>{date}</time> · Campus time</p>
    <form action={action} className="grid max-w-xl gap-4 sm:grid-cols-2 [&_label]:grid [&_label]:gap-1 [&_label]:text-sm [&_input[type=time]]:font-mono">
      <input type="hidden" name="room_id" value={room.id}/><input type="hidden" name="date" value={date}/>
      <label>Start time<input className="auth-input" name="start" type="time" defaultValue={start} required/></label>
      <label>End time<input className="auth-input" name="end" type="time" defaultValue={end} required/></label>
      <label>Booking title<input className="auth-input" name="title" maxLength={120} required/></label>
      <label>Attendees<input className="auth-input" name="attendees" type="number" defaultValue={1} min={1} max={room.capacity} required/></label>
      <button className="room-button" disabled={pending}>{pending ? "Submitting…" : "Confirm booking"}</button>
      <p role="status">{message}</p>
    </form>
  </section>;
}
