import { FieldError } from "../../../components/feedback";
import { fieldProps } from "../../../lib/feedback";
import type { Room } from "../../../lib/rooms";
import type { Catalog } from "./catalog";

export function RoomFields({
  room,
  catalog,
  errors,
}: {
  room?: Room;
  catalog: Catalog;
  errors: Record<string, string>;
}) {
  return (
    <>
      <label className="col-span-full sm:col-span-1">
        Room code
        <input
          className="auth-input"
          name="code"
          {...fieldProps("code", errors.code)}
          required
          maxLength={20}
          defaultValue={room?.code}
        />
        <FieldError name="code" message={errors.code} />
      </label>
      <label className="col-span-full sm:col-span-1">
        Room name (optional)
        <input
          className="auth-input"
          name="name"
          {...fieldProps("name", errors.name)}
          maxLength={100}
          defaultValue={room?.name ?? ""}
        />
        <FieldError name="name" message={errors.name} />
      </label>
      <label>
        Building
        <input
          className="auth-input"
          name="building"
          {...fieldProps("building", errors.building)}
          required
          maxLength={50}
          defaultValue={room?.building}
        />
        <FieldError name="building" message={errors.building} />
      </label>
      <label>
        Floor (optional)
        <input
          className="auth-input"
          name="floor"
          {...fieldProps("floor", errors.floor)}
          type="number"
          defaultValue={room?.floor ?? ""}
        />
        <FieldError name="floor" message={errors.floor} />
      </label>
      <label>
        Capacity
        <input
          className="auth-input"
          name="capacity"
          {...fieldProps("capacity", errors.capacity)}
          type="number"
          required
          min={1}
          defaultValue={room?.capacity}
        />
        <FieldError name="capacity" message={errors.capacity} />
      </label>
      <label>
        Room type
        <select
          className="auth-input"
          name="room_type"
          {...fieldProps("room_type", errors.room_type)}
          required
          defaultValue={room?.room_type ?? ""}
        >
          <option disabled value="">
            Choose a type
          </option>
          {catalog["room-types"].map((type) => (
            <option key={type.id} value={type.name}>
              {type.name.replaceAll("_", " ")}
            </option>
          ))}
        </select>
        <FieldError name="room_type" message={errors.room_type} />
      </label>
      {catalog.equipment.length > 0 && (
        <fieldset className="col-span-full">
          <legend className="mb-1 font-medium">Equipment</legend>
          <div className="flex flex-wrap gap-x-5 gap-y-2">
            {catalog.equipment.map((item) => (
              <label
                key={item.id}
                className="flex min-h-10 cursor-pointer items-center gap-2 wrap-anywhere"
              >
                <input
                  type="checkbox"
                  name="equipment"
                  {...fieldProps("equipment", errors.equipment)}
                  value={item.name}
                  className="size-4 accent-campus-700"
                  defaultChecked={room?.equipment.includes(item.name)}
                />
                {item.name.replaceAll("_", " ")}
              </label>
            ))}
          </div>
          <FieldError name="equipment" message={errors.equipment} />
        </fieldset>
      )}
    </>
  );
}
