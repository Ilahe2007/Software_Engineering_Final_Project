"use client";

import { useRef, useState, type PointerEvent } from "react";

type Point = { x: number; y: number };
const origin = { x: 70, y: 238 };
const hoop = { x: 200, y: 132 };
const clamp = (value: number, limit: number) =>
  Math.max(-limit, Math.min(value, limit));

// Use the same parabola for aiming and flight, in SVG coordinates.
function trajectory(start: Point) {
  const pull = origin.x - start.x;
  // Give a full pull a forgiving target on small touch screens.
  const end = origin.x + Math.min(pull * 4.5, hoop.x - origin.x);
  const scored = Math.abs(end - hoop.x) < 24;
  const lift = 220 + (start.y - origin.y) * 3;
  return {
    scored,
    at(t: number) {
      return {
        x:
          scored && t > 1
            ? end + (hoop.x - end) * Math.min(1, (t - 1) * 5)
            : start.x + (end - start.x) * t,
        y: start.y + (hoop.y - start.y) * t - lift * t * (1 - t),
      };
    },
  };
}

export function ImportCourt({
  file,
  onScore,
}: {
  file?: File;
  onScore: () => void;
}) {
  const [aim, setAim] = useState<Point>();
  const [miss, setMiss] = useState(false);
  const grab = useRef<Point | null>(null);
  const token = useRef<SVGGElement>(null);
  const score = useRef<SVGTextElement>(null);
  const net = useRef<SVGGElement>(null);
  const flight = useRef<Animation | null>(null);

  function point(event: PointerEvent<SVGGElement>) {
    const matrix = event.currentTarget.ownerSVGElement!.getScreenCTM()!;
    return new DOMPoint(event.clientX, event.clientY).matrixTransform(
      matrix.inverse(),
    );
  }

  function release() {
    grab.current = null;
    setAim(undefined);
    if (!aim || Math.hypot(aim.x - origin.x, aim.y - origin.y) < 8) return;
    const shot = trajectory(aim);
    const node = token.current!;
    const frames = Array.from({ length: 61 }, (_, i) => {
      const t = i / 48;
      const { x, y } = shot.at(t);
      const scale = 1 - Math.max(0, t - 0.83) * 0.95;
      return {
        transform: `translate(${x}px,${y}px) rotate(${t * 360}deg) scale(${scale})`,
        opacity: Math.min(1, (1.25 - t) * 10),
      };
    });
    const reduced = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    if (shot.scored && !reduced) {
      net.current?.animate(
        [{ scale: "1 1" }, { scale: "0.9 1.16" }, { scale: "1 1" }],
        { delay: 680, duration: 320, easing: "ease-out" },
      );
      score.current?.animate(
        [
          { opacity: 1 },
          { opacity: 1, offset: 0.55 },
          { opacity: 0, transform: "translateY(-20px)" },
        ],
        { delay: 690, duration: 780, easing: "ease-out" },
      );
    }
    const animation = node.animate(frames, {
      duration: reduced ? 0 : 860,
      fill: "forwards",
    });
    flight.current = animation;
    animation.onfinish = () => {
      animation.cancel();
      flight.current = null;
      if (!node.isConnected) return;
      if (shot.scored) onScore();
      else setMiss(true);
    };
  }

  return (
    <>
      <svg
        viewBox="0 0 400 300"
        aria-hidden="true"
        className="pointer-events-none relative mx-auto w-full max-w-110 select-none"
      >
        <g fill="none" stroke="#c45720" strokeWidth="3">
          <rect x="160" y="82" width="80" height="44" rx="3" />
          <ellipse cx="200" cy="132" rx="45" ry="6" />
        </g>
        <text
          ref={score}
          x="254"
          y="114"
          fill="#bc4f17"
          fontSize="22"
          fontWeight="600"
          opacity="0"
        >
          +1
        </text>
        <g
          ref={net}
          style={{ transformOrigin: "200px 132px" }}
          fill="none"
          stroke="#809b90"
          strokeWidth="1.3"
        >
          <path d="M155 132L173 193H227L245 132 M161 153H239 M167 174H233" />
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <path
              key={i}
              d={`M${155 + i * 15} 133 L${182 + i * 9} 193 M${245 - i * 15} 133 L${218 - i * 9} 193`}
            />
          ))}
        </g>
        {aim && (
          <polyline
            points={Array.from({ length: 33 }, (_, i) => {
              const p = trajectory(aim).at(i / 32);
              return p.x + "," + p.y;
            }).join(" ")}
            fill="none"
            stroke="#bb501b"
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeDasharray="0 12"
          />
        )}
        {file && (
          <g
            ref={token}
            data-shot=""
            className="pointer-events-auto cursor-grab touch-none active:cursor-grabbing"
            transform={`translate(${aim?.x ?? origin.x} ${aim?.y ?? origin.y}) rotate(${aim ? 10 : 0})`}
            onPointerDown={(event) => {
              if (!event.isPrimary || event.button !== 0 || flight.current)
                return;
              event.currentTarget.setPointerCapture(event.pointerId);
              grab.current = point(event);
              setMiss(false);
            }}
            onPointerMove={(event) => {
              if (
                !grab.current ||
                !event.currentTarget.hasPointerCapture(event.pointerId)
              )
                return;
              const p = point(event);
              setAim({
                x: origin.x + clamp(p.x - grab.current.x, 44),
                y: origin.y + clamp(p.y - grab.current.y, 30),
              });
            }}
            onPointerUp={(event) => {
              if (event.currentTarget.hasPointerCapture(event.pointerId))
                release();
            }}
            onLostPointerCapture={() => {
              grab.current = null;
              setAim(undefined);
            }}
          >
            <rect x="-32" y="-34" width="64" height="68" fill="transparent" />
            <g className="drop-shadow-md">
              <path
                d="M-21 -27H8L21 -14V27H-21Z"
                fill="white"
                stroke="#ccdbd2"
              />
              <path d="M8 -27V-14H21" fill="#d5e4d9" />
              <path d="M-13 -7H13M-13 -1H7" stroke="#acbfb4" strokeWidth="2" />
              <rect
                x="-16"
                y="6"
                width="32"
                height="14"
                rx="3"
                fill="#245c45"
              />
              <text
                y="17"
                fontWeight="600"
                textAnchor="middle"
                fontSize="11"
                fill="white"
              >
                {file.name.toLowerCase().endsWith(".csv") ? "CSV" : "JSON"}
              </text>
            </g>
          </g>
        )}
        <path
          d="M155 132 C155 140 245 140 245 132"
          fill="none"
          stroke="#d15b20"
          strokeWidth="4"
          strokeLinecap="round"
        />
      </svg>
      {file && (
        <p
          className="pointer-events-none absolute bottom-[10%] left-[32%] right-2 text-sm text-ink-secondary"
          role="status"
        >
          {miss
            ? "Missed. Pull back to try again."
            : "Pull the file left and release to shoot. A basket imports it."}
        </p>
      )}
    </>
  );
}
