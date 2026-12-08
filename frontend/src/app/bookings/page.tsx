import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionCookieName } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { roomRequest } from "../../lib/rooms";

export const metadata = { title: "My Bookings" };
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

  return (
    <main className="mx-auto max-w-4xl px-5 py-8 sm:py-12">
      <Link href="/rooms" className="text-campus-700 underline">
        Room finder
      </Link>
      <h1 className="my-6 text-4xl font-semibold">My Bookings</h1>
      {!response?.ok ? (
        <p role="alert">Could not load your bookings. Reload to try again.</p>
      ) : bookings.length === 0 ? (
        <div className="rounded-xl border border-ink/15 bg-white p-6">
          <p className="mb-4">You have no bookings yet.</p>
          <Link href="/rooms" className="inline-block room-button">
            Find a room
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
                className="font-mono text-sm tabular-nums"
              >
                {item.start.slice(0, 10)}
                <span className="ml-2 text-ink-secondary sm:ml-0 sm:block">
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
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
