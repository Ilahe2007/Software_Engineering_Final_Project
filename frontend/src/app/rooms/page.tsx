import { failure } from "../../lib/feedback";
import { PageError } from "../../components/shared/feedback";
import { RoomFilters, fields } from "../../components/rooms/room-filters";
import { RoomList } from "../../components/rooms/room-list";
import {
  roomFilters,
  roomRequest,
  type Query,
  type Room,
  type RoomDay,
} from "../../lib/rooms";

export const metadata = { title: "Room finder" };

async function loadCatalog<T>(path: string): Promise<T | null> {
  const response = await roomRequest(path).catch(() => null);
  return response?.ok ? response.json().catch(() => null) : null;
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
  return (
    <>
      <h1 className="text-4xl font-semibold tracking-tight">
        Find an avaiable room on campus
      </h1>
      <RoomFilters
        filters={filters}
        hasQuery={Object.keys(params).length > 0}
        errors={errors}
        inventory={allRooms?.rooms ?? rooms}
        types={types}
        items={items}
      />
      {error ? (
        <PageError message={error} />
      ) : Object.keys(errors).length ? null : (
        <RoomList rooms={rooms} filters={filters} />
      )}
    </>
  );
}
