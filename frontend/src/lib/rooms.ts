export function catalogLabel(name: string) {
  const label = name.replaceAll("_", " ");
  return label.charAt(0).toUpperCase() + label.slice(1);
}

export type Room = {
  id: number;
  code: string;
  name: string | null;
  building: string;
  floor: number | null;
  capacity: number;
  room_type: string;
  equipment: string[];
};
export type Slot = { start: string; end: string; kind?: string };
export type RoomDay = { room: Room; free: Slot[]; busy: Slot[] };
export type Query = Record<string, string | string[] | undefined>;

export function roomFilters(query: Query) {
  const filters = new URLSearchParams();
  for (const key of [
    "date",
    "start",
    "end",
    "building",
    "min_capacity",
    "room_type",
    "equipment",
  ]) {
    const raw = query[key];
    const value =
      key === "equipment" && Array.isArray(raw) ? raw.join(",") : raw;
    if (typeof value === "string" && value.trim())
      filters.set(key, value.trim());
  }
  if (typeof query.match === "string" && /^(and|or)(,(and|or))*$/i.test(query.match))
    filters.set("match", query.match.toLowerCase());
  if (!filters.has("date")) filters.set("date", campusTime().slice(0, 10));
  return filters;
}

export function campusTime(offsetMinutes = 0) {
  const date = new Date(Date.now() + offsetMinutes * 60000);
  return new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Baku",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  })
    .format(date)
    .replace(" ", "T");
}

export async function roomRequest(path: string, init?: RequestInit) {
  const origin = process.env.FLASK_API_ORIGIN || "http://127.0.0.1:5000";
  return fetch(new URL("/api/v1/" + path, origin), {
    ...init,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
}

export async function apiMessage(response: Response) {
  const data = await response.json().catch(() => ({}));
  if (data.details)
    return Object.entries(data.details)
      .map(([key, value]) => key + ": " + value)
      .join(". ");
  return (
    data.message || "The request could not be completed. Please try again."
  );
}
