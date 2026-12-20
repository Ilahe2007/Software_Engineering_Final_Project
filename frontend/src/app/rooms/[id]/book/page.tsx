import {PageError} from "../../../../components/shared/feedback";
import Link from "next/link";
import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { sessionCookieName } from "../../../../lib/flask-auth";
import { authPageHref } from "../../../../lib/return-path";
import {
  apiMessage,
  campusTime,
  roomFilters,
  roomRequest,
  type Query,
  type RoomDay,
} from "../../../../lib/rooms";
import { RoomBooking } from "../../../../components/rooms/room-booking";

export const metadata = { title: "Book a room" };

export default async function BookingPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Query>;
}) {
  const { id } = await params;

  if (!/^\d+$/.test(id)) notFound();
  const filters = roomFilters(await searchParams);
  const date = filters.get("date")!;
  const roomPath = "/rooms/" + id;

  if (!(await cookies()).has(sessionCookieName))
    redirect(authPageHref("/login", roomPath + "/book?" + filters));
  const response = await roomRequest(
    "rooms/" + id + "/availability?" + new URLSearchParams({ date }),
  ).catch(() => null);
  if (response?.status === 404) notFound();
  const back = (
    <Link className="text-campus-700 underline" href={roomPath + "?" + filters}>
      ← Room details
    </Link>
  );
  if (!response?.ok)
    return (
      <>
        {back}
        <PageError message={response
            ? await apiMessage(response)
            : "Could not load room availability. Reload to try again."}/>
      </>
    );
  const { room, free }: RoomDay = await response.json();
  const earliest = campusTime(1);
  const slots = free
    .map((slot) => ({
      start: slot.start < earliest ? earliest : slot.start,
      end: slot.end,
    }))
    .filter((slot) => slot.start < slot.end);
  return (
    <>
      {back}
      <h1 className="my-6 text-4xl font-semibold">Book a room</h1>
      <RoomBooking
        room={room}
        date={date}
        free={slots}
        start={filters.get("start") ?? ""}
        end={filters.get("end") ?? ""}
      />
    </>
  );
}
