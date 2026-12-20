import Link from "next/link";

export function PublishConfirmation({
  scheduleId,
  assignmentCount,
  recipientIds,
  published,
  pending,
  ready,
  onPublish,
  onBack,
}: {
  scheduleId: number;
  assignmentCount: number;
  recipientIds: number[];
  published: boolean;
  pending: boolean;
  ready: boolean;
  onPublish: () => void;
  onBack: () => void;
}) {
  return (
    <section className="rounded-xl border border-ink/10 bg-white p-6">
      <h2 className="text-xl font-semibold" role="status">
        {published ? "Schedule published" : "Confirm publication"}
      </h2>
      <p className="my-4">
        Schedule{" "}
        <span className="font-mono font-medium">
          #{scheduleId}
        </span>{" "}
        ·{" "}
        <span className="font-mono">
          {assignmentCount}
        </span>{" "}
        {assignmentCount === 1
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
            onClick={onPublish}
          >
            {pending ? "Publishing…" : "Confirm publish"}
          </button>
          <button disabled={pending} onClick={onBack}>
            Back to review
          </button>
        </div>
      )}
    </section>
  );
}
