import type { Room } from "../../../lib/rooms";

export const tabs = {
  rooms: { label: "Rooms", singular: "room" },
  "room-types": { label: "Room Types", singular: "room type" },
  equipment: { label: "Equipment", singular: "equipment" },
};

export type Category = keyof typeof tabs;
export type NamedItem = {
  id: number;
  name: string;
  description?: string | null;
};
export type CatalogItem = Room | NamedItem;
export type Catalog = {
  rooms: Room[];
  "room-types": NamedItem[];
  equipment: NamedItem[];
};

export function isCategory(value: unknown): value is Category {
  return typeof value === "string" && Object.hasOwn(tabs, value);
}

export function itemLabel(item: CatalogItem) {
  return "code" in item ? item.code : item.name;
}
