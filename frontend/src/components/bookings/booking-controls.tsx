"use client";
import { ActionLabel } from "../shared/action-label";
import { useState } from "react";
import { useFeedback, FieldError } from "../shared/feedback";
import { fieldProps } from "../../lib/feedback";
import { changeBooking } from "../../app/bookings/actions";

type Booking = { id: number; title: string; start: string; end: string };
type Mode = "cancel" | "move";

export function BookingControls({ booking }: { booking: Booking }) {
  const [mode, setMode] = useState<Mode>();
  return (
    <div className="sm:col-span-full">
      {mode ? (
        <EditBooking
          booking={booking}
          mode={mode}
          close={() => setMode(undefined)}
        />
      ) : (
        <div className="flex gap-5 text-sm font-medium underline-offset-4">
          <button
            className="py-2 text-campus-700 underline"
            onClick={() => setMode("move")}
          >
            <ActionLabel leading icon="clock">Reschedule</ActionLabel>
          </button>
          <button
            className="py-2 text-red-800 underline"
            onClick={() => setMode("cancel")}
          >
            <ActionLabel leading icon="close">Cancel booking</ActionLabel>
          </button>
        </div>
      )}
    </div>
  );
}

function EditBooking({
  booking,
  mode,
  close,
}: {
  booking: Booking;
  mode: Mode;
  close: () => void;
}) {
  const cancel = mode === "cancel";
  const { submit, pending, errors } = useFeedback(async (data) => {
    const result = await changeBooking(booking.id, mode, data);
    if (result.success) close();
    return result;
  });
  return (
    <form
      onSubmit={submit}
      noValidate
      className="reveal-panel mt-2 grid gap-4 rounded-lg bg-campus-50 p-4"
    >
      <p className="font-medium wrap-anywhere">
        {cancel
          ? "Cancel “" + booking.title + "” and release this slot?"
          : "Choose a new time in Baku"}
      </p>
      {!cancel && (
        <div className="grid gap-3 sm:grid-cols-2">
          {(["start", "end"] as const).map((field) => {
            const name = field + "-" + booking.id;
            return (
              <label
                key={field}
                className="grid min-w-0 content-start gap-1 text-sm"
              >
                {field === "start" ? "Start" : "End"}
                <input
                  className="auth-input min-w-0"
                  type="datetime-local"
                  name={field}
                  required
                  defaultValue={booking[field]}
                  {...fieldProps(name, errors[field])}
                />
                <FieldError name={name} message={errors[field]} />
              </label>
            );
          })}
        </div>
      )}
      <div className="flex flex-wrap gap-4">
        <button
          className={
            cancel
              ? "rounded-lg bg-red-800 px-4 py-3 text-white"
              : "room-button"
          }
          disabled={pending}
        >
          <ActionLabel icon="check">
            {pending
              ? "Saving…"
              : cancel
                ? "Confirm cancellation"
                : "Save new time"}
          </ActionLabel>
        </button>
        <button type="button" onClick={close} disabled={pending}>
          <ActionLabel leading icon="back">Keep booking</ActionLabel>
        </button>
      </div>
    </form>
  );
}
