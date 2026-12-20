"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  useTransition,
  type FormEvent,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";
import type { Feedback } from "../../lib/feedback";

const colors = {
  success: "border-campus-700 text-campus-700",
  warning: "border-amber-700 text-amber-900",
  error: "border-red-700 text-red-900",
};
type Kind = keyof typeof colors;
const ToastContext = createContext<(kind: Kind, message: string) => void>(
  () => {},
);
export function useToast() {
  return useContext(ToastContext);
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [notice, setNotice] = useState<{ kind: Kind; message: string }>();
  const notify = useCallback(
    (kind: Kind, message: string) => setNotice({ kind, message }),
    [],
  );
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(
      () => setNotice(undefined),
      notice.kind === "success" ? 4500 : 8000,
    );
    return () => clearTimeout(timer);
  }, [notice]);
  return (
    <ToastContext.Provider value={notify}>
      {children}
      {notice && (
        <div
          data-toast={notice.kind}
          className={
            "pointer-events-none fixed inset-x-4 bottom-5 z-50 mx-auto flex max-w-md items-center gap-4 rounded-xl border-l-4 bg-white py-3 pl-4 pr-2 text-sm font-medium shadow-lg ring-1 ring-ink/10 sm:left-auto sm:right-6 " +
            colors[notice.kind]
          }
        >
          <p
            role={notice.kind === "error" ? "alert" : "status"}
            className="flex-1 wrap-anywhere"
          >
            {notice.message}
          </p>
          <button
            type="button"
            aria-label="Dismiss message"
            className="pointer-events-auto size-10 shrink-0 rounded-lg text-xl hover:bg-campus-50"
            onClick={() => setNotice(undefined)}
          >
            ×
          </button>
        </div>
      )}
    </ToastContext.Provider>
  );
}

export function PageError({ message }: { message: string }) {
  const notify = useToast();
  useEffect(() => notify("error", message), [message, notify]);
  return <p className="my-4 text-red-900">{message}</p>;
}

export function FieldError({
  name,
  message,
}: {
  name: string;
  message?: string;
}) {
  return message ? (
    <span
      id={name + "-error"}
      role="alert"
      className="block text-sm font-medium text-red-800 wrap-anywhere"
    >
      {message}
    </span>
  ) : null;
}

export function useFeedback(action: (data: FormData) => Promise<Feedback>) {
  const router = useRouter();
  const notify = useToast();
  const [result, setResult] = useState<Feedback>({});
  const [pending, start] = useTransition();
  const submitted = useRef<HTMLFormElement | null>(null);
  useEffect(() => {
    if (!pending && result.errors)
      submitted.current
        ?.querySelector<HTMLElement>('[aria-invalid="true"]')
        ?.focus();
  }, [pending, result]);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    submitted.current = form;
    const data = new FormData(form);
    setResult({});
    start(async () => {
      const next = await action(data);
      setResult(next);
      if (next.error) notify("error", next.error);
      if (next.success) {
        form.reset();
        notify("success", next.success);
      }
      if (next.destination) router.replace(next.destination);
    });
  }
  return { submit, pending, result, errors: result.errors ?? {} };
}
