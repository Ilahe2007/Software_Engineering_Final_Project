"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { isRole } from "../../../components/admin/users/roles";
import { requireToken } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest } from "../../../lib/rooms";

export async function changeRole(id: number, role: string) {
  const path = "/admin/users";
  const token = await requireToken(path);
  if (!Number.isSafeInteger(id) || id < 1 || !isRole(role))
    return { error: "Select a valid account and role." };

  const response = await roomRequest(`auth/users/${id}/role`, {
    method: "PATCH",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ role }),
  }).catch(() => null);
  if (!response) return { error: "Could not confirm the change. Reload to check the role." };
  if (response.status === 401) redirect(authPageHref("/login", path));
  if (!response.ok) return { error: await apiMessage(response) };
  revalidatePath(path);
  return { success: "Role updated. The user must sign in again." };
}
