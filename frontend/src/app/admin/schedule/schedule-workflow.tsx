"use client";

import Link from "next/link";
import { useState, useTransition } from "react";
import { generateSchedule, publishSchedule } from "./actions";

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

function ReviewTable({ draft, codes }: Review) {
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
          <dd>{draft.assignments.length}</dd>
        </div>
        <div
          className={
            draft.conflicts.length ? "font-semibold text-amber-900" : undefined
          }
        >
          <dt>Conflicts</dt>
          <dd>{draft.conflicts.length}</dd>
        </div>
      </dl>
      {draft.conflicts.length > 0 && (
        <section className="mb-5 rounded-xl border border-amber-900/15 bg-amber-50 px-5 pt-4 pb-1">
          <h2 className="text-lg font-semibold text-amber-900">
            Unassigned activities
          </h2>
          <p className="mt-1 mb-3 text-sm text-ink-secondary">
            Resolve each conflict and generate a new draft before publishing.
          </p>
          {draft.conflicts.map((conflict) => (
            <details
              key={conflict.activity_id}
              className="border-t border-ink/10 open:pb-4"
            >
              <summary className="cursor-pointer py-3 font-medium marker:text-amber-900 hover:underline">
                Activity{" "}
                <span className="font-mono">#{conflict.activity_id}</span>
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
          <table className="w-full table-fixed text-left text-sm [&_td]:px-5 [&_td]:py-3 [&_th]:px-5 [&_th]:py-3 [&_th]:font-medium">
            <thead className="bg-campus-50 text-sm text-ink-secondary">
              <tr>
                <th scope="col">Activity ID</th>
                <th scope="col">Room</th>
              </tr>
            </thead>
            <tbody>
              {draft.assignments.map(({ activity_id, room_id }) => (
                <tr
                  key={activity_id}
                  className="border-t border-ink/10 font-mono hover:bg-campus-50"
                >
                  <td>#{activity_id}</td>
                  <td className="wrap-anywhere text-campus-700">
                    {roomLabel(room_id)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}

export function ScheduleWorkflow() {
  const [review, setReview] = useState<Review>();
  const [stage, setStage] = useState<Stage>("Generate");
  const [published, setPublished] = useState(false);
  const [stale, setStale] = useState(false);
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();
  const draft = review?.draft;
  const ready =
    draft?.status === "draft" &&
    draft.assignments.length > 0 &&
    draft.conflicts.length === 0 &&
    draft.unassigned_activity_ids.length === 0 &&
    !stale;

  function generate() {
    setError("");
    startTransition(async () => {
      const result = await generateSchedule();
      if (!result.draft) {
        setError(result.error);
        return;
      }
      setReview(result);
      setStale(false);
      setPublished(false);
      setStage("Review");
    });
  }

  function publish() {
    if (!ready || published || stage !== "Publish") return;
    setError("");
    startTransition(async () => {
      const result = await publishSchedule(draft.schedule_id);
      if (!result.publication) {
        setError(result.error);
        setStale(result.stale);
        setStage("Review");
        return;
      }
      setPublished(true);
    });
  }

  return (
    <div className="max-w-3xl tabular-nums [&_:focus-visible]:outline-2 [&_:focus-visible]:outline-offset-2 [&_:focus-visible]:outline-campus-700">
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
      {!review ? (
        <section className="rounded-xl border border-ink/10 bg-white p-6">
          <h2 className="text-xl font-semibold">Generate a draft</h2>
          <p className="my-4 text-ink-secondary">
            Find suitable rooms for all draft activities, then review the
            assignments before publishing.
          </p>
          <button className="room-button" disabled={pending} onClick={generate}>
            {pending ? "Generating…" : "Generate"}
          </button>
        </section>
      ) : stage === "Review" ? (
        <>
          <ReviewTable {...review} />
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            <button
              className="py-3 text-campus-700 underline underline-offset-4 hover:text-campus-600 disabled:opacity-60"
              disabled={pending}
              onClick={generate}
            >
              {pending ? "Generating…" : "Generate again"}
            </button>
            <button
              className="room-button"
              disabled={!ready || pending}
              onClick={() => setStage("Publish")}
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
            <span className="font-mono">{review.draft.assignments.length}</span>{" "}
            {review.draft.assignments.length === 1
              ? "assignment"
              : "assignments"}
          </p>
          {published ? (
            <Link className="text-campus-700 underline" href="/admin/audit-log">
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
              <button disabled={pending} onClick={() => setStage("Review")}>
                Back to review
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
