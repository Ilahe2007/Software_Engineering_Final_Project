import { FieldError } from "../shared/feedback";
import { fieldProps } from "../../lib/feedback";
import { catalogLabel } from "../../lib/rooms";

export function EquipmentFilter({
  equipment,
  selected,
  loaded,
  error,
}: {
  equipment: string[];
  selected: string[];
  loaded: boolean;
  error?: string;
}) {
  return (
    <fieldset
      className="min-w-0"
      {...fieldProps("equipment", error)}
    >
      <legend className="mb-2 text-sm">Equipment</legend>
      {equipment.length ? (
        <div className="flex max-h-44 flex-wrap gap-2 overflow-y-auto p-1">
          {equipment.map((item) => (
            <label
              key={item}
              className="flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-ink/15 px-3 text-sm wrap-anywhere has-checked:border-campus-700 has-checked:bg-campus-50"
            >
              <input
                type="checkbox"
                name="equipment"
                value={item}
                defaultChecked={selected.includes(item)}
                className="size-4 shrink-0 accent-campus-700"
              />
              {catalogLabel(item)}
            </label>
          ))}
        </div>
      ) : loaded ? (
        <p className="text-sm text-ink-secondary">
          No equipment in the catalog yet.
        </p>
      ) : (
        <input
          aria-label="Equipment"
          name="equipment"
          className="auth-input"
          placeholder="projector, whiteboard"
        />
      )}
      <FieldError name="equipment" message={error} />
    </fieldset>
  );
}
