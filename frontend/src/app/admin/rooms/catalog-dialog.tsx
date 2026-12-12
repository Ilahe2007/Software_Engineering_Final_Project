"use client";

import { useEffect, useRef } from "react";
import { FieldError, useFeedback } from "../../../components/feedback";
import { fieldProps } from "../../../lib/feedback";
import type { Room } from "../../../lib/rooms";
import { updateCatalog } from "./actions";
import {
  itemLabel,
  tabs,
  type Catalog,
  type CatalogItem,
  type Category,
} from "./catalog";

export type Selection =
  | { mode: "create"; item?: never }
  | { mode: "edit" | "remove"; item: CatalogItem };

function RoomFields({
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

export function CatalogDialog({
  category,
  catalog,
  selection,
  onClose,
}: {
  category: Category;
  catalog: Catalog;
  selection: Selection;
  onClose: (message: string) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { mode, item } = selection;
  const removing = mode === "remove";
  const room = category === "rooms";
  const action = room ? "Deactivate" : "Delete";
  const title = removing
    ? action + " " + itemLabel(item) + "?"
    : (mode === "create" ? "Add " : "Edit ") + tabs[category].singular;

  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);

  const { submit, pending, errors, result } = useFeedback(async (data) => {
    const feedback = await updateCatalog(
      category,
      item?.id ?? null,
      removing ? null : data,
    );
    if (!feedback.error && !feedback.errors) {
      if (removing)
        onClose(itemLabel(item) + (room ? " deactivated" : " deleted"));
      else onClose("Changes saved");
    }
    return feedback;
  });
  return (
    <dialog
      ref={dialog}
      aria-labelledby="editor-heading"
      className="m-auto max-h-[92dvh] w-[calc(100%-2rem)] max-w-xl overscroll-contain rounded-xl bg-white text-ink backdrop:bg-ink/40"
      onCancel={(event) => {
        event.preventDefault();
        if (!pending) onClose("");
      }}
    >
      <h2
        id="editor-heading"
        className="wrap-anywhere px-5 pt-5 pb-4 text-2xl font-semibold sm:px-6 sm:pt-6"
      >
        {title}
      </h2>
      <form noValidate onSubmit={submit}>
        <fieldset
          disabled={pending}
          className="grid grid-cols-2 gap-3 px-5 pb-4 text-sm sm:gap-4 sm:px-6 [&>label]:grid [&>label]:min-w-0 [&>label]:gap-1 [&_input]:min-w-0 [&_select]:min-w-0"
        >
          {removing ? (
            <p className="col-span-full text-base">
              {room
                ? "This room will disappear from Room Finder. Its booking history will be kept."
                : "This removes the item from the catalog."}
            </p>
          ) : room ? (
            <RoomFields
              room={item && "code" in item ? item : undefined}
              catalog={catalog}
              errors={errors}
            />
          ) : (
            <>
              <label className="col-span-full">
                Name
                <input
                  className="auth-input"
                  name="name"
                  {...fieldProps("name", errors.name)}
                  required
                  maxLength={50}
                  defaultValue={item?.name ?? ""}
                />
                <FieldError name="name" message={errors.name} />
              </label>
              {category === "room-types" && (
                <label className="col-span-full">
                  Description (optional)
                  <textarea
                    name="description"
                    {...fieldProps("description", errors.description)}
                    maxLength={255}
                    rows={3}
                    className="rounded-lg border border-input-border p-3 text-base"
                    defaultValue={
                      item && "description" in item
                        ? (item.description ?? "")
                        : ""
                    }
                  />
                  <FieldError name="description" message={errors.description} />
                </label>
              )}
            </>
          )}
        </fieldset>
        {result.error && (
          <p
            role="alert"
            className="mx-5 mb-4 wrap-anywhere border-l-2 border-red-800 bg-red-50 p-3 text-sm text-red-900 sm:mx-6"
          >
            {result.error}
          </p>
        )}
        <div className="sticky bottom-0 flex justify-end gap-5 border-t border-ink/10 bg-white px-5 py-4 sm:px-6">
          <button
            className="cursor-pointer font-medium text-ink-secondary hover:underline"
            type="button"
            disabled={pending}
            onClick={() => onClose("")}
          >
            Cancel
          </button>
          <button
            disabled={pending}
            className={
              removing
                ? "rounded-lg bg-red-800 px-4 py-3 font-medium text-white"
                : "room-button"
            }
          >
            {pending ? "Saving…" : removing ? action : "Save changes"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
