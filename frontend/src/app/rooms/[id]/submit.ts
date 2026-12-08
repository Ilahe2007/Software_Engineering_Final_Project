"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { refresh } from "next/cache";
import { sessionCookieName } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest } from "../../../lib/rooms";

export async function bookRoom(
  previous: { message: string; confirmed: boolean },
  form: FormData,
) {
  const id = Number(form.get("room_id"));
  const date = String(form.get("date"));
  const start = String(form.get("start"));
  const end = String(form.get("end"));
  const roomPath = "/rooms/" + id;
  const next = roomPath + "/book?" + new URLSearchParams({ date, start, end });
  const token = (await cookies()).get(sessionCookieName)?.value;
  if (!token) redirect(authPageHref("/login", next));
  const response = await roomRequest("bookings", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      room_id: id,
      start: date + "T" + start,
      end: date + "T" + end,
      title: form.get("title"),
      attendees: Number(form.get("attendees")),
      room_type: form.get("room_type") || null,
      equipment: form.getAll("equipment"),
    }),
  }).catch(() => null);
  if (!response)
    return {
      message:
        "Could not confirm the booking. Check My Bookings before trying again.",
      confirmed: false,
    };
  if (response.status === 401) redirect(authPageHref("/login", next));
  if (response.status === 409) refresh();
  if (!response.ok)
    return { message: await apiMessage(response), confirmed: false };
  return { message: "Booking confirmed", confirmed: true };
}
