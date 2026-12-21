"use client";

import { ActionLabel } from "../../shared/action-label";
import { useEffect, useRef } from "react";
import { FieldError, useFeedback } from "../../shared/feedback";
import { fieldProps } from "../../../lib/feedback";
import { RoomFields } from "./room-fields";
import { updateCatalog } from "../../../app/admin/rooms/actions";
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
            <ActionLabel leading icon="back">
              Cancel
            </ActionLabel>
          </button>
          <button
            disabled={pending}
            className={
              removing
                ? "rounded-lg bg-red-800 px-4 py-3 font-medium text-white"
                : "room-button"
            }
          >
            <ActionLabel icon={removing ? "trash" : "check"}>
              {pending ? "Saving…" : removing ? action : "Save changes"}
            </ActionLabel>
          </button>
        </div>
      </form>
    </dialog>
  );
}
