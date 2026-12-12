"use server";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { requireToken } from "../../../lib/flask-auth";
import { fieldMessage } from "../../../lib/feedback";
import { authPageHref } from "../../../lib/return-path";
import { roomRequest } from "../../../lib/rooms";

export type ImportResult = {
  counts: { created: number; updated: number; failed: number };
  errors: {
    row: number;
    external_id: string | null;
    errors: Record<string, string>;
  }[];
};
export async function importActivities(
  file: File,
): Promise<{ result?: ImportResult; fileError?: string; error?: string }> {
  const token = await requireToken("/admin/import");
  if (
    !(file instanceof File) ||
    !file.size ||
    file.size > 5 * 1024 * 1024 ||
    !/\.(csv|json)$/i.test(file.name)
  )
    return { fileError: "Choose a nonempty CSV or JSON file up to 5 MB." };
  const body = new FormData();
  body.set("file", file);
  const response = await roomRequest("admin/sync", {
    method: "POST",
    headers: { Authorization: "Bearer " + token },
    body,
  }).catch(() => null);
  if (response?.status === 401)
    redirect(authPageHref("/login", "/admin/import"));
  const data = await response?.json().catch(() => null);
  if (response?.status === 400)
    return {
      fileError:
        Object.entries(data?.details ?? {})
          .map(([key, value]) => fieldMessage(key, String(value)))
          .join(" ") || "Check the file format and try again.",
    };
  if (!response?.ok || !data?.counts || !Array.isArray(data.errors))
    return {
      error:
        response?.status === 403
          ? "Only administrators can import activities."
          : "Could not confirm the import. Check the schedule before trying again.",
    };
  revalidatePath("/admin/schedule");
  return { result: data };
}
