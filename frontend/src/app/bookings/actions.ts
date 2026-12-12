"use server";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requireToken } from "../../lib/flask-auth";
import { failure, type Feedback } from "../../lib/feedback";
import { authPageHref } from "../../lib/return-path";
import { roomRequest } from "../../lib/rooms";

export async function changeBooking(
  id: number,
  mode: "cancel" | "move",
  form: FormData,
): Promise<Feedback> {
  const token = await requireToken("/bookings");
  if (!Number.isSafeInteger(id) || id < 1 || !["cancel", "move"].includes(mode))
    return { error: "Invalid booking." };
  const cancel = mode === "cancel";
  const start = form.get("start"),
    end = form.get("end");
  if (!cancel && (!start || !end))
    return {
      errors: {
        ...(!start && { start: "Choose a start date and time." }),
        ...(!end && { end: "Choose an end date and time." }),
      },
    };
  const response = await roomRequest("bookings/" + id, {
    method: cancel ? "DELETE" : "PATCH",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: cancel ? undefined : JSON.stringify({ start, end }),
  }).catch(() => null);
  if (!response)
    return {
      error:
        "Could not confirm this change. Reload My Bookings before trying again.",
    };
  if (response.status === 401) redirect(authPageHref("/login", "/bookings"));
  if (!response.ok)
    return failure(
      response,
      ["start", "end"],
      "Could not change this booking. Try again.",
    );
  revalidatePath("/bookings");
  revalidatePath("/rooms", "layout");
  revalidatePath("/notifications");
  return { success: cancel ? "Booking cancelled" : "Booking rescheduled" };
}
