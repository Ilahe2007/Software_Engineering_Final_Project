import { failure, fieldProps } from "../../lib/feedback";
import { FieldError, PageError } from "../../components/feedback";
import { FindRoomsButton, RoomResults } from "../../components/motion";
import Link from "next/link";
import {
  catalogLabel,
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

async function loadCatalog<T>(path: string): Promise<T | null> {
  const response = await roomRequest(path).catch(() => null);
  return response?.ok ? response.json().catch(() => null) : null;
}

function options(values: string[]) {
  return [...new Set(values.filter(Boolean))].sort((a, b) =>
    a.localeCompare(b, "en", { numeric: true }),
  );
}

export default async function RoomFinder({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const params = await searchParams;
  const filters = roomFilters(params);
  const date = filters.get("date")!;
  const start = filters.get("start");
  const end = filters.get("end");
  const catalog = Promise.all([
    loadCatalog<{ rooms: Room[] }>("rooms"),
    loadCatalog<{ name: string }[]>("room-types"),
    loadCatalog<{ name: string }[]>("equipment"),
  ]);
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
  const [allRooms, types, items] = await catalog;
  const inventory = allRooms?.rooms ?? rooms;
  const selected = (filters.get("equipment") ?? "")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);
  const equipment = options([
    ...selected,
    ...(items ?? []).map((item) => item.name),
    ...inventory.flatMap((room) => room.equipment),
  ]);
  const choices: Record<string, string[]> = {
    building: options([
      ...inventory.map((room) => room.building),
      filters.get("building") ?? "",
    ]),
    room_type: options([
      ...(types ?? []).map((type) => type.name),
      ...inventory.map((room) => room.room_type),
      filters.get("room_type") ?? "",
    ]),
  };
  const capacities = options(inventory.map((room) => String(room.capacity)));
  const summary = [
    date,
    start && end && start + "–" + end,
    filters.has("building") && "Building " + filters.get("building"),
    filters.has("min_capacity") && filters.get("min_capacity") + "+ seats",
    catalogLabel(filters.get("room_type") ?? ""),
    ...selected.map(catalogLabel),
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <>
      <h1 className="text-4xl font-semibold tracking-tight">Room finder</h1>
      <details
        key={filters.toString()}
        open={Object.keys(errors).length > 0}
        className="group my-6 rounded-xl border border-ink/15 bg-white"
      >
        <summary className="flex cursor-pointer list-none items-center gap-3 rounded-xl px-4 py-4 focus-visible:outline-campus-700 sm:px-6 [&::-webkit-details-marker]:hidden">
          <svg
            aria-hidden="true"
            width="20"
            height="20"
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            className="shrink-0 text-campus-700"
          >
            <path d="M2 6h4m4 0h8M2 14h8m4 0h4" />
            <circle cx="8" cy="6" r="2" />
            <circle cx="12" cy="14" r="2" />
          </svg>
          <span className="font-semibold text-campus-700">Filters</span>
          <span className="min-w-0 flex-1 truncate text-sm text-ink-secondary">
            {summary}
          </span>
          <svg
            aria-hidden="true"
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            className="shrink-0 motion-safe:transition-transform group-open:rotate-180"
          >
            <path d="m3 6 5 5 5-5" />
          </svg>
        </summary>
        <form
          action="/rooms"
          className="space-y-5 border-t border-ink/10 p-4 sm:p-6"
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
                    : "grid gap-3 sm:grid-cols-2 lg:grid-cols-3"
                }
              >
                {(index === 0 ? fields.slice(0, 3) : fields.slice(3, 6)).map(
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
                      {choices[name] ? (
                        <select
                          name={name}
                          defaultValue={filters.get(name) ?? ""}
                          className="auth-input"
                          {...fieldProps(name, errors[name])}
                        >
                          <option value="">
                            {name === "building"
                              ? "All buildings"
                              : "All room types"}
                          </option>
                          {choices[name].map((value) => (
                            <option key={value} value={value}>
                              {name === "room_type"
                                ? catalogLabel(value)
                                : value}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <input
                          name={name}
                          {...fieldProps(name, errors[name])}
                          type={type}
                          list={type === "number" ? "seat-options" : undefined}
                          defaultValue={filters.get(name) || ""}
                          required={name === "date"}
                          min={type === "number" ? 1 : undefined}
                          placeholder={
                            type === "number" ? "Any capacity" : "Any"
                          }
                          className="auth-input"
                        />
                      )}
                      <FieldError name={name} message={errors[name]} />
                    </label>
                  ),
                )}
              </div>
            </fieldset>
          ))}
          <datalist id="seat-options">
            {capacities.map((value) => (
              <option key={value} value={value} />
            ))}
          </datalist>
          <fieldset
            className="min-w-0"
            {...fieldProps("equipment", errors.equipment)}
          >
            <legend className="mb-2 text-sm">Equipment</legend>
            {equipment.length ? (
              <div className="flex max-h-44 flex-wrap gap-2 overflow-y-auto p-1">
                {equipment.map((item) => (
                  <label
                    key={item}
                    className="flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-ink/15 px-3 text-sm wrap-anywhere has-checked:border-campus-700 has-checked:bg-campus-50"
                  >
                    <input
                      type="checkbox"
                      name="equipment"
                      value={item}
                      defaultChecked={selected.includes(item)}
                      className="size-4 shrink-0 accent-campus-700"
                    />
                    {catalogLabel(item)}
                  </label>
                ))}
              </div>
            ) : items ? (
              <p className="text-sm text-ink-secondary">
                No equipment in the catalog yet.
              </p>
            ) : (
              <input
                aria-label="Equipment"
                name="equipment"
                className="auth-input"
                placeholder="projector, whiteboard"
              />
            )}
            <FieldError name="equipment" message={errors.equipment} />
          </fieldset>
          <div className="flex items-center gap-5 border-t border-ink/10 pt-4">
            <FindRoomsButton />
            {Object.keys(params).length ? (
              <Link
                href="/rooms"
                className="py-2 text-sm underline underline-offset-4"
              >
                Clear filters
              </Link>
            ) : (
              <button
                type="reset"
                className="py-2 text-sm underline underline-offset-4"
              >
                Clear filters
              </button>
            )}
          </div>
        </form>
      </details>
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
                  {room.equipment.map(catalogLabel).join(", ") ||
                    "No equipment listed"}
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
