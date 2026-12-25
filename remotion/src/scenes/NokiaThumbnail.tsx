import React from "react";
import { AbsoluteFill } from "remotion";
import { MillWorkerCloseUpArt } from "../engine/AnatomicalCharacters";
import { PainterlySvgDefs } from "../engine/PainterlyOverlay";

export type ThumbnailProps = {
  headlineTop: string;
  headlineAccent: string;
  subline: string;
};

/**
 * V1.2 Deliverable — 1280x720 YouTube Documentary Thumbnail (Original 2D Cinematic Art).
 */
export const NokiaThumbnail: React.FC<ThumbnailProps> = ({
  headlineTop,
  headlineAccent,
  subline,
}) => {
  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(125deg, #101926 0%, #1F1812 52%, #0B0907 100%)",
        overflow: "hidden",
        fontFamily: "'Segoe UI', sans-serif",
      }}
    >
      {/* Left 1865 Mill Portrait Half */}
      <svg
        viewBox="460 120 1050 960"
        width="740"
        height="720"
        style={{ position: "absolute", right: -40, top: 0 }}
      >
        <PainterlySvgDefs prefix="thumb" />
        <MillWorkerCloseUpArt
          prefix="thumb"
          expr={{
            browLift: 0.32,
            gazeX: -0.25,
            gazeY: -0.05,
            eyeOpenness: 0.96,
            mouthWarmth: 0.08,
            headTiltDeg: -1.5,
            headTurn: -0.14,
            breath: 0,
            warmLight: 1.0,
          }}
        />
      </svg>

      {/* Dramatic Editorial Gradient Mask for High-Contrast Typography */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(90deg, rgba(10,13,18,0.96) 0%, rgba(12,15,20,0.88) 46%, rgba(12,15,20,0.18) 78%, rgba(10,10,10,0.4) 100%)",
        }}
      />

      <div style={{ position: "absolute", left: 66, top: 108, maxWidth: 660 }}>
        <div
          style={{
            display: "inline-block",
            padding: "8px 18px",
            borderRadius: 6,
            backgroundColor: "rgba(229, 180, 99, 0.2)",
            border: "1px solid rgba(229, 180, 99, 0.55)",
            color: "#F3C778",
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: "0.1em",
            textTransform: "uppercase",
          }}
        >
          1865 → Telecom Empire
        </div>
        <div
          style={{
            fontSize: 82,
            fontWeight: 800,
            lineHeight: 1.05,
            color: "#F8F2E7",
            fontFamily: "Georgia, serif",
            marginTop: 24,
          }}
        >
          {headlineTop}
        </div>
        <div
          style={{
            fontSize: 86,
            fontWeight: 900,
            lineHeight: 1.06,
            color: "#EBB65C",
            fontFamily: "Georgia, serif",
            marginTop: 8,
          }}
        >
          {headlineAccent}
        </div>
        <div style={{ fontSize: 30, color: "#D2DCE6", marginTop: 24, fontWeight: 500 }}>
          {subline}
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          bottom: 26,
          right: 32,
          padding: "6px 14px",
          borderRadius: 4,
          backgroundColor: "rgba(10,8,6,0.78)",
          color: "#E8DAC2",
          fontSize: 15,
          letterSpacing: "0.08em",
          textTransform: "uppercase",
        }}
      >
        Illustrative recreation
      </div>
    </AbsoluteFill>
  );
};
