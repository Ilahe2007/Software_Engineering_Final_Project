import { Counter } from "../../shared/motion";
import Link from "next/link";
import type { ImportResult } from "../../../app/admin/import/actions";

export function ImportResults({ result }: { result: ImportResult }) {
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
