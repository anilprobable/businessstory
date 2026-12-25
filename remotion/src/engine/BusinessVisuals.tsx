import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { easeInOutCubic, easeOutBackSoft, easeOutCubic, sampleTrack } from "./easing";
import { CinemaFinishingOverlay } from "./PainterlyOverlay";

export interface TimelineMilestone {
  year: string;
  label: string;
  sublabel: string;
  highlight?: boolean;
}

export type BusinessTimelineProps = {
  title: string;
  subtitle: string;
  milestones: TimelineMilestone[];
  sourceFooter: string;
  fps: number;
  durationInFrames: number;
};

/**
 * V1.2 Business Visual Intelligence — Animated Multi-Decade Business Timeline.
 * Clean, uncluttered editorial documentary design with source citation footer.
 */
export const AnimatedBusinessTimeline: React.FC<BusinessTimelineProps> = ({
  title,
  subtitle,
  milestones,
  sourceFooter,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const railProgress = sampleTrack(t, [
    { t: 0.3, v: 0 },
    { t: Math.min(dur * 0.72, 4.5), v: 1, ease: easeInOutCubic },
    { t: dur, v: 1 },
  ]);

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(ellipse at 50% 42%, #1C2634 0%, #0E141D 70%, #080B11 100%)",
        color: "#F3EADC",
        fontFamily: "'Segoe UI', sans-serif",
      }}
    >
      {/* Subtle Blueprint Grid */}
      <svg width="1920" height="1080" viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0 }}>
        <g stroke="#4D6E8A" strokeWidth="1" opacity="0.14">
          {[180, 320, 460, 600, 740, 880].map((y) => (
            <line key={y} x1="0" y1={y} x2="1920" y2={y} />
          ))}
          {[240, 480, 720, 960, 1200, 1440, 1680].map((x) => (
            <line key={x} x1={x} y1="0" x2={x} y2="1080" />
          ))}
        </g>

        {/* Animated Timeline Spine */}
        <line x1="170" y1="560" x2="1750" y2="560" stroke="#2D3E52" strokeWidth="5" strokeLinecap="round" />
        <line
          x1="170"
          y1="560"
          x2={170 + 1580 * railProgress}
          y2="560"
          stroke="#E5B463"
          strokeWidth="6"
          strokeLinecap="round"
        />

        {/* Sequential Animated Milestone Nodes */}
        {milestones.map((m, idx) => {
          const frac = milestones.length > 1 ? idx / (milestones.length - 1) : 0.5;
          const x = 220 + frac * 1480;
          const appearAt = 0.5 + frac * Math.min(dur * 0.58, 3.6);
          const pop = sampleTrack(t, [
            { t: 0, v: 0 },
            { t: appearAt, v: 0 },
            { t: appearAt + 0.55, v: 1, ease: easeOutBackSoft },
            { t: dur, v: 1 },
          ]);
          const above = idx % 2 === 0;
          const stemEndY = above ? 430 : 690;

          return (
            <g key={m.year} opacity={Math.min(1, pop).toFixed(3)}>
              <line
                x1={x}
                y1="560"
                x2={x}
                y2={560 + (stemEndY - 560) * pop}
                stroke={m.highlight ? "#E5B463" : "#7AA8CC"}
                strokeWidth="3"
              />
              <circle
                cx={x}
                cy="560"
                r={12 * pop}
                fill={m.highlight ? "#E5B463" : "#1B2838"}
                stroke={m.highlight ? "#FFF2CE" : "#89BFE6"}
                strokeWidth="4"
              />
              <text
                x={x}
                y={above ? 375 : 748}
                textAnchor="middle"
                fill={m.highlight ? "#F3C778" : "#9FD1F2"}
                fontSize="44"
                fontWeight="700"
                fontFamily="Georgia, serif"
              >
                {m.year}
              </text>
              <text
                x={x}
                y={above ? 412 : 786}
                textAnchor="middle"
                fill="#F4ECE0"
                fontSize="24"
                fontWeight="600"
              >
                {m.label}
              </text>
              <text
                x={x}
                y={above ? 442 : 816}
                textAnchor="middle"
                fill="#B8C4D0"
                fontSize="18"
              >
                {m.sublabel}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Header */}
      <div style={{ position: "absolute", top: 96, left: 100 }}>
        <div style={{ fontSize: 18, letterSpacing: "0.14em", color: "#E5B463", textTransform: "uppercase" }}>
          Business Evolution Timeline
        </div>
        <div style={{ fontSize: 50, fontWeight: 700, fontFamily: "Georgia, serif", marginTop: 6 }}>{title}</div>
        <div style={{ fontSize: 22, color: "#B8C4D0", marginTop: 6 }}>{subtitle}</div>
      </div>

      {/* Verified Source Citation Footer */}
      <div style={{ position: "absolute", bottom: 74, left: 100, fontSize: 16, color: "#9AA8B6" }}>
        Source: {sourceFooter}
      </div>

      <CinemaFinishingOverlay frame={frame} recreationLabel="Data visualization" paletteMode="lab_1990s" />
    </AbsoluteFill>
  );
};

export type VerifiedEvidenceCardProps = {
  dateLabel: string;
  headline: string;
  summary: string;
  sourceTitle: string;
  sourcePublisher: string;
  fps: number;
  durationInFrames: number;
};

/**
 * V1.2 Business Visual Intelligence — Verified Historical Source / Evidence Card.
 * Visually distinct from "Illustrative recreation" scenes so archival/filing facts are unmistakably labeled.
 */
export const VerifiedEvidenceCard: React.FC<VerifiedEvidenceCardProps> = ({
  dateLabel,
  headline,
  summary,
  sourceTitle,
  sourcePublisher,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const reveal = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: 0.7, v: 1, ease: easeOutCubic },
    { t: dur, v: 1 },
  ]);

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(ellipse at 50% 45%, #1A1F29 0%, #0D1016 75%)",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "'Segoe UI', sans-serif",
      }}
    >
      <div
        style={{
          width: 1320,
          padding: "64px 76px",
          borderRadius: 12,
          border: "1px solid rgba(229, 180, 99, 0.38)",
          background: "linear-gradient(135deg, rgba(24,29,38,0.94) 0%, rgba(15,18,25,0.96) 100%)",
          boxShadow: "0 30px 90px rgba(0,0,0,0.65)",
          opacity: reveal,
          transform: `translateY(${((1 - reveal) * 24).toFixed(1)}px)`,
        }}
      >
        <div
          style={{
            display: "inline-block",
            padding: "6px 14px",
            borderRadius: 4,
            backgroundColor: "rgba(229, 180, 99, 0.16)",
            border: "1px solid rgba(229, 180, 99, 0.45)",
            color: "#F2C678",
            fontSize: 16,
            fontWeight: 600,
            letterSpacing: "0.12em",
            textTransform: "uppercase",
          }}
        >
          Verified Historical Record · {dateLabel}
        </div>
        <div
          style={{
            fontSize: 54,
            fontWeight: 700,
            color: "#F7F1E6",
            fontFamily: "Georgia, serif",
            lineHeight: 1.2,
            marginTop: 28,
          }}
        >
          {headline}
        </div>
        <div style={{ fontSize: 28, color: "#CFD7E0", lineHeight: 1.5, marginTop: 24 }}>{summary}</div>
        <div
          style={{
            marginTop: 42,
            paddingTop: 22,
            borderTop: "1px solid rgba(255,255,255,0.12)",
            fontSize: 19,
            color: "#9AA8B6",
          }}
        >
          Primary Reference: <strong style={{ color: "#E5D8C3" }}>{sourceTitle}</strong> ({sourcePublisher})
        </div>
      </div>

      <CinemaFinishingOverlay frame={frame} recreationLabel="Verified historical source" paletteMode="lab_1990s" />
    </AbsoluteFill>
  );
};
