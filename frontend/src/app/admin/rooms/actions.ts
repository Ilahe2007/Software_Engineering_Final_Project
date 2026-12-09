"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requireToken } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest } from "../../../lib/rooms";
import { isCategory, type Category } from "./catalog";

function payload(category: Category, form: FormData) {
  const name = String(form.get("name") ?? "").trim();
  if (category === "equipment") return { name };
  if (category === "room-types") {
    return {
      name,
      description: String(form.get("description") ?? "").trim() || null,
    };
  }
  return {
    name: name || null,
    code: form.get("code"),
    building: form.get("building"),
    floor: form.get("floor") ? Number(form.get("floor")) : null,
    capacity: Number(form.get("capacity")),
    room_type: form.get("room_type"),
    equipment: form.getAll("equipment"),
  };
}

export async function updateCatalog(
  category: Category,
  id: number | null,
  form: FormData | null,
) {
  if (
    !isCategory(category) ||
    (id !== null && (!Number.isSafeInteger(id) || id < 1)) ||
    (!id && !form)
  ) {
    return "Invalid catalog selection.";
  }
  const path = "/admin/rooms?tab=" + category;
  const token = await requireToken(path);
  const response = await roomRequest(id ? category + "/" + id : category, {
    method: !form ? "DELETE" : id ? "PATCH" : "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: form ? JSON.stringify(payload(category, form)) : undefined,
  }).catch(() => null);
  if (!response)
    return "Could not reach the catalog. Reload to check the latest changes.";
  if (response.status === 401) redirect(authPageHref("/login", path));
  if (!response.ok) return String(await apiMessage(response));
  revalidatePath("/admin/rooms");
  revalidatePath("/admin");
  revalidatePath("/rooms", "layout");
  return null;
}
