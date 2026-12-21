import { catalogLabel } from "../../lib/rooms";

export type Requirement = {
  field: string;
  value: string;
  label: string;
  or: boolean;
};

// The API reads the links in this order, with one chip per equipment item.
export function requirements(data: URLSearchParams | FormData) {
  const links = String(data.get("match") || "and").split(",");
  const result: Requirement[] = [];
  for (const field of ["building", "min_capacity", "room_type", "equipment"]) {
    const values = data.getAll(field).map(String);
    for (const raw of field === "equipment" ? values.join(",").split(",") : values) {
      const value = raw.trim();
      if (!value) continue;
      const label = field === "building" ? "Building " + value
        : field === "min_capacity" ? value + "+ seats" : catalogLabel(value);
      const link = links.length === 1 ? links[0] : links[result.length - 1];
      result.push({ field, value, label, or: result.length > 0 && link === "or" });
    }
  }
  return result;
}

export function matchValue(items: Requirement[]) {
  const links = items.slice(1).map((item) => item.or ? "or" : "and");
  return new Set(links).size > 1 ? links.join(",") : links[0];
}

// Removing a chip must not join previously separate groups.
export function reconcile(previous: Requirement[], next: Requirement[]) {
  const positions = next.map(({ field, value }) =>
    previous.findIndex((item) => item.field === field &&
      (field !== "equipment" || item.value === value)),
  );
  return next.map((item, index) => {
    const left = positions[index - 1] ?? -1;
    const right = positions[index];
    const or = left >= 0 && right > left &&
      previous.slice(left + 1, right + 1).every((part) => part.or);
    return { ...item, or };
  });
}
