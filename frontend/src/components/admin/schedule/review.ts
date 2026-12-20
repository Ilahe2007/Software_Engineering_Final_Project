import type { generateSchedule } from "../../../app/admin/schedule/actions";

export type Review = Extract<
  Awaited<ReturnType<typeof generateSchedule>>,
  { draft: object }
>;

export function parseRecipients(value = "") {
  if (!value.trim()) return [];
  const tokens = value.split(",").map((id) => id.trim());
  if (tokens.some((id) => !/^[1-9]\d*$/.test(id) || Number(id) > 2147483647))
    return null;
  return Array.from(new Set(tokens.map(Number)));
}
