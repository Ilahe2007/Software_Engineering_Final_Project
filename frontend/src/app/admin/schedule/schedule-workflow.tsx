"use client";

import { useToast, FieldError } from "../../../components/feedback";
import { fieldProps } from "../../../lib/feedback";
import { Counter } from "../../../components/motion";
import Link from "next/link";
import { useState, useTransition } from "react";
import { generateSchedule, publishSchedule, reassignRoom } from "./actions";

type Review = Extract<
  Awaited<ReturnType<typeof generateSchedule>>,
  { draft: object }
>;
type Stage = "Generate" | "Review" | "Publish";
const stages: Stage[] = ["Generate", "Review", "Publish"];
const rejectionLabels: Record<string, string> = {
  insufficient_capacity: "Too few seats",
  missing_equipment: "Missing required equipment",
  room_type_mismatch: "Wrong room type",
  occupied: "Room already in use",
};

function parseRecipients(value = "") {
  if (!value.trim()) return [];
  const tokens = value.split(",").map((id) => id.trim());
  if (tokens.some((id) => !/^[1-9]\d*$/.test(id) || Number(id) > 2147483647))
    return null;
  return Array.from(new Set(tokens.map(Number)));
}

function ReviewTable({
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

export function ScheduleWorkflow() {
  const notify = useToast();
  const [recipients, setRecipients] = useState<Record<number, string>>({});
  const [invalid, setInvalid] = useState(false);
  const [review, setReview] = useState<Review>();
  const [stage, setStage] = useState<Stage>("Generate");
  const [backward, setBackward] = useState(false);
  function moveTo(next: Stage) {
    setBackward(stages.indexOf(next) < stages.indexOf(stage));
    setStage(next);
  }
  const [published, setPublished] = useState(false);
  const [stale, setStale] = useState(false);
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();
  const draft = review?.draft;
  const participants = (draft?.assignments ?? [])
    .map(({ activity_id }) => ({
      activity_id,
      user_ids: parseRecipients(recipients[activity_id]) ?? [],
    }))
    .filter((entry) => entry.user_ids.length);
  const recipientIds = [
    ...new Set(participants.flatMap((entry) => entry.user_ids)),
  ];
  const ready =
    !invalid &&
    Object.values(recipients).every(
      (value) => parseRecipients(value) !== null,
    ) &&
    draft?.status === "draft" &&
    draft.assignments.length > 0 &&
    draft.conflicts.length === 0 &&
    draft.unassigned_activity_ids.length === 0 &&
    !stale;

  function reassign(activity: number, room: number) {
    if (!review || pending || stale) return;
    setError("");
    startTransition(async () => {
      const result = await reassignRoom(
        review.draft.schedule_id,
        activity,
        room,
      );
      if (!result.draft) {
        if ("stale" in result && result.stale) setStale(true);
        setError(result.error);
        notify("error", result.error);
        return;
      }
      setReview({ ...review, draft: result.draft });
      notify("success", "Draft room changed to " + review.codes[room]);
    });
  }

  function generate() {
    setError("");
    startTransition(async () => {
      const result = await generateSchedule();
      if (!result.draft) {
        notify("error", result.error);
        return;
      }
      setReview(result);
      setRecipients((previous) =>
        Object.fromEntries(
          result.draft.assignments.map(({ activity_id }) => [
            activity_id,
            previous[activity_id] ?? "",
          ]),
        ),
      );
      setInvalid(false);
      if (result.draft.conflicts.length)
        notify(
          "warning",
          "Draft generated with conflicts. Review the unassigned activities.",
        );
      else notify("success", "Schedule draft generated");
      setStale(false);
      setPublished(false);
      moveTo("Review");
    });
  }

  function publish() {
    if (!ready || published || stage !== "Publish") return;
    setError("");
    startTransition(async () => {
      const result = await publishSchedule(draft.schedule_id, participants);
      if (!result.publication) {
        if (result.participantsInvalid) setInvalid(true);
        else if (result.stale) {
          setError(result.error);
          notify("warning", result.error);
        } else notify("error", result.error);
        setStale(result.stale);
        moveTo("Review");
        return;
      }
      setPublished(true);
      notify(
        "success",
        "Schedule #" + result.publication.schedule_id + " published",
      );
    });
  }

  return (
    <div
      className={`tabular-nums **:focus-visible:outline-2 **:focus-visible:outline-offset-2 **:focus-visible:outline-campus-700 ${stage === "Review" ? "w-full" : "max-w-3xl"}`}
    >
      <ol
        aria-label="Schedule stages"
        className="mb-6 flex items-center gap-2 text-sm sm:gap-4"
      >
        {stages.map((name, index) => (
          <li
            key={name}
            aria-current={stage === name ? "step" : undefined}
            className="flex items-center gap-1 text-ink-secondary not-last:flex-1 not-last:after:h-px not-last:after:flex-1 not-last:after:bg-ink/20 aria-[current=step]:font-semibold aria-[current=step]:text-campus-700 sm:gap-3"
          >
            <span
              aria-hidden="true"
              className={`grid size-6 place-items-center rounded-full font-mono text-xs ${stage === name ? "bg-campus-700 text-white" : "border border-ink/20"}`}
            >
              {index + 1}
            </span>
            {name}
          </li>
        ))}
      </ol>
      {error && (
        <p
          role="alert"
          className="mb-4 border-l-2 border-red-800 bg-red-50 p-4 text-red-900"
        >
          {error}
        </p>
      )}
      <div key={stage} className="schedule-stage" data-backward={backward}>
        {!review ? (
          <section className="rounded-xl border border-ink/10 bg-white p-6">
            <h2 className="text-xl font-semibold">Generate a draft</h2>
            <p className="my-4 text-ink-secondary">
              Find suitable rooms for all draft activities, then review the
              assignments before publishing.
            </p>
            <button
              className="room-button expand-action inline-flex items-center"
              disabled={pending}
              onClick={generate}
            >
              {!pending && <span aria-hidden="true">+</span>}
              {pending ? "Generating…" : "Generate"}
            </button>
          </section>
        ) : stage === "Review" ? (
          <>
            <ReviewTable
              {...review}
              reassign={reassign}
              recipients={recipients}
              disabled={pending || stale}
              invalid={invalid}
              update={(id, value) => {
                setInvalid(false);
                setRecipients((previous) => ({ ...previous, [id]: value }));
              }}
            />
            <div className="mt-5 flex flex-wrap items-center gap-5">
              <button
                className="py-3 text-campus-700 underline underline-offset-4 hover:text-campus-600 disabled:opacity-60"
                disabled={pending}
                onClick={generate}
              >
                Generate again
              </button>
              <button
                className="room-button"
                disabled={!ready || pending}
                onClick={() => moveTo("Publish")}
              >
                Publish
              </button>
            </div>
          </>
        ) : (
          <section className="rounded-xl border border-ink/10 bg-white p-6">
            <h2 className="text-xl font-semibold" role="status">
              {published ? "Schedule published" : "Confirm publication"}
            </h2>
            <p className="my-4">
              Schedule{" "}
              <span className="font-mono font-medium">
                #{review.draft.schedule_id}
              </span>{" "}
              ·{" "}
              <span className="font-mono">
                {review.draft.assignments.length}
              </span>{" "}
              {review.draft.assignments.length === 1
                ? "assignment"
                : "assignments"}
            </p>
            {!published && (
              <p className="mb-5 text-sm text-ink-secondary wrap-anywhere">
                {recipientIds.length
                  ? "Notify accounts " +
                    recipientIds.map((id) => "#" + id).join(", ")
                  : "No recipients selected. No notifications will be sent."}
              </p>
            )}
            {published ? (
              <Link
                className="text-campus-700 underline"
                href="/admin/audit-log"
              >
                View audit log
              </Link>
            ) : (
              <div className="flex flex-wrap items-center gap-5">
                <button
                  className="room-button"
                  disabled={pending || !ready}
                  onClick={publish}
                >
                  {pending ? "Publishing…" : "Confirm publish"}
                </button>
                <button disabled={pending} onClick={() => moveTo("Review")}>
                  Back to review
                </button>
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
