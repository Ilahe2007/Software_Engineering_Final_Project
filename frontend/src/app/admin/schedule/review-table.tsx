import { FieldError } from "../../../components/feedback";
import { fieldProps } from "../../../lib/feedback";
import { Counter } from "../../../components/motion";
import { parseRecipients, type Review } from "./review";

const rejectionLabels: Record<string, string> = {
  insufficient_capacity: "Too few seats",
  missing_equipment: "Missing required equipment",
  room_type_mismatch: "Wrong room type",
  occupied: "Room already in use",
};

export function ReviewTable({
  draft,
  titles,
  codes,
  reassign,
  recipients,
  update,
  invalid,
  disabled,
}: Review & {
  reassign: (activity: number, room: number) => void;
  recipients: Record<number, string>;
  update: (id: number, value: string) => void;
  invalid: boolean;
  disabled: boolean;
}) {
  const roomLabel = (id: number) => codes[id] ?? "Room #" + id;
  return (
    <>
      <dl className="mb-5 grid grid-cols-3 divide-x divide-ink/10 rounded-xl border border-ink/10 bg-white py-4 text-center text-sm [&_dd]:mt-1 [&_dd]:font-mono [&_dd]:text-xl">
        <div>
          <dt>Draft ID</dt>
          <dd>#{draft.schedule_id}</dd>
        </div>
        <div>
          <dt>Assignments</dt>
          <dd>
            <Counter value={draft.assignments.length} />
          </dd>
        </div>
        <div
          className={
            draft.conflicts.length ? "font-semibold text-amber-900" : undefined
          }
        >
          <dt>Conflicts</dt>
          <dd>
            <Counter value={draft.conflicts.length} />
          </dd>
        </div>
      </dl>
      {draft.conflicts.length > 0 && (
        <section className="mb-5 rounded-xl border border-amber-900/15 bg-amber-50 px-5 pt-4 pb-1">
          <h2 className="text-lg font-semibold text-amber-900">
            Unassigned activities
          </h2>
          <p className="mt-1 mb-3 text-sm text-ink-secondary">
            Changing an assigned room retries unassigned activities. If
            conflicts remain, update the rooms or activities and generate a new
            draft.
          </p>
          {draft.conflicts.map((conflict) => (
            <details
              key={conflict.activity_id}
              className="border-t border-ink/10 open:pb-4"
            >
              <summary className="cursor-pointer py-3 font-medium marker:text-amber-900 hover:underline">
                Activity{" "}
                <span className="font-mono">#{conflict.activity_id}</span>{" "}
                {titles[conflict.activity_id]}
              </summary>
              {conflict.room_rejections.length === 0 && (
                <p className="text-sm">No active rooms were available.</p>
              )}
              <ul className="grid grid-cols-[minmax(0,max-content)_1fr] gap-x-4 gap-y-2 text-sm">
                {conflict.room_rejections.map(({ room_id, reasons }) => (
                  <li
                    key={room_id}
                    className="col-span-2 grid grid-cols-subgrid"
                  >
                    <span className="max-w-32 font-mono wrap-anywhere">
                      {roomLabel(room_id)}
                    </span>
                    <span>
                      {reasons
                        .map(
                          (reason) =>
                            rejectionLabels[reason] ??
                            reason.replaceAll("_", " "),
                        )
                        .join(" · ")}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          ))}
        </section>
      )}
      <section className="overflow-hidden rounded-xl border border-ink/10 bg-white">
        <h2 className="px-5 py-4 text-lg font-semibold">Proposed rooms</h2>
        {draft.assignments.length === 0 ? (
          <p className="px-5 pb-5">No rooms assigned.</p>
        ) : (
          <>
            <p
              id="recipient-help"
              className="px-5 pb-4 text-sm text-ink-secondary"
            >
              Enter the affected teachers’ and students’ account IDs, separated
              by commas. Leave blank to skip notifications for an activity.
            </p>
            <table className="w-full table-fixed text-left text-sm [&_td]:px-2 sm:[&_td]:px-5 [&_td]:py-3 [&_th]:px-2 sm:[&_th]:px-5 [&_th]:py-3 [&_th]:font-medium">
              <thead className="bg-campus-50 text-sm text-ink-secondary">
                <tr>
                  <th scope="col" className="w-1/3 sm:w-2/5">
                    Activity
                  </th>
                  <th scope="col" className="w-1/3 sm:w-1/4">
                    Room
                  </th>
                  <th scope="col">Recipient IDs</th>
                </tr>
              </thead>
              <tbody>
                {draft.assignments.map(({ activity_id, room_id }) => (
                  <tr
                    key={activity_id}
                    className="border-t border-ink/10 font-mono hover:bg-campus-50"
                  >
                    <td className="wrap-anywhere">
                      #{activity_id}
                      <span className="block font-sans text-ink-secondary">
                        {titles[activity_id]}
                      </span>
                    </td>
                    <td className="wrap-anywhere text-campus-700">
                      <select
                        aria-label={`Room for activity #${activity_id}`}
                        className="h-10 w-full min-w-0 rounded-lg border border-ink/30 bg-white px-1 sm:px-3"
                        disabled={disabled || !codes[room_id]}
                        value={room_id}
                        onChange={(event) =>
                          reassign(activity_id, Number(event.target.value))
                        }
                      >
                        {!codes[room_id] && (
                          <option value={room_id}>{roomLabel(room_id)}</option>
                        )}
                        {Object.entries(codes).map(([id, code]) => (
                          <option key={id} value={id}>
                            {code}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="font-sans">
                      <RecipientField
                        id={activity_id}
                        value={recipients[activity_id] ?? ""}
                        update={update}
                        invalid={invalid}
                        disabled={disabled}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </section>
    </>
  );
}

function RecipientField({
  id,
  value,
  update,
  invalid,
  disabled,
}: {
  id: number;
  value: string;
  update: (id: number, value: string) => void;
  invalid: boolean;
  disabled: boolean;
}) {
  const name = "recipients-" + id;
  const error = !parseRecipients(value)
    ? "Use positive account IDs separated by commas."
    : invalid && value.trim()
      ? "Check that these IDs belong to active students or teachers."
      : undefined;
  return (
    <>
      <input
        className="auth-input h-10 min-w-0 font-mono text-sm"
        disabled={disabled}
        aria-label={"Recipients for activity #" + id}
        value={value}
        onChange={(event) => update(id, event.target.value)}
        {...fieldProps(name, error, "recipient-help")}
      />
      <FieldError name={name} message={error} />
    </>
  );
}
