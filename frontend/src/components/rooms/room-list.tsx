import Link from "next/link";
import { RoomResults } from "../shared/motion";
import { catalogLabel, type Room } from "../../lib/rooms";

export function RoomList({
  rooms,
  filters,
}: {
  rooms: Room[];
  filters: URLSearchParams;
}) {
  return (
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
  );
}
