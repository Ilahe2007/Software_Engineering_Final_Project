import { failure, fieldProps } from "../../lib/feedback";
import { FieldError, PageError } from "../../components/feedback";
import { FindRoomsButton, RoomResults } from "../../components/motion";
import Link from "next/link";
import {
  roomFilters,
  roomRequest,
  type Query,
  type Room,
  type RoomDay,
} from "../../lib/rooms";

export const metadata = { title: "Room finder" };

const fields = [
  ["date", "Date", "date"],
  ["start", "Start time", "time"],
  ["end", "End time", "time"],
  ["building", "Building", "text"],
  ["min_capacity", "Minimum seats", "number"],
  ["room_type", "Room type", "text"],
  ["equipment", "Equipment", "text"],
];

export default async function RoomFinder({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const filters = roomFilters(await searchParams);
  const date = filters.get("date")!;
  const start = filters.get("start");
  const end = filters.get("end");
  const types = await roomRequest("room-types")
    .then((response) => (response.ok ? response.json() : []))
    .catch(() => []);
  let rooms: Room[] = [];
  let error = "";
  let errors: Record<string, string> = {};
  if (Boolean(start) !== Boolean(end))
    errors[start ? "end" : "start"] = start
      ? "Enter an end time."
      : "Enter a start time.";
  else if (start && end && start >= end)
    errors.end = "Choose a time after the start.";
  else {
    const query = new URLSearchParams(filters);
    if (start && end) {
      query.delete("date");
      query.set("start", date + "T" + start);
      query.set("end", date + "T" + end);
    }
    const response = await roomRequest("availability?" + query).catch(
      () => null,
    );
    if (!response)
      error = "Room availability is unavailable. Please try again.";
    else if (!response.ok) {
      const result = await failure(
        response,
        [...fields.map(([name]) => name), "time"],
        "Could not load room availability. Try again.",
      );
      errors = result.errors ?? {};
      if (errors.time) errors.start = errors.time;
      error = result.error ?? "";
    } else {
      const data = await response.json();
      rooms = start
        ? data.free_rooms
        : data.rooms.map((day: RoomDay) => day.room);
    }
  }
  return (
    <>
      <h1 className="text-4xl font-semibold tracking-tight">Room finder</h1>
      <form
        key={filters.toString()}
        action="/rooms"
        className="my-8 space-y-5 rounded-xl border border-ink/15 bg-white p-5 sm:p-6"
      >
        {["Date and time", "Room requirements"].map((group, index) => (
          <fieldset key={group} className="min-w-0">
            <legend className="mb-3 font-medium text-campus-700">
              {group}
            </legend>
            <div
              className={
                index === 0
                  ? "grid grid-cols-2 gap-3 sm:grid-cols-3"
                  : "grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
              }
            >
              {(index === 0 ? fields.slice(0, 3) : fields.slice(3)).map(
                ([name, label, type]) => (
                  <label
                    className={
                      "grid min-w-0 gap-1 text-sm " +
                      (name === "date" ? "col-span-2 sm:col-span-1" : "")
                    }
                    key={name}
                  >
                    <span>
                      {label}
                      {type === "time" && (
                        <small className="ml-1 text-ink-muted">
                          (optional)
                        </small>
                      )}
                    </span>
                    <input
                      name={name}
                      {...fieldProps(name, errors[name])}
                      type={type}
                      list={name === "room_type" ? "room-types" : undefined}
                      defaultValue={filters.get(name) || ""}
                      required={name === "date"}
                      min={type === "number" ? 1 : undefined}
                      placeholder={
                        name === "equipment"
                          ? "projector, whiteboard"
                          : undefined
                      }
                      className="auth-input"
                    />
                    <FieldError name={name} message={errors[name]} />
                  </label>
                ),
              )}
            </div>
          </fieldset>
        ))}
        <datalist id="room-types">
          {types.map((type: { name: string }) => (
            <option key={type.name} value={type.name} />
          ))}
        </datalist>
        <div className="flex items-center gap-5 border-t border-ink/10 pt-4">
          <FindRoomsButton />
          <Link
            className="py-2 text-sm underline underline-offset-4"
            href="/rooms"
          >
            Clear filters
          </Link>
        </div>
      </form>
      {error ? (
        <PageError message={error} />
      ) : Object.keys(errors).length ? null : (
        <>
          <h2 className="mb-4 text-xl font-semibold">
            {rooms.length} {rooms.length === 1 ? "room" : "rooms"} found
          </h2>
          {rooms.length === 0 && (
            <p>Try a different time or clear some filters to find a room.</p>
          )}
          {rooms.length > 0 && (
            <div
              aria-hidden="true"
              className="hidden px-4 pb-2 text-sm font-medium text-ink-secondary sm:grid sm:grid-cols-[1.1fr_.6fr_1.5fr_6rem] sm:gap-2"
            >
              <span>Room</span>
              <span>Capacity</span>
              <span>Equipment</span>
            </div>
          )}
          <RoomResults>
            {rooms.map((room) => (
              <li
                key={room.id}
                className="grid gap-2 rounded-lg border border-campus-700/20 bg-white p-4 sm:grid-cols-[1.1fr_.6fr_1.5fr_6rem] sm:items-center sm:rounded-none sm:border-x-0 sm:border-t-0"
              >
                <div>
                  <strong className="font-mono text-lg font-medium text-campus-700">
                    {room.code}
                  </strong>
                  <p className="text-sm text-ink-secondary">
                    Building {room.building}
                  </p>
                </div>
                <span>{room.capacity} seats</span>
                <span className="text-sm">
                  {room.equipment.join(", ") || "No equipment listed"}
                </span>
                <Link
                  href={"/rooms/" + room.id + "?" + filters}
                  aria-label={"View room " + room.code}
                  className="font-medium text-campus-700 underline"
                >
                  View room
                </Link>
              </li>
            ))}
          </RoomResults>
        </>
      )}
    </>
  );
}
