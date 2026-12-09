"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requireToken } from "../../../lib/flask-auth";
import { authPageHref } from "../../../lib/return-path";
import { apiMessage, roomRequest, type Room } from "../../../lib/rooms";

type Draft = {
  schedule_id: number;
  status: "draft";
  assignments: { activity_id: number; room_id: number }[];
  unassigned_activity_ids: number[];
  conflicts: {
    activity_id: number;
    room_rejections: { room_id: number; reasons: string[] }[];
  }[];
};

type Publication = {
  schedule_id: number;
  assignment_count: number;
  status: "published";
};

const path = "/admin/schedule";

async function postSchedule(action: "generate" | "publish", id?: number) {
  const token = await requireToken(path);
  const response = await roomRequest("admin/schedule/" + action, {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: id === undefined ? undefined : JSON.stringify({ schedule_id: id }),
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", path));
  return response;
}

async function roomCodes(): Promise<Record<number, string>> {
  const response = await roomRequest("rooms");
  if (!response.ok) return {};
  const { rooms }: { rooms: Room[] } = await response.json();
  return Object.fromEntries(rooms.map((room) => [room.id, room.code]));
}

export async function generateSchedule() {
  const response = await postSchedule("generate");
  if (!response)
    return {
      error: "Could not reach the schedule service. Try again.",
    } as const;
  if (!response.ok)
    return { error: String(await apiMessage(response)) } as const;
  const draft: Draft = await response.json();
  const codes = await roomCodes().catch(() => ({}) as Record<number, string>);
  return { draft, codes } as const;
}

export async function publishSchedule(id: number) {
  if (!Number.isSafeInteger(id) || id < 1) {
    return { error: "Invalid draft ID.", stale: true } as const;
  }
  const response = await postSchedule("publish", id);
  if (!response) {
    return {
      error:
        "Publication could not be confirmed. Check the audit log before retrying.",
      stale: false,
    } as const;
  }
  if (!response.ok) {
    return {
      error: String(await apiMessage(response)),
      stale: response.status === 409 || response.status === 404,
    } as const;
  }
  const publication: Publication = await response.json();
  revalidatePath("/admin");
  revalidatePath("/admin/audit-log");
  revalidatePath("/rooms", "layout");
  return { publication } as const;
}
