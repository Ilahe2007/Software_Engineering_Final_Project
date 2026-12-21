"use client";

import { useEffect } from "react";

// Delegation covers server-rendered buttons, dialogs and newly loaded results.
export function ButtonMotion() {
  useEffect(() => {
    const enabled = matchMedia(
      "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
    );
    let active: HTMLElement | null = null;

    function reset() {
      active?.style.removeProperty("--lean-x");
      active?.style.removeProperty("--lean-y");
      active = null;
    }

    function move(event: PointerEvent) {
      if (!enabled.matches || event.pointerType !== "mouse" || event.buttons)
        return;
      const target = event.target;
      const button =
        target instanceof Element
          ? target.closest<HTMLElement>(
              ':is(button:enabled, a.room-button):has(.action-label[data-leading="false"])',
            )
          : null;
      if (button !== active) reset();
      if (!button) return;
      active = button;
      const rect = button.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      button.style.setProperty(
        "--lean-x",
        x * Math.min(9, rect.width * 0.1) + "px",
      );
      button.style.setProperty(
        "--lean-y",
        y * Math.min(6, rect.height * 0.12) + "px",
      );
    }

    function leave(event: PointerEvent) {
      if (active && !active.contains(event.relatedTarget as Node | null))
        reset();
    }

    document.addEventListener("pointermove", move);
    document.addEventListener("pointerout", leave);
    window.addEventListener("blur", reset);
    enabled.addEventListener("change", reset);
    return () => {
      reset();
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerout", leave);
      window.removeEventListener("blur", reset);
      enabled.removeEventListener("change", reset);
    };
  }, []);
  return null;
}
