import { ImageResponse } from "next/og";

export const size = { width: 64, height: 64 };
export const contentType = "image/png";

const forest = "#245c45";
const sage = "#e7efe8";
const calendar = { position: "absolute", backgroundColor: sage } as const;

export default function Icon() {
  return new ImageResponse(
    <div
      style={{
        position: "relative",
        display: "flex",
        width: "100%",
        height: "100%",
        borderRadius: 16,
        backgroundColor: forest,
      }}
    >
      <div
        style={{
          ...calendar,
          left: 12,
          top: 16,
          width: 40,
          height: 36,
          borderRadius: 6,
        }}
      />
      <div
        style={{
          ...calendar,
          left: 21,
          top: 10,
          width: 4,
          height: 10,
          borderRadius: 2,
        }}
      />
      <div
        style={{
          ...calendar,
          left: 39,
          top: 10,
          width: 4,
          height: 10,
          borderRadius: 2,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 12,
          top: 25,
          width: 40,
          height: 2,
          backgroundColor: forest,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 24,
          top: 33,
          width: 17,
          height: 19,
          borderRadius: "2px 2px 0 0",
          backgroundColor: forest,
        }}
      />
      <div
        style={{
          ...calendar,
          left: 24,
          top: 36,
          width: 7,
          height: 15,
          transform: "skewY(-20deg)",
        }}
      />
    </div>,
    size,
  );
}
