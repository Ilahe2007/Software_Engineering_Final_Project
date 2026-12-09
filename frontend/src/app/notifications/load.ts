"use server";

import { redirect } from "next/navigation";
import { requireToken } from "../../lib/flask-auth";
import { authPageHref } from "../../lib/return-path";
import { roomRequest } from "../../lib/rooms";

export type Notification = {
  event_id: string;
  event_type: string;
  occurred_at: string;
  message: string;
  booking_id?: number;
};

const pageSize = 20;

export async function loadNotifications(offset: number) {
  const token = await requireToken("/notifications");
  if (!Number.isSafeInteger(offset) || offset < 0) throw new Error("Invalid offset");
  const response = await roomRequest(`notifications/me?limit=${pageSize + 1}&offset=${offset}`, {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  if (response?.status === 401) redirect(authPageHref("/login", "/notifications"));
  if (!response?.ok) return null;
  const { notifications }: { notifications: Notification[] } = await response.json();
  return {
    items: notifications.slice(0, pageSize),
    next: notifications.length > pageSize ? offset + pageSize : null,
  };
}
