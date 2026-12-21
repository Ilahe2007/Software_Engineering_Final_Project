"use client";

import { ActionLabel } from "../../shared/action-label";
import { ImportCourt } from "./import-court";
import { ImportResults } from "./import-results";
import { useRef, useState, useTransition, type FormEvent } from "react";

import { useToast } from "../../shared/feedback";
import {
  importActivities,
  type ImportResult,
} from "../../../app/admin/import/actions";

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
            className="inline-block px-3 py-2 text-sm text-campus-700 underline underline-offset-4"
          >
            <ActionLabel leading icon="download">
              Download sample CSV
            </ActionLabel>
          </a>
        </div>
        <p id="file-formats" className="mt-2 text-sm text-ink-secondary">
          Upload a UTF-8 CSV or JSON file up to 5 MB. Use Baku local time.
        </p>
        <div
          data-dragging={dragging}
          onDragOver={(event) => {
            event.preventDefault();
            if (pending || !event.dataTransfer.types.includes("Files")) return;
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
              <ActionLabel leading icon="upload">
                {dragging
                  ? "Drop to select"
                  : file
                    ? "Change file"
                    : "Choose file"}
              </ActionLabel>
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
              <ActionLabel leading icon={file ? "trash" : "back"}>
                {file ? "Remove file" : "Undo removal"}
              </ActionLabel>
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
            className="room-button inline-flex w-full shrink-0 items-center justify-center disabled:cursor-not-allowed disabled:bg-raised disabled:text-ink-secondary disabled:opacity-100 sm:w-auto"
            disabled={!file || !!error || pending || !!result}
          >
            <ActionLabel icon="upload">
              {pending ? "Importing…" : "Import activities"}
            </ActionLabel>
          </button>
        </div>
      </form>
      {result && <ImportResults result={result} />}
    </div>
  );
}
