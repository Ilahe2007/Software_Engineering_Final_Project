"use client";

import { Counter } from "../../../components/motion";
import { ImportCourt } from "./import-court";
import Link from "next/link";
import { useRef, useState, useTransition, type FormEvent } from "react";

import { useToast } from "../../../components/feedback";
import { importActivities, type ImportResult } from "./actions";

function ImportResults({ result }: { result: ImportResult }) {
  return (
    <section aria-live="polite" className="mt-6 border-t border-ink/10 pt-5">
      <h2 className="text-xl font-semibold">Import results</h2>
      <dl className="mt-3 flex flex-wrap gap-x-8 gap-y-3">
        {Object.entries(result.counts).map(([label, count]) => (
          <div key={label}>
            <dt className="text-sm text-ink-secondary">
              {label.replaceAll("_", " ")}
            </dt>
            <dd className="font-mono text-xl tabular-nums">
              <Counter value={count} />
            </dd>
          </div>
        ))}
      </dl>
      {result.errors.length > 0 && (
        <ul className="mt-4 divide-y divide-ink/10">
          {result.errors.map(({ row, external_id, errors }) => (
            <li key={row} className="wrap-anywhere py-3">
              <strong className="font-mono font-medium">
                Row {row}
                {external_id && " · " + external_id}
              </strong>
              {Object.entries(errors).map(([field, message]) => (
                <p key={field} className="text-red-800">
                  {field.replaceAll("_", " ")} {message}
                </p>
              ))}
            </li>
          ))}
        </ul>
      )}
      <Link
        className="mt-5 inline-block text-campus-700 underline"
        href="/admin/schedule"
      >
        Open Schedule
      </Link>
    </section>
  );
}

export function ImportPanel() {
  const notify = useToast();
  const form = useRef<HTMLFormElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [round, setRound] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [removed, setRemoved] = useState<File>();
  const [file, setFile] = useState<File>();
  const [result, setResult] = useState<ImportResult>();
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();

  function chooseFile(selected?: File) {
    setRound((r) => r + 1);
    setRemoved(undefined);
    setResult(undefined);
    setFile(selected);
    setError("");
    if (selected && !/\.(csv|json)$/i.test(selected.name)) {
      setError("Choose a CSV or JSON file.");
    } else if (selected && selected.size > 5 * 1024 * 1024) {
      setError("Choose a file no larger than 5 MB.");
    } else if (selected?.size === 0) {
      setError("This file is empty. Choose a file with activities.");
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || pending || error || result) return;
    startTransition(async () => {
      const { result, fileError, error } = await importActivities(file);
      if (fileError) return setError(fileError);
      if (!result)
        return notify("error", error ?? "Could not import the file.");
      setResult(result);
      const { created, updated, failed } = result.counts;
      if (failed)
        notify(
          created + updated ? "warning" : "error",
          failed +
            (failed === 1 ? " row failed." : " rows failed.") +
            " Review the results below.",
        );
      else
        notify(
          "success",
          `Import complete. ${created} created, ${updated} updated.`,
        );
    });
  }

  const ready = file && !result && !pending && !error ? file : undefined;
  return (
    <div className="max-w-2xl rounded-xl border border-ink/10 bg-white p-4 sm:p-6">
      <form ref={form} onSubmit={submit}>
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 className="text-xl font-semibold">Activity file</h2>
          <a
            href="/sample-activities.csv"
            download
            className="text-sm text-campus-700 underline underline-offset-4"
          >
            Download sample CSV
          </a>
        </div>
        <p id="file-formats" className="mt-2 text-sm text-ink-secondary">
          Upload a UTF-8 CSV or JSON file up to 5 MB. Use Baku local time.
        </p>
        <div
          data-dragging={dragging}
          onDragOver={(event) => {
            event.preventDefault();
            if (pending || !event.dataTransfer.types.includes("Files"))
              return;
            event.dataTransfer.dropEffect = "copy";
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            if (pending) return;
            const files = event.dataTransfer.files;
            if (files.length !== 1) {
              chooseFile();
              setError("Drop one CSV or JSON file at a time.");
              return;
            }
            chooseFile(files[0]);
          }}
          className="file-drop relative my-5 overflow-hidden rounded-xl border border-ink/10 bg-campus-50"
        >
          <input
            ref={fileInput}
            className="hidden"
            type="file"
            accept=".csv,.json"
            aria-label="Activity file"
            aria-describedby={
              error ? "file-formats file-error" : "file-formats"
            }
            aria-invalid={!!error}
            onChange={(event) => {
              chooseFile(event.target.files?.[0]);
              event.target.value = "";
            }}
            disabled={pending}
          />
          <button
            type="button"
            disabled={pending}
            onClick={() => fileInput.current?.click()}
            className="relative z-10 mx-auto flex w-[76%] max-w-80 cursor-pointer flex-col items-center rounded-b-xl border border-t-0 border-dashed border-campus-700/50 bg-white px-4 py-3 text-center focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-campus-700 disabled:cursor-not-allowed disabled:opacity-60 sm:py-5"
          >
            <span className="text-sm font-semibold text-campus-700 underline underline-offset-4 sm:text-base">
              {dragging
                ? "Drop to select"
                : file
                  ? "Change file"
                  : "Choose file"}
            </span>
            <span className="text-xs text-ink-secondary sm:mt-1 sm:text-sm">
              or drop a CSV or JSON here
            </span>
          </button>
          <ImportCourt
            key={round}
            file={ready}
            onScore={() => form.current?.requestSubmit()}
          />
          {!ready && (
            <p className="pointer-events-none absolute inset-x-3 bottom-[11%] text-center text-sm text-ink-secondary">
              {pending
                ? "Importing activities…"
                : result
                  ? "See import results below"
                  : error
                    ? "Check your file below"
                    : "Select a file to take a shot"}
            </p>
          )}
        </div>
        {file && (
          <div
            className="mb-3 flex flex-wrap items-center justify-between gap-2 text-sm"
            aria-live="polite"
          >
            <div className="min-w-0 wrap-anywhere">
              <strong className="font-medium">{file.name}</strong>
              <span className="ml-2 text-ink-secondary">
                {Math.ceil(file.size / 1024)} KB
              </span>
            </div>
            {pending ? (
              <progress
                aria-label="Importing activities"
                className="h-2 accent-campus-700"
              />
            ) : result ? (
              <span
                className={
                  result.counts.failed ? "text-amber-900" : "text-campus-700"
                }
              >
                {result.counts.failed ? "Review errors" : "Imported ✓"}
              </span>
            ) : null}
          </div>
        )}
        {(file || removed) && !result && (
          <button
            type="button"
            disabled={pending}
            className="mb-3 text-sm text-campus-700 underline underline-offset-4"
            onClick={() => {
              if (file) {
                chooseFile();
                setRemoved(file);
              } else chooseFile(removed);
            }}
          >
            <span
              className="reveal-panel inline-block"
              key={file ? "remove" : "undo"}
            >
              {file ? "Remove file" : "Undo removal"}
            </span>
          </button>
        )}
        {error && (
          <p
            id="file-error"
            role="alert"
            className="mb-4 border-l-2 border-red-800 bg-red-50 p-3 text-sm text-red-900"
          >
            {error}
          </p>
        )}
        <div className="flex flex-col items-start gap-3 border-t border-ink/10 pt-4 sm:flex-row sm:items-center sm:justify-between">
          <button
            className="room-button expand-action inline-flex w-full shrink-0 items-center justify-center disabled:cursor-not-allowed disabled:bg-raised disabled:text-ink-secondary disabled:opacity-100 sm:w-auto"
            disabled={!file || !!error || pending || !!result}
          >
            {!pending && <span aria-hidden="true">+</span>}
            {pending ? "Importing…" : "Import activities"}
          </button>
        </div>
      </form>
      {result && <ImportResults result={result} />}
    </div>
  );
}
