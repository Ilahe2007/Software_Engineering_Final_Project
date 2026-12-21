import { ActionLabel } from "../../components/shared/action-label";
import Link from "next/link";
import { AccountNavigation } from "../../components/navigation/account-navigation";
import { BookingControls } from "../../components/bookings/booking-controls";
import { PageError } from "../../components/shared/feedback";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionCookieName } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { campusTime, roomRequest } from "../../lib/rooms";

export const metadata = { title: "My Bookings" };
const bookingDate = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeZone: "UTC",
});
type Booking = {
  id: number;
  title: string;
  room_code: string;
  start: string;
  end: string;
  status: string;
};

export default async function MyBookings() {
  const login = authPageHref("/login", "/bookings");
  const token = (await cookies()).get(sessionCookieName)?.value;
  if (!token) redirect(login);
  const response = await roomRequest("bookings/me", {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);

  if (response?.status === 401) redirect(login);
  const bookings: Booking[] = response?.ok
    ? (await response.json()).bookings
    : [];

  const now = campusTime();
  return (
    <>
      <AccountNavigation current="/bookings" />
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-8 sm:py-12">
        <h1 className="text-4xl font-semibold tracking-tight">My Bookings</h1>
        {!response?.ok ? (
          <PageError message="Could not load your bookings. Reload to try again." />
        ) : bookings.length === 0 ? (
          <div className="rounded-xl border border-ink/15 bg-white p-6">
            <p className="mb-4">You have no bookings yet.</p>
            <Link href="/rooms" className="inline-block room-button">
              <ActionLabel icon="search">Find a room</ActionLabel>
            </Link>
          </div>
        ) : (
          <ul className="divide-y divide-ink/15 rounded-xl border border-ink/15 bg-white px-5">
            {bookings.map((item) => (
              <li
                key={item.id}
                className="grid gap-2 py-5 sm:grid-cols-[minmax(0,1fr)_10rem_6rem] sm:items-center sm:gap-5"
              >
                <div>
                  <h2 className="wrap-break-words text-lg font-medium">
                    {item.title}
                  </h2>
                  <p className="font-mono text-sm text-campus-700">
                    {item.room_code}
                  </p>
                </div>
                <time
                  dateTime={item.start}
                  className="flex flex-wrap gap-x-3 gap-y-1 text-sm tabular-nums sm:flex-col"
                >
                  {bookingDate.format(new Date(item.start.slice(0, 10)))}
                  <span className="font-mono text-ink-secondary">
                    {item.start.slice(11)} – {item.end.slice(11)}
                  </span>
                </time>
                <span
                  className={
                    "text-sm capitalize sm:text-right " +
                    (item.status === "confirmed"
                      ? "text-campus-700"
                      : "text-ink-secondary")
                  }
                >
                  {item.status}
                </span>
                {item.status === "confirmed" && item.start > now && (
                  <BookingControls key={item.start + item.end} booking={item} />
                )}
              </li>
            ))}
          </ul>
        )}
      </main>
    </>
  );
}
