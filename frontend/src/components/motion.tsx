"use client";

import { useLayoutEffect, useRef, type ReactNode } from "react";

function canAnimate() {
  return window.matchMedia("(prefers-reduced-motion: no-preference)").matches;
}

// Keep the actual value available to assistive technology throughout the tween.
export function Counter({ value }: { value: number }) {
  const display = useRef<HTMLSpanElement>(null);
  const current = useRef(0);
  useLayoutEffect(() => {
    const node = display.current!;
    const from = current.current;
    if (!canAnimate() || from === value) {
      current.current = value;
      node.textContent = String(value);
      return;
    }
    const start = performance.now();
    let frame: number;
    function update(now: number) {
      const progress = Math.max(0, Math.min(1, (now - start) / 360));
      current.current = Math.round(
        value + (from - value) * (1 - progress) ** 3,
      );
      node.textContent = String(current.current);
      if (progress < 1) frame = requestAnimationFrame(update);
    }
    update(start);
    return () => cancelAnimationFrame(frame);
  }, [value]);
  return (
    <>
      <span className="sr-only">{value}</span>
      <span aria-hidden="true" className="tabular-nums" ref={display}>
        {value}
      </span>
    </>
  );
}

// Capture the visible position, including any unfinished move, before sorting.
export function useRowMotion() {
  const body = useRef<HTMLTableSectionElement>(null);
  const positions = useRef(new Map<HTMLTableRowElement, number>());
  function capture() {
    if (!body.current || !canAnimate()) return;
    for (const row of body.current.rows) {
      positions.current.set(row, row.getBoundingClientRect().top);
    }
  }
  useLayoutEffect(() => {
    const rows = positions.current;
    if (!rows.size) return;
    for (const row of rows.keys())
      row.getAnimations().forEach((a) => a.cancel());
    const offsets = Array.from(rows, ([row, top]) => ({
      row,
      delta: top - row.getBoundingClientRect().top,
    }));
    rows.clear();
    for (const { row, delta } of offsets) {
      if (delta)
        row.animate(
          [{ transform: `translateY(${delta}px)` }, { transform: "none" }],
          {
            duration: 320,
            easing: "cubic-bezier(.2,.8,.2,1)",
          },
        );
    }
  });
  return { body, capture };
}

export function RoomResults({ children }: { children: ReactNode }) {
  return (
    <ul
      className="room-results grid gap-3 sm:gap-0"
      onPointerMove={(event) => {
        if (event.pointerType !== "mouse" || !(event.target instanceof Element))
          return;
        const row = event.target.closest("li");
        if (!row) return;
        const box = row.getBoundingClientRect();
        row.style.setProperty("--spot-x", event.clientX - box.left + "px");
        row.style.setProperty("--spot-y", event.clientY - box.top + "px");
      }}
    >
      {children}
    </ul>
  );
}

export function FindRoomsButton() {
  return (
    <span
      className="find-action inline-flex"
      onPointerMove={(event) => {
        if (event.pointerType !== "mouse") return;
        const box = event.currentTarget.getBoundingClientRect();
        event.currentTarget.style.setProperty(
          "--lean-x",
          (event.clientX - box.left - box.width / 2) * 0.07 + "px",
        );
        event.currentTarget.style.setProperty(
          "--lean-y",
          (event.clientY - box.top - box.height / 2) * 0.1 + "px",
        );
      }}
    >
      <button className="room-button">Find rooms</button>
    </span>
  );
}
