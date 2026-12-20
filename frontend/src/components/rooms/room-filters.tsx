import Link from "next/link";
import { FieldError } from "../shared/feedback";
import { FindRoomsButton } from "../shared/motion";
import { fieldProps } from "../../lib/feedback";
import { catalogLabel, type Room } from "../../lib/rooms";
import { EquipmentFilter } from "./equipment-filter";

export const fields = [
  ["date", "Date", "date"],
  ["start", "Start time", "time"],
  ["end", "End time", "time"],
  ["building", "Building", "text"],
  ["min_capacity", "Minimum seats", "number"],
  ["room_type", "Room type", "text"],
  ["equipment", "Equipment", "text"],
];

function options(values: string[]) {
  return [...new Set(values.filter(Boolean))].sort((a, b) =>
    a.localeCompare(b, "en", { numeric: true }),
  );
}

export function RoomFilters({
  filters,
  hasQuery,
  errors,
  inventory,
  types,
  items,
}: {
  filters: URLSearchParams;
  hasQuery: boolean;
  errors: Record<string, string>;
  inventory: Room[];
  types: { name: string }[] | null;
  items: { name: string }[] | null;
}) {
  const date = filters.get("date")!;
  const start = filters.get("start");
  const end = filters.get("end");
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
                            {name === "room_type" ? catalogLabel(value) : value}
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
        <EquipmentFilter
          equipment={equipment}
          selected={selected}
          loaded={items !== null}
          error={errors.equipment}
        />
        <div className="flex items-center gap-5 border-t border-ink/10 pt-4">
          <FindRoomsButton />
          {hasQuery ? (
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
  );
}
