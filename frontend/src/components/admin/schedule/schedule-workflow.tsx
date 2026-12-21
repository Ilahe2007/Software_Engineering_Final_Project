"use client";

import { ActionLabel } from "../../shared/action-label";
import { useToast } from "../../shared/feedback";
import { useState, useTransition } from "react";
import {
  generateSchedule,
  publishSchedule,
  reassignRoom,
} from "../../../app/admin/schedule/actions";
import { parseRecipients, type Review } from "./review";
import { ReviewTable } from "./review-table";
import { PublishConfirmation } from "./publish-confirmation";

type Stage = "Generate" | "Review" | "Publish";
const stages: Stage[] = ["Generate", "Review", "Publish"];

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
              className="room-button inline-flex items-center"
              disabled={pending}
              onClick={generate}
            >
              <ActionLabel icon="add">
                {pending ? "Generating…" : "Generate"}
              </ActionLabel>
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
                <ActionLabel leading icon="refresh">
                  Generate again
                </ActionLabel>
              </button>
              <button
                className="room-button"
                disabled={!ready || pending}
                onClick={() => moveTo("Publish")}
              >
                <ActionLabel icon="publish">Publish</ActionLabel>
              </button>
            </div>
          </>
        ) : (
          <PublishConfirmation
            scheduleId={review.draft.schedule_id}
            assignmentCount={review.draft.assignments.length}
            recipientIds={recipientIds}
            published={published}
            pending={pending}
            ready={ready}
            onPublish={publish}
            onBack={() => moveTo("Review")}
          />
        )}
      </div>
    </div>
  );
}
