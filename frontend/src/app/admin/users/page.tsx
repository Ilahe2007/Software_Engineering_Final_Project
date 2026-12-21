import Link from "next/link";
import { redirect } from "next/navigation";
import { AdminSection } from "../../../components/admin/admin-section";
import { RoleEditor } from "../../../components/admin/users/role-editor";
import {
  isRole,
  type Account,
} from "../../../components/admin/users/roles";
import { UserSearch } from "../../../components/admin/users/user-search";
import { PageError } from "../../../components/shared/feedback";
import { requireToken } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest, type Query } from "../../../lib/rooms";

export const metadata = { title: "Users" };
const path = "/admin/users";
const limit = 20;

async function Directory({
  adminId,
  params,
}: {
  adminId: number;
  params: Query;
}) {
  const q = typeof params.q === "string" ? params.q.trim() : "";
  const role = isRole(params.role) ? params.role : "";
  const page =
    typeof params.page === "string" && /^[1-9]\d{0,6}$/.test(params.page)
      ? Number(params.page)
      : 1;
  const offset = (page - 1) * limit;
  const filters = new URLSearchParams();
  if (q) filters.set("q", q);
  if (role) filters.set("role", role);
  const href = (n: number) => {
    const query = new URLSearchParams(filters);
    query.set("page", String(n));
    return path + "?" + query;
  };
  const token = await requireToken(href(page));
  const query = new URLSearchParams(filters);
  query.set("limit", String(limit));
  query.set("offset", String(offset));
  const response = await roomRequest("auth/users?" + query, {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", href(page)));
  if (!response?.ok)
    return (
      <PageError
        message={
          response ? await apiMessage(response) : "Could not load users."
        }
      />
    );
  const { count, users }: { count: number; users: Account[] } =
    await response.json();

  return (
    <>
      <UserSearch initialQuery={q} initialRole={role} />
      <section className="rounded-xl border border-ink/10 bg-white">
        <h2 aria-live="polite" className="px-5 py-4 font-semibold">
          {count} {count === 1 ? "account" : "accounts"}
        </h2>
        {!users.length && (
          <p className="px-5 pb-5">
            No users on this page. Try another search.
          </p>
        )}
        <ul className="divide-y divide-ink/10">
          {users.map((user) => (
            <li
              key={user.id}
              className="grid gap-4 border-ink/10 px-5 py-4 first:border-t sm:grid-cols-[1fr_auto] sm:items-start"
            >
              <div className="min-w-0 wrap-anywhere">
                <p className="font-medium">
                  {user.full_name} {user.id === adminId && "(you)"}
                </p>
                <p className="text-sm text-ink-secondary">{user.email}</p>
                <p className="mt-1 text-sm text-campus-700">
                  #{user.id} · {user.role}
                  {!user.is_active && " · Inactive"}
                </p>
              </div>
              {user.id !== adminId && user.is_active && (
                <RoleEditor key={user.role} user={user} />
              )}
            </li>
          ))}
        </ul>
      </section>
      {(page > 1 || offset + users.length < count) && (
        <nav
          aria-label="User pages"
          className="flex items-center justify-between text-sm [&_a]:underline"
        >
          {page > 1 && <Link href={href(page - 1)}>Previous</Link>}
          <span>Page {page}</span>
          {offset + users.length < count && (
            <Link href={href(page + 1)}>Next</Link>
          )}
        </nav>
      )}
    </>
  );
}

export default async function Users({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const params = await searchParams;
  return (
    <AdminSection path={path} title="Users">
      {(adminId) => <Directory adminId={adminId} params={params} />}
    </AdminSection>
  );
}
