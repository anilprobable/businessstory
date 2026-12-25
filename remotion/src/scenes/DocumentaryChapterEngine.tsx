import React from "react";
import { AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedBusinessTimeline, TimelineMilestone, VerifiedEvidenceCard } from "../engine/BusinessVisuals";
import { CameraState, ParallaxPlane } from "../engine/camera";
import {
  easeInOutCubic,
  easeOutBackSoft,
  easeOutCubic,
  organicBreath,
  sampleNaturalBlink,
  sampleTrack,
} from "../engine/easing";
import { ChapterPaletteMode, CinemaFinishingOverlay, PainterlySvgDefs } from "../engine/PainterlyOverlay";
import {
  Shot01WideEstablishingMill,
  Shot02ObjectCloseupGrindstone,
  Shot03MediumMillWorkerAction,
  Shot04CloseupMillWorker,
  Shot05ObjectCloseupHandsetLab,
  Shot06MediumMobileEngineerSuspense,
} from "./NokiaCinematicShots";

export type DocumentaryTemplateId =
  | "nostalgia_hook"
  | "wide_historic_mill"
  | "macro_grindstone"
  | "medium_mill_worker"
  | "closeup_mill_worker"
  | "business_model_diagram"
  | "rd_lab_over_shoulder"
  | "macro_product_workbench"
  | "global_expansion_map"
  | "comparison_chart"
  | "boardroom_strategy"
  | "verified_evidence_card"
  | "modern_reinvention_skyline"
  | "medium_engineer_suspense"
  | "business_timeline"
  | "lessons_takeaway";

export interface DocumentaryShotSpec {
  id: string;
  template: DocumentaryTemplateId;
  durationInFrames: number;
  label: string;
  paletteMode: ChapterPaletteMode;
  headline?: string;
  subheadline?: string;
  yearTag?: string;
  sourceFooter?: string;
  items?: Array<{ title: string; detail: string; value?: number; accent?: boolean }>;
  milestones?: TimelineMilestone[];
}

export type DocumentaryChapterProps = {
  chapterId: string;
  chapterTitle: string;
  chapterNumber: number;
  fps: number;
  durationInFrames: number;
  shots: DocumentaryShotSpec[];
};

/** Nostalgic consumer memory opening (Chapter 1) */
const NostalgiaHookScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const cam: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.0 },
      { t: dur, v: 1.08, ease: easeInOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -20 },
      { t: dur, v: 26, ease: easeInOutCubic },
    ]),
    panY: 0,
    rollDeg: 0,
    focusDepth: 1.0,
  };

  const titleOp = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: 0.7, v: 1, ease: easeOutCubic },
    { t: dur - 0.6, v: 1 },
    { t: dur, v: 0.2 },
  ]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0C1018", overflow: "hidden" }}>
      <ParallaxPlane camera={cam} depth={0.4} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <radialGradient id="nostGlow" cx="62%" cy="48%" r="54%">
              <stop offset="0%" stopColor="#F2BC63" stopOpacity="0.34" />
              <stop offset="52%" stopColor="#263B52" stopOpacity="0.28" />
              <stop offset="100%" stopColor="#0A0E15" />
            </radialGradient>
          </defs>
          <rect x="-180" y="-120" width="2280" height="1320" fill="#0B0F17" />
          <rect x="-180" y="-120" width="2280" height="1320" fill="url(#nostGlow)" />
          {/* Warm bokeh city evening memories */}
          {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => {
            const x = 140 + i * 165 + Math.sin(t * 0.6 + i) * 14;
            const y = 210 + ((i * 137) % 620);
            return (
              <circle
                key={i}
                cx={x}
                cy={y}
                r={18 + (i % 4) * 14}
                fill={i % 2 === 0 ? "#F0BD68" : "#6CB3DB"}
                opacity={(0.08 + 0.06 * Math.sin(t * 1.4 + i)).toFixed(3)}
              />
            );
          })}
        </svg>
      </ParallaxPlane>

      <ParallaxPlane camera={cam} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="nh" />
          {/* Iconic backlit unbranded classic keypad phone silhouette */}
          <g transform={`translate(1240, ${(545 + Math.sin(t * 1.2) * 8).toFixed(1)}) rotate(-9)`}>
            <rect x="-135" y="-275" width="270" height="550" rx="64" fill="#1F2630" stroke="#F0C170" strokeWidth="4" />
            <rect x="-96" y="-194" width="192" height="156" rx="14" fill="#89AD7D" filter="url(#nh_warmBloom)" />
            <g fill="#1F301B">
              <rect x="-74" y="-142" width="9" height="18" />
              <rect x="-58" y="-154" width="9" height="30" />
              <rect x="-42" y="-166" width="9" height="42" />
              <path d="M -45 -86 Q 0 -108 45 -86" fill="none" stroke="#1F301B" strokeWidth="5" />
            </g>
            {[0, 1, 2, 3].map((r) =>
              [0, 1, 2].map((c) => (
                <rect
                  key={`${r}_${c}`}
                  x={-88 + c * 62}
                  y={22 + r * 52}
                  width="50"
                  height="34"
                  rx="11"
                  fill="#374250"
                  stroke="#0F141B"
                  strokeWidth="2.5"
                />
              ))
            )}
          </g>
        </svg>
      </ParallaxPlane>

      <div
        style={{
          position: "absolute",
          left: 110,
          top: 290,
          maxWidth: 820,
          zIndex: 8,
          opacity: titleOp,
          fontFamily: "'Segoe UI', sans-serif",
        }}
      >
        <div style={{ color: "#EBB65C", fontSize: 20, letterSpacing: "0.16em", textTransform: "uppercase", fontWeight: 600 }}>
          {shot.yearTag || "Business Documentary"}
        </div>
        <div style={{ color: "#F6EFE4", fontSize: 66, fontWeight: 700, fontFamily: "Georgia, serif", lineHeight: 1.15, marginTop: 14 }}>
          {shot.headline || "The Mobile Phone Empire"}
        </div>
        {shot.subheadline && (
          <div style={{ color: "#C6D3E0", fontSize: 28, lineHeight: 1.45, marginTop: 20 }}>{shot.subheadline}</div>
        )}
      </div>

      <CinemaFinishingOverlay frame={frame} recreationLabel={shot.label} paletteMode={shot.paletteMode} />
    </AbsoluteFill>
  );
};

/** Reusable Business Model / Corporate Merger Diagram */
const BusinessModelDiagramScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const items = shot.items ?? [
    { title: "Wood & Paper", detail: "1865 Nokia Ab" },
    { title: "Rubber Goods", detail: "Finnish Rubber Works" },
    { title: "Power & Telecom Cables", detail: "Finnish Cable Works", accent: true },
  ];

  const converge = sampleTrack(t, [
    { t: 0.4, v: 0 },
    { t: Math.min(dur * 0.55, 3.2), v: 1, ease: easeInOutCubic },
    { t: dur, v: 1 },
  ]);

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(ellipse at 50% 45%, #1A2533 0%, #0C121B 75%)",
        color: "#F3EBDD",
        fontFamily: "'Segoe UI', sans-serif",
      }}
    >
      <svg width="1920" height="1080" viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0 }}>
        {/* Connecting vectors from business pillars into unified corporate node */}
        {items.slice(0, 3).map((item, idx) => {
          const sx = 380 + idx * 580;
          const sy = 360;
          const ex = 960;
          const ey = 740;
          return (
            <g key={item.title}>
              <path
                d={`M ${sx} ${sy + 75} C ${sx} 560, ${ex} 540, ${ex} ${ey - 70}`}
                fill="none"
                stroke={item.accent ? "#E5B463" : "#6FAAD0"}
                strokeWidth={item.accent ? 5 : 3.5}
                strokeDasharray="620"
                strokeDashoffset={(620 * (1 - converge)).toFixed(1)}
              />
            </g>
          );
        })}
      </svg>

      <div style={{ position: "absolute", top: 94, left: 100 }}>
        <div style={{ fontSize: 18, letterSpacing: "0.14em", color: "#E5B463", textTransform: "uppercase" }}>
          {shot.yearTag || "Business Model Transformation"}
        </div>
        <div style={{ fontSize: 48, fontWeight: 700, fontFamily: "Georgia, serif", marginTop: 6 }}>
          {shot.headline || "Corporate Structure"}
        </div>
      </div>

      {/* Top 3 Pillars */}
      <div
        style={{
          position: "absolute",
          top: 280,
          left: 160,
          right: 160,
          display: "grid",
          gridTemplateColumns: `repeat(${Math.min(3, items.length)}, 1fr)`,
          gap: 54,
        }}
      >
        {items.slice(0, 3).map((item, idx) => {
          const pop = sampleTrack(t, [
            { t: 0, v: 0 },
            { t: 0.25 + idx * 0.4, v: 0 },
            { t: 0.8 + idx * 0.4, v: 1, ease: easeOutBackSoft },
            { t: dur, v: 1 },
          ]);
          return (
            <div
              key={item.title}
              style={{
                padding: "28px 32px",
                borderRadius: 12,
                backgroundColor: "rgba(18, 26, 38, 0.88)",
                border: `2px solid ${item.accent ? "#E5B463" : "rgba(122,186,226,0.38)"}`,
                opacity: Math.min(1, pop),
                transform: `translateY(${((1 - Math.min(1, pop)) * 22).toFixed(1)}px)`,
              }}
            >
              <div style={{ fontSize: 30, fontWeight: 700, color: item.accent ? "#F4C97A" : "#F3ECE0" }}>{item.title}</div>
              <div style={{ fontSize: 21, color: "#B8C7D6", marginTop: 10 }}>{item.detail}</div>
            </div>
          );
        })}
      </div>

      {/* Converged Unified Core */}
      <div
        style={{
          position: "absolute",
          bottom: 160,
          left: "50%",
          transform: `translateX(-50%) scale(${(0.88 + converge * 0.12).toFixed(3)})`,
          opacity: converge,
          padding: "30px 64px",
          borderRadius: 14,
          background: "linear-gradient(135deg, rgba(229,180,99,0.22) 0%, rgba(22,32,46,0.95) 100%)",
          border: "2px solid #E5B463",
          textAlign: "center",
        }}
      >
        <div style={{ fontSize: 38, fontWeight: 700, fontFamily: "Georgia, serif", color: "#F9F1E2" }}>
          {shot.subheadline || "Unified Industrial Corporation"}
        </div>
      </div>

      {shot.sourceFooter && (
        <div style={{ position: "absolute", bottom: 72, left: 100, fontSize: 16, color: "#9AA8B6" }}>
          Source: {shot.sourceFooter}
        </div>
      )}

      <CinemaFinishingOverlay frame={frame} recreationLabel={shot.label} paletteMode={shot.paletteMode} />
    </AbsoluteFill>
  );
};

/** Over-the-Shoulder 1960s–1980s R&D Electronics & Telecom Laboratory */
const RdLabOverShoulderScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const cam: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.02 },
      { t: dur, v: 1.09, ease: easeInOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -30 },
      { t: dur, v: 24, ease: easeInOutCubic },
    ]),
    panY: 0,
    rollDeg: 0,
    focusDepth: 1.0,
  };

  const wavePts = Array.from({ length: 48 }, (_, i) => {
    const x = 1040 + i * 11;
    const y = 395 + Math.sin(i * 0.36 - t * 6.2) * 44 * Math.cos(i * 0.06 + t * 0.5);
    return `${x},${y.toFixed(1)}`;
  }).join(" ");

  const dialDeg = sampleTrack(t, [
    { t: 0, v: -35 },
    { t: dur * 0.55, v: 42, ease: easeInOutCubic },
    { t: dur, v: 26, ease: easeOutCubic },
  ]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0D131A", overflow: "hidden" }}>
      <ParallaxPlane camera={cam} depth={0.45} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <rect x="-200" y="-120" width="2320" height="1320" fill="#131B24" />
          {/* Period lab shelves & copper cable spools */}
          <rect x="120" y="210" width="1680" height="22" fill="#2A241E" />
          {[260, 440, 620].map((cx) => (
            <g key={cx} transform={`translate(${cx}, 148)`}>
              <rect x="-46" y="-42" width="92" height="84" rx="6" fill="#A66537" stroke="#2B1A0F" strokeWidth="3" />
              <rect x="-56" y="-50" width="112" height="14" fill="#463B33" />
              <rect x="-56" y="36" width="112" height="14" fill="#463B33" />
            </g>
          ))}
        </svg>
      </ParallaxPlane>

      <ParallaxPlane camera={cam} depth={0.95} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="rd" />
          {/* Lab Bench Surface */}
          <polygon points="-140,680 2060,680 2120,1120 -180,1120" fill="#2B241E" />
          <polygon points="-140,680 2060,680 2120,1120 -180,1120" fill="url(#rd_woodGrain)" />

          {/* Glowing Vintage CRT Oscilloscope & Radio Switch Panel */}
          <rect x="975" y="245" width="740" height="440" rx="18" fill="#2A323B" stroke="#11161C" strokeWidth="6" />
          <rect x="1018" y="286" width="560" height="224" rx="12" fill="#0C221A" stroke="#1B2A24" strokeWidth="4" />
          <polyline points={wavePts} fill="none" stroke="#64F0AC" strokeWidth="5" filter="url(#rd_warmBloom)" />
          {/* Frequency Dial Knob Rotating */}
          <g transform={`translate(1635, 395) rotate(${dialDeg.toFixed(1)})`}>
            <circle cx="0" cy="0" r="34" fill="#181E24" stroke="#8A99A8" strokeWidth="3" />
            <line x1="0" y1="0" x2="0" y2="-26" stroke="#F0C778" strokeWidth="5" strokeLinecap="round" />
          </g>
          {/* Glowing indicator lamps */}
          {[1045, 1110, 1175].map((lx, i) => (
            <circle
              key={lx}
              cx={lx}
              cy="575"
              r="14"
              fill={i === 1 ? "#62E8A8" : "#F0B95B"}
              opacity={(0.65 + Math.sin(t * 4 + i) * 0.25).toFixed(2)}
            />
          ))}

          {/* Over-the-Shoulder Lab-Coat Engineer Silhouette & Articulated Reaching Arm */}
          <g transform={`translate(0, ${(organicBreath(t) * -3).toFixed(1)})`}>
            <path d="M 110 1090 C 140 720, 260 560, 480 545 C 640 535, 760 640, 815 1090 Z" fill="#C9C0B0" />
            <path d="M 110 1090 C 140 720, 260 560, 480 545 L 430 1090 Z" fill="#8C8476" opacity="0.55" />
            {/* Head silhouette in over-the-shoulder foreground */}
            <ellipse cx="472" cy="435" rx="115" ry="132" fill="#2A201B" />
            {/* Extended forearm & hand turning oscilloscope controls */}
            <path d="M 650 695 L 1160 592 L 1172 648 L 668 770 Z" fill="#D4C9B6" />
            <ellipse cx="1182" cy="616" rx="44" ry="26" fill="#DDA982" />
          </g>
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={shot.label}
        paletteMode={shot.paletteMode}
        eraBadge={
          shot.yearTag ? { year: shot.yearTag, subtitle: shot.headline || "Telecom R&D", opacity: 0.94 } : undefined
        }
      />
    </AbsoluteFill>
  );
};

/** Global Market Expansion Map with Animated Golden Connectivity Arcs */
const GlobalExpansionMapScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const arcProg = sampleTrack(t, [
    { t: 0.35, v: 0 },
    { t: Math.min(dur * 0.72, 4.2), v: 1, ease: easeInOutCubic },
    { t: dur, v: 1 },
  ]);

  // Stylized continent silhouettes + connectivity arcs radiating from Nordic HQ (980, 315)
  const targets = [
    { x: 430, y: 420, label: "Americas" },
    { x: 960, y: 580, label: "Africa" },
    { x: 1320, y: 505, label: "India & South Asia" },
    { x: 1560, y: 430, label: "East Asia" },
  ];

  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 52% 40%, #152538 0%, #09101A 75%)", fontFamily: "'Segoe UI', sans-serif" }}>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0 }}>
        <PainterlySvgDefs prefix="map" />
        {/* Stylized World Landmasses */}
        <g fill="#22354A" stroke="#36516E" strokeWidth="2">
          <path d="M 220 310 L 520 265 L 590 420 L 470 530 L 560 660 L 470 840 L 390 790 L 350 560 L 230 430 Z" />
          <path d="M 810 250 L 1160 220 L 1590 270 L 1660 440 L 1460 560 L 1300 575 L 1190 490 L 1060 520 L 1110 730 L 960 830 L 850 670 L 830 450 Z" />
          <path d="M 1490 670 L 1690 660 L 1730 780 L 1540 800 Z" />
        </g>

        {/* Radiating Golden Export & Telecom Signal Arcs */}
        {targets.map((dst, idx) => {
          const midX = (980 + dst.x) / 2;
          const midY = Math.min(315, dst.y) - 115;
          const localP = Math.max(0, Math.min(1, (arcProg - idx * 0.14) / 0.58));
          return (
            <g key={dst.label}>
              <path
                d={`M 980 315 Q ${midX} ${midY} ${dst.x} ${dst.y}`}
                fill="none"
                stroke="#F2C166"
                strokeWidth="4.5"
                strokeDasharray="900"
                strokeDashoffset={(900 * (1 - localP)).toFixed(1)}
                filter="url(#map_warmBloom)"
              />
              {localP > 0.7 && (
                <g opacity={((localP - 0.7) / 0.3).toFixed(2)}>
                  <circle cx={dst.x} cy={dst.y} r="10" fill="#F2C166" />
                  <text x={dst.x} y={dst.y + 34} textAnchor="middle" fill="#F3EBD8" fontSize="22" fontWeight="600">
                    {dst.label}
                  </text>
                </g>
              )}
            </g>
          );
        })}

        {/* Origin HQ Beacon */}
        <circle cx="980" cy="315" r="14" fill="#FFE196" filter="url(#map_warmBloom)" />
        <circle cx="980" cy="315" r={(18 + ((t * 28) % 34)).toFixed(1)} fill="none" stroke="#FFE196" strokeWidth="2.5" opacity="0.45" />
      </svg>

      <div style={{ position: "absolute", top: 92, left: 100 }}>
        <div style={{ fontSize: 18, letterSpacing: "0.14em", color: "#F2C15A", textTransform: "uppercase" }}>
          {shot.yearTag || "Global Expansion"}
        </div>
        <div style={{ fontSize: 48, fontWeight: 700, fontFamily: "Georgia, serif", color: "#F6EFE2", marginTop: 6 }}>
          {shot.headline || "Global Reach"}
        </div>
      </div>

      {shot.sourceFooter && (
        <div style={{ position: "absolute", bottom: 72, left: 100, fontSize: 16, color: "#9AA8B6" }}>
          Source: {shot.sourceFooter}
        </div>
      )}

      <CinemaFinishingOverlay frame={frame} recreationLabel={shot.label} paletteMode={shot.paletteMode} />
    </AbsoluteFill>
  );
};

/** Clean Animated Comparison / Ecosystem Shift Chart */
const ComparisonChartScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const items = shot.items ?? [
    { title: "Hardware-First Era", detail: "Durability, battery & keypad design", value: 82 },
    { title: "App Ecosystem Era", detail: "Touch OS, developers & third-party apps", value: 96, accent: true },
  ];

  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, #192230 0%, #0B0F17 75%)", fontFamily: "'Segoe UI', sans-serif" }}>
      <div style={{ position: "absolute", top: 96, left: 110, right: 110 }}>
        <div style={{ fontSize: 18, letterSpacing: "0.14em", color: "#E08B5E", textTransform: "uppercase" }}>
          {shot.yearTag || "Strategic Comparison"}
        </div>
        <div style={{ fontSize: 48, fontWeight: 700, fontFamily: "Georgia, serif", color: "#F6EFE2", marginTop: 6 }}>
          {shot.headline || "Why the Rules Changed"}
        </div>
        {shot.subheadline && <div style={{ fontSize: 22, color: "#B8C7D6", marginTop: 8 }}>{shot.subheadline}</div>}
      </div>

      <div style={{ position: "absolute", top: 310, left: 110, right: 110, display: "flex", flexDirection: "column", gap: 38 }}>
        {items.map((item, idx) => {
          const fillP = sampleTrack(t, [
            { t: 0.3 + idx * 0.45, v: 0 },
            { t: 1.4 + idx * 0.45, v: 1, ease: easeOutCubic },
            { t: dur, v: 1 },
          ]);
          const pct = Math.max(15, Math.min(100, item.value ?? 75));
          return (
            <div key={item.title}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12 }}>
                <span style={{ fontSize: 30, fontWeight: 700, color: item.accent ? "#F4C272" : "#E8EEF5" }}>{item.title}</span>
                <span style={{ fontSize: 21, color: "#B8C7D6" }}>{item.detail}</span>
              </div>
              <div style={{ width: "100%", height: 42, borderRadius: 8, backgroundColor: "rgba(255,255,255,0.08)", overflow: "hidden" }}>
                <div
                  style={{
                    width: `${(pct * fillP).toFixed(1)}%`,
                    height: "100%",
                    borderRadius: 8,
                    background: item.accent
                      ? "linear-gradient(90deg, #D9854E 0%, #F2C166 100%)"
                      : "linear-gradient(90deg, #3D6A8F 0%, #72B2DB 100%)",
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {shot.sourceFooter && (
        <div style={{ position: "absolute", bottom: 72, left: 110, fontSize: 16, color: "#9AA8B6" }}>
          Source: {shot.sourceFooter}
        </div>
      )}

      <CinemaFinishingOverlay frame={frame} recreationLabel={shot.label} paletteMode={shot.paletteMode} />
    </AbsoluteFill>
  );
};

/** Boardroom Strategy Tension Scene (Fictional Strategy Executive + Ecosystem Wall Diagram) */
const BoardroomStrategyScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const cam: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.0 },
      { t: dur, v: 1.06, ease: easeInOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -36 },
      { t: dur, v: 36, ease: easeInOutCubic },
    ]),
    panY: 0,
    rollDeg: 0,
    focusDepth: 1.0,
  };

  const blink = sampleNaturalBlink(t, [1.8, 5.2]);
  const breath = organicBreath(t);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0E14", overflow: "hidden" }}>
      <ParallaxPlane camera={cam} depth={0.45} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <rect x="-200" y="-120" width="2320" height="1320" fill="#131922" />
          {/* Illuminated Glass Strategy Wall with Abstract Competing Ecosystem Rings (No Logos) */}
          <rect x="160" y="160" width="940" height="520" rx="10" fill="#182230" stroke="#364A62" strokeWidth="4" />
          <circle cx="385" cy="420" r="115" fill="none" stroke="#6EB3DE" strokeWidth="6" opacity="0.82" />
          <text x="385" y="428" textAnchor="middle" fill="#D2E8F7" fontSize="24" fontWeight="600">Ecosystem A</text>
          <circle cx="660" cy="420" r="115" fill="none" stroke="#7AD4A6" strokeWidth="6" opacity="0.82" />
          <text x="660" y="428" textAnchor="middle" fill="#D4F5E4" fontSize="24" fontWeight="600">Ecosystem B</text>
          <circle cx="915" cy="420" r="78" fill="none" stroke="#E8A25B" strokeWidth="6" strokeDasharray="10 6" opacity="0.92" />
          <text x="915" y="428" textAnchor="middle" fill="#F7DEC2" fontSize="22" fontWeight="600">3rd Path</text>
        </svg>
      </ParallaxPlane>

      <ParallaxPlane camera={cam} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          {/* Conference Table */}
          <polygon points="100,820 1840,820 1940,1100 0,1100" fill="#1B212B" stroke="#0C1016" strokeWidth="4" />
          {/* Fictional Strategy Executive (Tailored Navy Blazer, Salt-and-Pepper Hair, Glasses) */}
          <g transform={`translate(1360, ${(520 + breath * -3).toFixed(1)})`}>
            <path d="M -175 340 C -155 170, -90 115, 0 105 C 95 115, 160 170, 180 340 Z" fill="#1E2C3E" />
            <path d="M -52 108 L 0 215 L 52 108 Z" fill="#DDE6F0" />
            <rect x="-38" y="38" width="76" height="86" rx="20" fill="#C99B7E" />
            <path d="M -78 -72 C -72 -148, 72 -148, 78 -72 C 82 -10, 62 56, 0 64 C -62 56, -82 -10, -78 -72 Z" fill="#D9AB8E" />
            <path d="M -82 -74 C -84 -152, 78 -152, 82 -74 C 48 -110, -48 -110, -82 -74 Z" fill="#4E525A" />
            {/* Glasses & Reflective Gaze */}
            <rect x="-56" y="-56" width="46" height="28" rx="5" fill="rgba(210,235,255,0.16)" stroke="#1E242C" strokeWidth="3.5" />
            <rect x="10" y="-56" width="46" height="28" rx="5" fill="rgba(210,235,255,0.16)" stroke="#1E242C" strokeWidth="3.5" />
            <line x1="-10" y1="-42" x2="10" y2="-42" stroke="#1E242C" strokeWidth="3.5" />
            <circle cx="-36" cy="-42" r={4.5 * blink} fill="#1B222A" />
            <circle cx="30" cy="-42" r={4.5 * blink} fill="#1B222A" />
            <path d="M -20 18 Q 0 15 20 18" fill="none" stroke="#6B483A" strokeWidth="3" strokeLinecap="round" />
          </g>
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={shot.label}
        paletteMode={shot.paletteMode}
        eraBadge={shot.yearTag ? { year: shot.yearTag, subtitle: shot.headline || "Strategic Crossroads", opacity: 0.92 } : undefined}
      />
    </AbsoluteFill>
  );
};

/** Modern Telecom Reinvention Skyline (5G Towers, Fiber Light Trails, Hopeful Twilight) */
const ModernReinventionSkylineScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  const cam: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.0 },
      { t: dur, v: 1.06, ease: easeOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -44 },
      { t: dur, v: 44, ease: easeInOutCubic },
    ]),
    panY: 0,
    rollDeg: 0,
    focusDepth: 1.0,
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#09131E", overflow: "hidden" }}>
      <ParallaxPlane camera={cam} depth={0.35} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="skyMod" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#0D1E32" />
              <stop offset="55%" stopColor="#1D3D58" />
              <stop offset="100%" stopColor="#D6A668" />
            </linearGradient>
          </defs>
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#skyMod)" />
        </svg>
      </ParallaxPlane>

      <ParallaxPlane camera={cam} depth={0.9} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="mr" />
          {/* Modern Nordic Skyline Silhouettes */}
          <path
            d="M -140 820 L 80 820 L 80 560 L 210 560 L 210 740 L 340 740 L 340 470 L 490 470 L 490 710 L 720 710 L 720 510 L 920 510 L 920 760 L 1220 760 L 1220 450 L 1430 450 L 1430 720 L 1660 720 L 1660 540 L 1850 540 L 1850 820 L 2100 820 L 2100 1120 L -140 1120 Z"
            fill="#101D2A"
          />
          {/* Telecom Network Towers with Pulsing Signal Rings */}
          {[560, 1080, 1540].map((tx, idx) => (
            <g key={tx} transform={`translate(${tx}, 410)`}>
              <path d="M 0 -130 L -34 330 L 34 330 Z" fill="none" stroke="#537A99" strokeWidth="5" />
              <circle cx="0" cy="-130" r="10" fill="#7CD6B8" filter="url(#mr_warmBloom)" />
              <circle
                cx="0"
                cy="-130"
                r={(22 + ((t * 42 + idx * 24) % 72)).toFixed(1)}
                fill="none"
                stroke="#7CD6B8"
                strokeWidth="3"
                opacity="0.55"
              />
            </g>
          ))}
          {/* Animated Fiber-Optic Data Trails Flowing Across Horizon */}
          {[760, 815, 870].map((fy, i) => (
            <line
              key={fy}
              x1="-120"
              y1={fy}
              x2="2040"
              y2={fy}
              stroke={i === 1 ? "#F2C572" : "#7CD6B8"}
              strokeWidth="4"
              strokeDasharray="110 220"
              strokeDashoffset={(-t * (220 + i * 70)).toFixed(1)}
              opacity="0.72"
            />
          ))}
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={shot.label}
        paletteMode={shot.paletteMode}
        eraBadge={shot.yearTag ? { year: shot.yearTag, subtitle: shot.headline || "Network Reinvention", opacity: 0.94 } : undefined}
      />
    </AbsoluteFill>
  );
};

/** Reflective Entrepreneur Lessons Takeaway Scene (Chapter 10) */
const LessonsTakeawayScene: React.FC<{ shot: DocumentaryShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const items = shot.items ?? [
    { title: "1. Past Leadership Is Temporary", detail: "Success in one era never guarantees dominance in the next." },
    { title: "2. Ecosystems Beat Standalone Products", detail: "Watch when customer value shifts from hardware to software platforms." },
    { title: "3. Reinvent Before It Is Too Late", detail: "Divesting a declining core can fund a company's next century." },
  ];

  const fadeOut = sampleTrack(t, [
    { t: 0, v: 1 },
    { t: Math.max(0.5, dur - 0.9), v: 1 },
    { t: dur, v: 0, ease: easeInOutCubic },
  ]);

  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 38%, #1C2735 0%, #0A0F16 76%)", fontFamily: "'Segoe UI', sans-serif" }}>
      <div style={{ position: "absolute", top: 96, left: 110 }}>
        <div style={{ fontSize: 18, letterSpacing: "0.14em", color: "#E5B463", textTransform: "uppercase" }}>
          {shot.yearTag || "Key Entrepreneur Lessons"}
        </div>
        <div style={{ fontSize: 50, fontWeight: 700, fontFamily: "Georgia, serif", color: "#F7F0E4", marginTop: 6 }}>
          {shot.headline || "What Business Builders Can Learn"}
        </div>
      </div>

      <div style={{ position: "absolute", top: 270, left: 110, right: 110, display: "flex", flexDirection: "column", gap: 26 }}>
        {items.map((item, idx) => {
          const reveal = sampleTrack(t, [
            { t: 0, v: 0 },
            { t: 0.35 + idx * 1.1, v: 0 },
            { t: 1.0 + idx * 1.1, v: 1, ease: easeOutCubic },
            { t: dur, v: 1 },
          ]);
          return (
            <div
              key={item.title}
              style={{
                padding: "26px 34px",
                borderLeft: "5px solid #E5B463",
                borderRadius: 8,
                backgroundColor: "rgba(18, 25, 36, 0.84)",
                opacity: reveal,
                transform: `translateX(${((1 - reveal) * -28).toFixed(1)}px)`,
              }}
            >
              <div style={{ fontSize: 30, fontWeight: 700, color: "#F5CA7B" }}>{item.title}</div>
              <div style={{ fontSize: 22, color: "#D6E0EA", marginTop: 8 }}>{item.detail}</div>
            </div>
          );
        })}
      </div>

      <CinemaFinishingOverlay frame={frame} recreationLabel={shot.label} paletteMode={shot.paletteMode} fadeOpacity={fadeOut} />
    </AbsoluteFill>
  );
};

const renderDocumentaryShot = (shot: DocumentaryShotSpec, fps: number): React.ReactNode => {
  switch (shot.template) {
    case "nostalgia_hook":
      return <NostalgiaHookScene shot={shot} />;
    case "wide_historic_mill":
      return <Shot01WideEstablishingMill durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "macro_grindstone":
      return <Shot02ObjectCloseupGrindstone durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "medium_mill_worker":
      return <Shot03MediumMillWorkerAction durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "closeup_mill_worker":
      return <Shot04CloseupMillWorker durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "business_model_diagram":
      return <BusinessModelDiagramScene shot={shot} />;
    case "rd_lab_over_shoulder":
      return <RdLabOverShoulderScene shot={shot} />;
    case "macro_product_workbench":
      return <Shot05ObjectCloseupHandsetLab durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "global_expansion_map":
      return <GlobalExpansionMapScene shot={shot} />;
    case "comparison_chart":
      return <ComparisonChartScene shot={shot} />;
    case "boardroom_strategy":
      return <BoardroomStrategyScene shot={shot} />;
    case "verified_evidence_card":
      return (
        <VerifiedEvidenceCard
          dateLabel={shot.yearTag || "Historical Record"}
          headline={shot.headline || "Verified Business Filing"}
          summary={shot.subheadline || ""}
          sourceTitle={shot.sourceFooter || "Official Company Filing"}
          sourcePublisher="Primary Corporate Source"
          fps={fps}
          durationInFrames={shot.durationInFrames}
        />
      );
    case "modern_reinvention_skyline":
      return <ModernReinventionSkylineScene shot={shot} />;
    case "medium_engineer_suspense":
      return <Shot06MediumMobileEngineerSuspense durationInFrames={shot.durationInFrames} fps={fps} recreationLabel={shot.label} />;
    case "business_timeline":
      return (
        <AnimatedBusinessTimeline
          title={shot.headline || "Business Evolution"}
          subtitle={shot.subheadline || ""}
          milestones={shot.milestones || []}
          sourceFooter={shot.sourceFooter || "Official Company Filings"}
          fps={fps}
          durationInFrames={shot.durationInFrames}
        />
      );
    case "lessons_takeaway":
      return <LessonsTakeawayScene shot={shot} />;
    default:
      return <NostalgiaHookScene shot={shot} />;
  }
};

/**
 * Reusable V1.3 Multi-Shot Documentary Chapter Compositor.
 * Sequences any chapter's dynamic 4–12s shots cleanly against measured chapter audio.
 */
export const DocumentaryChapterComposition: React.FC<DocumentaryChapterProps> = ({ fps, shots }) => {
  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#080605" }}>
      {shots.map((shot) => {
        const from = cursor;
        cursor += shot.durationInFrames;
        return (
          <Sequence key={shot.id} from={from} durationInFrames={shot.durationInFrames}>
            {renderDocumentaryShot(shot, fps)}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
