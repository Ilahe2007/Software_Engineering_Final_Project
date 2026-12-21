import { ActionLabel } from "../../components/shared/action-label";
import { FieldError, PageError } from "../../components/shared/feedback";
import { fieldProps } from "../../lib/feedback";
import { Counter } from "../../components/shared/motion";
import Link from "next/link";
import { redirect } from "next/navigation";
import { AccountNavigation } from "../../components/navigation/account-navigation";
import { requireToken } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { campusTime, roomRequest, type Query } from "../../lib/rooms";
import { UtilizationTable, type RoomUsage } from "../../components/admin/utilization-table";
import { AdminNavigation } from "../../components/admin/admin-navigation";

export const metadata = { title: "Admin overview" };

type Stats = {
  date: string;
  start: string;
  end: string;
  count: number;
  rooms: RoomUsage[];
};

function Overview({ stats }: { stats: Stats }) {
  const busyCount = stats.rooms.filter((room) => room.busy_minutes > 0).length;
  return (
    <div className="flex flex-col gap-6">
      <dl className="grid grid-cols-2 gap-y-4 rounded-xl border border-ink/10 bg-campus-50 p-4 sm:grid-cols-3 sm:p-6 [&_dt]:text-sm [&_dt]:text-ink-secondary [&_dd]:mt-1 [&_dd]:font-mono [&_dd]:text-2xl [&_dd]:font-medium [&_dd]:tabular-nums sm:[&_dd]:text-3xl">
        <div className="flex flex-col">
          <dt className="grow">Active rooms</dt>
          <dd>
            <Counter value={stats.count} />
          </dd>
        </div>
        <div className="flex flex-col border-l border-ink/15 pl-4 sm:pl-6">
          <dt className="grow">Rooms used</dt>
          <dd>
            <Counter value={busyCount} />
          </dd>
        </div>
        <div className="col-span-full flex flex-wrap items-baseline justify-between gap-x-2 border-t border-ink/15 pt-3 sm:col-span-1 sm:block sm:border-t-0 sm:border-l sm:pt-0 sm:pl-6">
          <dt>Hours · Baku time</dt>
          <dd>
            {stats.start.slice(11)}–{stats.end.slice(11)}
          </dd>
        </div>
      </dl>
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 className="text-xl font-semibold sm:text-2xl">Room utilization</h2>
          <time dateTime={stats.date} className="text-sm text-ink-secondary">
            {new Intl.DateTimeFormat("en-GB", {
              dateStyle: "long",
              timeZone: "UTC",
            }).format(new Date(stats.date))}
          </time>
        </div>
        {stats.rooms.length ? (
          <UtilizationTable rooms={stats.rooms} date={stats.date} />
        ) : (
          <p className="rounded-xl bg-white p-5">
            No active rooms for this date.
          </p>
        )}
      </div>
    </div>
  );
}

export default async function AdminPage({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const { date: selected } = await searchParams;
  const date =
    typeof selected === "string" && selected
      ? selected
      : campusTime().slice(0, 10);
  const query = new URLSearchParams({ date });
  const path = "/admin?" + query;
  const token = await requireToken(path);
  const response = await roomRequest("admin/stats?" + query, {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", path));
  const dateError =
    response?.status === 400 ? "Choose a valid date." : undefined;
  const denied = response?.status === 403;
  const stats: Stats | null = response?.ok
    ? await response.json().catch(() => null)
    : null;

  return (
    <>
      <AccountNavigation current="/admin" isAdmin={!!stats} />
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 sm:px-5 sm:py-10">
        {stats && <AdminNavigation current="/admin" />}
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Admin overview
          </h1>
          {!denied && (
            <form
              action="/admin"
              className="flex w-full items-end gap-3 sm:w-auto"
            >
              <label className="grid min-w-0 flex-1 gap-1 text-sm font-medium">
                Date
                <input
                  key={date}
                  {...fieldProps("date", dateError)}
                  className="auth-input"
                  type="date"
                  name="date"
                  required
                  defaultValue={date}
                />
                <FieldError name="date" message={dateError} />
              </label>
              <button className="room-button shrink-0 cursor-pointer transition-colors">
                <ActionLabel icon="calendar">Show day</ActionLabel>
              </button>
            </form>
          )}
        </div>
        {stats ? (
          <Overview stats={stats} />
        ) : dateError ? null : (
          <div role="alert" className="rounded-xl bg-white p-5">
            {denied ? (
              <p>Only administrators can view room utilization.</p>
            ) : (
              <div>
                <PageError message="Could not load room statistics." />
                <a href={path} className="underline">
                  Try again
                </a>
              </div>
            )}
            {denied && (
              <Link href="/rooms" className="text-campus-700 underline">
                Return to Room Finder
              </Link>
            )}
          </div>
        )}
      </main>
    </>
  );
}
