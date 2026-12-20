import { PageError } from "../../../components/shared/feedback";
import Link from "next/link";
import { redirect } from "next/navigation";
import { requireToken } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest, type Query } from "../../../lib/rooms";
import { AdminSection } from "../../../components/admin/admin-section";
import { AuditRow, type AuditRecord } from "../../../components/admin/audit-log/audit-row";

export const metadata = { title: "Audit log" };

const path = "/admin/audit-log";
const pageSize = 20;
const campusTime = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Baku",
  dateStyle: "medium",
  timeStyle: "medium",
});

function pageHref(page: number) {
  return page === 1 ? path : path + "?page=" + page;
}

async function AuditLog({ page }: { page: number }) {
  const token = await requireToken(pageHref(page));
  // The API counts the returned rows, so request one extra to detect a next page.
  const query = new URLSearchParams({
    limit: String(pageSize + 1),
    offset: String((page - 1) * pageSize),
  });
  const response = await roomRequest("admin/audit-log?" + query, {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401)
    redirect(authPageHref("/login", pageHref(page)));
  if (!response?.ok) {
    return (
      <div>
        <PageError
          message={
            response
              ? await apiMessage(response)
              : "Could not load the audit log."
          }
        />
        <a className="text-campus-700 underline" href={pageHref(page)}>
          Try again
        </a>
      </div>
    );
  }
  const { records }: { records: AuditRecord[] } = await response.json();
  if (!records.length) {
    return page === 1 ? (
      <p>No events recorded yet.</p>
    ) : (
      <p>
        No events on this page.{" "}
        <Link href={path} className="text-campus-700 underline">
          View latest events
        </Link>
      </p>
    );
  }
  return (
    <>
      <p className="mb-3 text-sm text-ink-secondary">
        Newest first · Baku time
      </p>
      <div className="overflow-hidden rounded-xl border border-ink/10 bg-white">
        <table
          aria-label="Audit events"
          className="block w-full text-left text-sm tabular-nums md:table"
        >
          <thead className="hidden bg-campus-50 text-ink-secondary md:table-header-group [&_th]:px-4 [&_th]:py-3 [&_th]:font-medium">
            <tr>
              <th scope="col">Time</th>
              <th scope="col">Event</th>
              <th scope="col">Actor ID</th>
              <th scope="col">Record</th>
              <th scope="col">
                <span className="sr-only">Details</span>
              </th>
            </tr>
          </thead>
          <tbody className="block md:table-row-group">
            {records.slice(0, pageSize).map((record) => (
              <AuditRow
                key={record.event_id}
                record={record}
                time={campusTime.format(new Date(record.occurred_at))}
              />
            ))}
          </tbody>
        </table>
      </div>
      {(page > 1 || records.length > pageSize) && (
        <nav
          aria-label="Audit log pages"
          className="mt-3 grid grid-cols-3 items-center text-sm [&_a]:py-3 [&_a]:text-campus-700 [&_a]:underline [&_a]:underline-offset-4 [&_a]:focus-visible:outline-campus-700"
        >
          {page > 1 && <Link href={pageHref(page - 1)}>Previous</Link>}
          <span className="col-start-2 text-center tabular-nums">
            Page {page}
          </span>
          {records.length > pageSize && (
            <Link className="text-right" href={pageHref(page + 1)}>
              Next
            </Link>
          )}
        </nav>
      )}
    </>
  );
}

export default async function AuditPage({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const { page } = await searchParams;
  const requested =
    typeof page === "string" && /^\d+$/.test(page) ? Number(page) : 1;
  const valid = requested >= 1 && (requested - 1) * pageSize <= 2_147_483_647;
  return (
    <AdminSection path={path} title="Audit log">
      <AuditLog page={valid ? requested : 1} />
    </AdminSection>
  );
}
