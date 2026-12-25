import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { MillWorkerCloseUpArt, MillWorkerMediumArt } from "../engine/AnatomicalCharacters";
import { CameraState, ParallaxPlane } from "../engine/camera";
import {
  easeAnticipateOut,
  easeInOutCubic,
  easeInOutQuint,
  easeOutBackSoft,
  easeOutCubic,
  organicBreath,
  sampleNaturalBlink,
  sampleTrack,
} from "../engine/easing";
import { MobileEngineerMediumArt } from "../engine/MobileEngineerArt";
import { CinemaFinishingOverlay, PainterlySvgDefs } from "../engine/PainterlyOverlay";

export type ShotProps = {
  durationInFrames: number;
  fps: number;
  recreationLabel: string;
};

/**
 * SHOT 1 — WIDE ESTABLISHING EXTERIOR (1865 Nokia Wood Pulp Mill on the Finnish River).
 * Opens with a subtle dark keypad-phone silhouette contrast dissolving through morning mist
 * into a painterly multi-plane crane-down over the 1865 timber mill, turning overshot waterwheel,
 * rushing river rapids, chimney smoke, and Nordic pine forest at golden dawn.
 */
export const Shot01WideEstablishingMill: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const s = (v: number) => (v / 7.0) * dur;

  // Purposeful cinematic crane-down + lateral glide (multi-plane parallax, NOT a static zoom)
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.08 },
      { t: dur, v: 1.02, ease: easeOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -64 },
      { t: dur, v: 46, ease: easeInOutCubic },
    ]),
    panY: sampleTrack(t, [
      { t: 0, v: -48 },
      { t: dur, v: 18, ease: easeInOutCubic },
    ]),
    rollDeg: 0,
    focusDepth: 1.0,
  };

  // Subtle opening silhouette hook motif dissolving cleanly into the 1865 dawn mill
  const phoneGhostOpacity = sampleTrack(t, [
    { t: 0, v: 0.72 },
    { t: s(1.1), v: 0.72 },
    { t: s(2.4), v: 0, ease: easeInOutCubic },
    { t: dur, v: 0 },
  ]);

  const eraOpacity = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: s(2.2), v: 0 },
    { t: s(3.0), v: 0.96, ease: easeOutCubic },
    { t: dur - 0.8, v: 0.96 },
    { t: dur, v: 0, ease: easeInOutCubic },
  ]);

  const fadeOpacity = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: 0.45, v: 1, ease: easeOutCubic },
    { t: dur, v: 1 },
  ]);

  const wheelDeg = t * 28;
  const smokePuffs = [0, 1, 2, 3, 4, 5, 6].map((i) => {
    const c = (t * 0.22 + i * 0.145) % 1;
    return {
      i,
      x: 1215 + c * 210 + Math.sin(t * 1.1 + i) * 18,
      y: 235 - c * 220,
      rx: 24 + c * 74,
      ry: 16 + c * 42,
      op: Math.sin(c * Math.PI) * 0.42,
    };
  });

  const sprayDrops = Array.from({ length: 18 }, (_, i) => {
    const c = (t * 1.45 + i * 0.19) % 1;
    return {
      i,
      x: 785 + Math.cos(i * 1.3) * 45 + c * 68,
      y: 675 + c * 85 - Math.sin(c * Math.PI) * 32,
      r: 2.2 + (i % 3) * 1.4,
      op: Math.sin(c * Math.PI) * 0.72,
    };
  });

  const branchSway = Math.sin(t * 0.9) * 2.2;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0E14", overflow: "hidden" }}>
      {/* PLANE 1 (Depth 0.2): Golden Nordic Dawn Sky, Clouds & Sun Halo */}
      <ParallaxPlane camera={camera} depth={0.2} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s1Sky" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#172538" />
              <stop offset="36%" stopColor="#354D63" />
              <stop offset="68%" stopColor="#B88352" />
              <stop offset="100%" stopColor="#F5CA82" />
            </linearGradient>
            <radialGradient id="s1Sun" cx="34%" cy="54%" r="44%">
              <stop offset="0%" stopColor="#FFF4D0" stopOpacity="0.92" />
              <stop offset="40%" stopColor="#F2B968" stopOpacity="0.46" />
              <stop offset="100%" stopColor="#F2B968" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="s1CloudWarm" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#F4CA8E" stopOpacity="0.46" />
              <stop offset="55%" stopColor="#D69E6B" stopOpacity="0.18" />
              <stop offset="100%" stopColor="#D69E6B" stopOpacity="0" />
            </radialGradient>
          </defs>
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#s1Sky)" />
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#s1Sun)" />
          {/* Soft painterly drifting golden dawn cloud wisps */}
          <g transform={`translate(${(t * 9).toFixed(1)}, 0)`}>
            <ellipse cx="420" cy="245" rx="390" ry="62" fill="url(#s1CloudWarm)" />
            <ellipse cx="1180" cy="205" rx="480" ry="68" fill="url(#s1CloudWarm)" />
            <ellipse cx="1640" cy="305" rx="360" ry="52" fill="url(#s1CloudWarm)" />
          </g>
        </svg>
      </ParallaxPlane>

      {/* PLANE 2 (Depth 0.45): Distant Finnish Pine Ridges & Valley Mist */}
      <ParallaxPlane camera={camera} depth={0.45} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s1Mist" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#F7DCB0" stopOpacity="0" />
              <stop offset="50%" stopColor="#F7DCB0" stopOpacity="0.48" />
              <stop offset="100%" stopColor="#F7DCB0" stopOpacity="0" />
            </linearGradient>
          </defs>
          {/* Distant hazy Nordic hills */}
          <path
            d="M -220 675 Q 140 530 480 595 T 1180 565 T 1860 585 L 2160 555 L 2160 1080 L -220 1080 Z"
            fill="#2B3B4B"
            opacity="0.78"
          />
          {/* Layered organic Finnish spruce forest silhouettes (hundreds of needle spires, zero flat triangles) */}
          <g fill="#19242D">
            {Array.from({ length: 34 }, (_, i) => {
              const tx = -140 + i * 68 + ((i * 23) % 24);
              const th = 95 + ((i * 37) % 85);
              const ty = 690 - th;
              return (
                <path
                  key={i}
                  d={`M ${tx} ${ty} L ${tx - 24} ${ty + th * 0.42} L ${tx - 12} ${ty + th * 0.4} L ${tx - 34} ${ty + th * 0.78} L ${tx - 18} ${ty + th * 0.76} L ${tx - 40} 725 L ${tx + 40} 725 L ${tx + 18} ${ty + th * 0.76} L ${tx + 34} ${ty + th * 0.78} L ${tx + 12} ${ty + th * 0.4} L ${tx + 24} ${ty + th * 0.42} Z`}
                />
              );
            })}
          </g>
          <g transform={`translate(${((t * 16) % 360 - 160).toFixed(1)}, 0)`}>
            <ellipse cx="480" cy="635" rx="540" ry="56" fill="url(#s1Mist)" />
            <ellipse cx="1420" cy="648" rx="580" ry="52" fill="url(#s1Mist)" />
          </g>
        </svg>
      </ParallaxPlane>

      {/* PLANE 3 (Depth 0.9): 1865 Timber Wood-Pulp Mill, Overshot Waterwheel & Nokianvirta Rapids */}
      <ParallaxPlane camera={camera} depth={0.9} zIndex={3}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s1" />
          <defs>
            <linearGradient id="s1River" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#354C5C" />
              <stop offset="45%" stopColor="#1E2F3D" />
              <stop offset="100%" stopColor="#0E1720" />
            </linearGradient>
            <linearGradient id="s1MillTimber" x1="0%" y1="0%" x2="100%" y2="85%">
              <stop offset="0%" stopColor="#5C402A" />
              <stop offset="46%" stopColor="#382518" />
              <stop offset="100%" stopColor="#1B120C" />
            </linearGradient>
            <radialGradient id="s1WinGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFE196" />
              <stop offset="65%" stopColor="#DF943E" />
              <stop offset="100%" stopColor="#854516" />
            </radialGradient>
            <radialGradient id="s1Smoke" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#E6D8C2" stopOpacity="0.65" />
              <stop offset="65%" stopColor="#B8A996" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#B8A996" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Rushing Nokianvirta River */}
          <rect x="-200" y="720" width="2320" height="440" fill="url(#s1River)" />
          {/* Animated Golden Sunrise Reflections & River Current Ripples */}
          {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => {
            const rx = ((i * 230 + t * (44 + (i % 3) * 14)) % 2100) - 120;
            const ry = 746 + (i % 5) * 48;
            return (
              <ellipse
                key={i}
                cx={rx.toFixed(1)}
                cy={ry}
                rx={95 + (i % 3) * 35}
                ry={4.5}
                fill={i % 2 === 0 ? "#F2C478" : "#A7C4D4"}
                opacity={i % 2 === 0 ? 0.34 : 0.24}
              />
            );
          })}

          {/* Rocky Finnish Riverbank Foundation */}
          <path
            d="M 620 735 C 740 688, 920 676, 1180 682 L 1980 695 L 1980 795 L 660 795 Z"
            fill="#28231E"
          />

          {/* Curling Brick Chimney Smoke Plume */}
          <g>
            {smokePuffs.map((p) => (
              <ellipse
                key={p.i}
                cx={p.x.toFixed(1)}
                cy={p.y.toFixed(1)}
                rx={p.rx.toFixed(1)}
                ry={p.ry.toFixed(1)}
                fill="url(#s1Smoke)"
                opacity={p.op.toFixed(3)}
              />
            ))}
          </g>

          {/* Tall Brick Industrial Chimney */}
          <polygon points="1182,420 1244,420 1234,228 1192,228" fill="#4E2D20" />
          <polygon points="1182,420 1206,420 1202,228 1192,228" fill="#8C5336" opacity="0.58" />
          <rect x="1186" y="220" width="54" height="14" fill="#2E1A12" />

          {/* Grand 1865 Timber & Stone Wood-Pulp Mill Architecture */}
          <g filter="url(#s1_inkEdge)">
            {/* Stone lower foundation wall */}
            <rect x="820" y="612" width="640" height="122" fill="#3B352F" />
            {/* Main weathered timber mill hall */}
            <rect x="832" y="420" width="615" height="200" fill="url(#s1MillTimber)" />
            <rect x="832" y="420" width="615" height="200" fill="url(#s1_woodGrain)" />
            {/* Pitched Nordic Steep Timber Gable Roof */}
            <polygon points="790,428 1140,262 1495,428" fill="#251A13" />
            <polygon points="790,428 1140,262 1140,285 815,436" fill="#C48B4B" opacity="0.34" />
            {/* Secondary Mill Wing */}
            <rect x="1395" y="478" width="290" height="248" fill="#261A12" />
            <polygon points="1378,484 1545,388 1712,484" fill="#1C130E" />
          </g>

          {/* Glowing Warm Arched Mill Windows (signaling interior human craft!) */}
          {[925, 1045, 1165, 1285].map((wx, idx) => (
            <g key={idx}>
              <path
                d={`M ${wx} 590 L ${wx} 490 A 30 30 0 0 1 ${wx + 60} 490 L ${wx + 60} 590 Z`}
                fill="url(#s1WinGlow)"
                filter="url(#s1_warmBloom)"
              />
              <line x1={wx + 30} y1="460" x2={wx + 30} y2="590" stroke="#24160E" strokeWidth="4" />
              <line x1={wx} y1="528" x2={wx + 60} y2="528" stroke="#24160E" strokeWidth="4" />
              {/* Shimmering horizontal broken-water golden reflection ripples below each arched window */}
              {[0, 1, 2, 3, 4, 5].map((ri) => {
                const ry = 748 + ri * 24;
                const rw = 52 - ri * 4 + Math.sin(t * 4.2 + idx * 1.3 + ri) * 10;
                const rxShift = Math.sin(t * 3.1 + ri * 1.7 + idx) * 8;
                return (
                  <ellipse
                    key={ri}
                    cx={(wx + 30 + rxShift).toFixed(1)}
                    cy={ry}
                    rx={Math.max(10, rw * 0.55).toFixed(1)}
                    ry={(4.2 - ri * 0.35).toFixed(1)}
                    fill="#F2B85E"
                    opacity={(0.28 - ri * 0.036).toFixed(3)}
                  />
                );
              })}
            </g>
          ))}

          {/* Wooden Sluice Chute & Massive Rotating Overshot Waterwheel */}
          <rect x="595" y="485" width="245" height="24" fill="#46311F" />
          {/* Pouring water stream hitting wheel paddles */}
          <path
            d="M 602 500 C 665 504, 718 525, 745 588 L 768 588 C 742 520, 680 492, 602 490 Z"
            fill="#C9E2EE"
            opacity="0.72"
          />
          <g transform={`translate(815, 645) rotate(${wheelDeg.toFixed(2)})`}>
            <circle cx="0" cy="0" r="118" fill="none" stroke="#3F2B1B" strokeWidth="22" />
            <circle cx="0" cy="0" r="98" fill="none" stroke="#21160E" strokeWidth="5" />
            {[0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map((deg) => (
              <g key={deg} transform={`rotate(${deg})`}>
                <rect x="-5" y="-114" width="10" height="114" fill="#4E3522" />
                <rect x="-14" y="-128" width="28" height="10" rx="2" fill="#6B4A30" />
              </g>
            ))}
            <circle cx="0" cy="0" r="24" fill="#322B26" />
          </g>

          {/* Animated Churning White Water Spray & Foam under Wheel */}
          <ellipse
            cx="820"
            cy="754"
            rx={(92 + Math.sin(t * 7) * 8).toFixed(1)}
            ry="18"
            fill="#DFEEF5"
            opacity="0.58"
          />
          {sprayDrops.map((d) => (
            <circle
              key={d.i}
              cx={d.x.toFixed(1)}
              cy={d.y.toFixed(1)}
              r={d.r}
              fill="#F2FAFF"
              opacity={d.op.toFixed(2)}
            />
          ))}

          {/* Stacked Timber Raft Logs Floating Beside Riverbank */}
          <g transform="translate(260, 745)">
            {[0, 1, 2, 3, 4].map((i) => (
              <rect
                key={i}
                x={i * 34}
                y={Math.sin(t * 1.8 + i) * 3}
                width="175"
                height="16"
                rx="8"
                fill={i % 2 === 0 ? "#4F3724" : "#3E2B1C"}
              />
            ))}
          </g>
        </svg>
      </ParallaxPlane>

      {/* PLANE 4 (Depth 1.45): Out-of-Focus Swaying Foreground Pine Boughs */}
      <ParallaxPlane camera={camera} depth={1.45} blurPx={3.2} zIndex={4}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <g transform={`translate(-20, 40) rotate(${branchSway.toFixed(2)})`}>
            <path
              d="M -60 0 C 120 42, 260 118, 360 195 L 250 185 L 305 245 L 155 190 L 188 265 L 42 180 L -60 220 Z"
              fill="#0E1418"
            />
          </g>
          <g transform={`translate(1940, 860) rotate(${(-branchSway * 0.8).toFixed(2)})`}>
            <path
              d="M 60 200 C -120 120, -290 60, -440 160 L -290 220 L -360 270 L 60 270 Z"
              fill="#0C1115"
            />
          </g>
        </svg>
      </ParallaxPlane>

      {/* Opening Hook Visual Contrast: Subtle Translucent Keypad Phone Silhouette Dissolving into Dawn */}
      {phoneGhostOpacity > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            zIndex: 9,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            opacity: phoneGhostOpacity,
            pointerEvents: "none",
          }}
        >
          <svg width="260" height="460" viewBox="0 0 260 460">
            <rect
              x="54"
              y="32"
              width="152"
              height="386"
              rx="42"
              fill="rgba(12, 16, 22, 0.64)"
              stroke="rgba(242, 206, 146, 0.72)"
              strokeWidth="3"
            />
            <rect
              x="82"
              y="84"
              width="96"
              height="92"
              rx="10"
              fill="rgba(242, 206, 146, 0.14)"
              stroke="rgba(242, 206, 146, 0.52)"
              strokeWidth="2"
            />
            {[0, 1, 2, 3].map((r) =>
              [0, 1, 2].map((c) => (
                <rect
                  key={`${r}_${c}`}
                  x={84 + c * 33}
                  y={214 + r * 36}
                  width="25"
                  height="20"
                  rx="6"
                  fill="rgba(242, 206, 146, 0.25)"
                />
              ))
            )}
          </svg>
        </div>
      )}

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={recreationLabel}
        paletteMode="mill_1865"
        eraBadge={{ year: "1865", subtitle: "Nokia Wood Pulp Mill · Finland", opacity: eraOpacity }}
        fadeOpacity={fadeOpacity}
      />
    </AbsoluteFill>
  );
};

/**
 * SHOT 2 — TACTILE OBJECT CLOSE-UP (Spinning Granite Millstone Grinding Wet Spruce into Pulp).
 * Dramatic low-angle macro framing with meshing iron gears, flying backlit water/fiber spray,
 * rich granite & woodgrain textures, and subtle machinery micro-vibration.
 */
export const Shot02ObjectCloseupGrindstone: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  // Tactile mechanical micro-rumble + controlled macro lateral drift
  const vibX = Math.sin(t * 42) * 0.9 + Math.cos(t * 27) * 0.6;
  const vibY = Math.cos(t * 36) * 0.9;
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.03 },
      { t: dur, v: 1.11, ease: easeInOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -26 },
      { t: dur, v: 32, ease: easeInOutCubic },
    ]) + vibX,
    panY: vibY,
    rollDeg: -1.4,
    focusDepth: 1.0,
  };

  const stoneDeg = t * 88;
  const gearDeg = -t * 54;

  // Flying backlit sawdust & water spray particles shooting off the grinding contact line
  const spray = Array.from({ length: 28 }, (_, i) => {
    const c = (t * 1.9 + i * 0.13) % 1;
    const spread = ((i % 9) - 4) * 24;
    return {
      i,
      x: 960 - c * 460 + spread * 0.4,
      y: 590 + c * 290 + spread * c * 1.1 - Math.sin(c * Math.PI) * 75,
      r: 2.2 + (i % 4) * 1.8,
      isWater: i % 2 === 0,
      op: Math.sin(c * Math.PI) * 0.85,
    };
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#140E0A", overflow: "hidden" }}>
      {/* Background Dark Timber Mill Wall in Warm Sunlit Haze */}
      <ParallaxPlane camera={camera} depth={0.35} blurPx={3.5} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <radialGradient id="s2BgGlow" cx="28%" cy="22%" r="72%">
              <stop offset="0%" stopColor="#9A6B38" stopOpacity="0.62" />
              <stop offset="50%" stopColor="#3B281B" />
              <stop offset="100%" stopColor="#120C08" />
            </radialGradient>
          </defs>
          <rect x="-180" y="-120" width="2280" height="1320" fill="url(#s2BgGlow)" />
          <polygon points="100,-40 720,-40 1480,1080 560,1080" fill="#FFD996" opacity="0.16" />
        </svg>
      </ParallaxPlane>

      {/* Hero Macro Plane: Spinning Wet Granite Grindstone + Pressed Spruce Log + Pulp Cascade */}
      <ParallaxPlane camera={camera} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s2" />
          <defs>
            <radialGradient id="s2Stone" cx="35%" cy="32%" r="65%">
              <stop offset="0%" stopColor="#A69986" />
              <stop offset="48%" stopColor="#6D6458" />
              <stop offset="86%" stopColor="#3B352F" />
              <stop offset="100%" stopColor="#211D1A" />
            </radialGradient>
            <linearGradient id="s2Log" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#F0D1A2" />
              <stop offset="38%" stopColor="#B88754" />
              <stop offset="85%" stopColor="#664528" />
              <stop offset="100%" stopColor="#332113" />
            </linearGradient>
            <linearGradient id="s2PulpFlow" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#F5EAD2" />
              <stop offset="55%" stopColor="#D8C9AA" />
              <stop offset="100%" stopColor="#9B8D72" />
            </linearGradient>
          </defs>

          {/* Heavy Wooden Pulp Flume Trough Below */}
          <path d="M 180 790 L 1760 790 L 1690 1090 L 250 1090 Z" fill="#3B2718" />
          <path d="M 180 790 L 1760 790 L 1690 1090 L 250 1090 Z" fill="url(#s2_woodGrain)" />
          {/* Flowing Wet Fibrous Wood-Pulp Slurry Inside Trough */}
          <path
            d={`M 230 845 Q 680 ${(828 + Math.sin(t * 6) * 8).toFixed(1)} 1040 848 T 1710 842 L 1680 990 L 260 990 Z`}
            fill="url(#s2PulpFlow)"
          />

          {/* GIANT ROTATING GRANITE GRINDSTONE DRUM (Left-Center Hero Object) */}
          <g transform={`translate(620, 560) rotate(${stoneDeg.toFixed(2)})`}>
            <circle cx="0" cy="0" r="395" fill="url(#s2Stone)" stroke="#1D1916" strokeWidth="10" />
            {/* Radial stone chiseled grooves & wet texture streaks */}
            {Array.from({ length: 24 }, (_, idx) => (
              <g key={idx} transform={`rotate(${idx * 15})`}>
                <line x1="120" y1="0" x2="386" y2="0" stroke="#26211D" strokeWidth="3.5" opacity="0.42" />
                <line x1="210" y1="9" x2="382" y2="9" stroke="#C8BCAA" strokeWidth="2.2" opacity="0.28" />
              </g>
            ))}
            {/* Heavy forged iron center hub & bolts */}
            <circle cx="0" cy="0" r="118" fill="#38332E" stroke="#181411" strokeWidth="8" />
            <circle cx="0" cy="0" r="52" fill="#5A5046" />
            {[0, 60, 120, 180, 240, 300].map((a) => (
              <circle
                key={a}
                cx={Math.cos((a * Math.PI) / 180) * 86}
                cy={Math.sin((a * Math.PI) / 180) * 86}
                r="11"
                fill="#8A704C"
              />
            ))}
          </g>
          {/* Warm Sunlit Wet Rim Specular Along Top Arc of Grindstone */}
          <path
            d="M 320 305 A 395 395 0 0 1 925 312"
            fill="none"
            stroke="#FFE5B2"
            strokeWidth="9"
            opacity="0.65"
            filter="url(#s2_warmBloom)"
          />

          {/* PEELED SPRUCE PULPWOOD LOGS BEING PRESSED AGAINST GRINDSTONE (Right Hero) */}
          <g transform={`translate(${(Math.sin(t * 24) * 1.5).toFixed(1)}, 0)`}>
            {/* Heavy iron press clamp box */}
            <rect x="1080" y="390" width="640" height="310" rx="10" fill="#2A2521" stroke="#14110F" strokeWidth="6" />
            <rect x="1120" y="340" width="76" height="410" fill="#463E37" />
            {/* Stacked Wet Spruce Logs */}
            {[465, 565, 655].map((ly, i) => (
              <g key={i}>
                <rect x="975" y={ly - 42} width="540" height="86" rx="34" fill="url(#s2Log)" />
                <rect x="975" y={ly - 42} width="540" height="86" rx="34" fill="url(#s2_woodGrain)" />
              </g>
            ))}
            {/* Iron Pressure Piston Arm */}
            <rect x="1340" y="495" width="420" height="62" fill="#4E4740" stroke="#181412" strokeWidth="4" />
          </g>

          {/* Cascades of Fresh Creamy Fibrous Wood-Pulp Ribbons + Frothy Steam Pouring Off Grindstone */}
          <g>
            <path
              d={`M 968 525 C 1018 595, 1022 718, 1002 858 L 908 858 C 928 730, 938 615, 954 532 Z`}
              fill="url(#s2PulpFlow)"
              opacity="0.92"
            />
            <path
              d={`M 956 548 C 986 628, 982 732, 968 856 L 934 856 C 946 738, 954 635, 946 552 Z`}
              fill="#FFF8EA"
              opacity="0.62"
            />
            {/* Frothy splash cloud where pulp hits trough */}
            {[0, 1, 2, 3].map((fi) => (
              <ellipse
                key={fi}
                cx={(915 + fi * 32 + Math.sin(t * 7 + fi) * 6).toFixed(1)}
                cy={(842 + (fi % 2) * 8).toFixed(1)}
                rx={(26 + (fi % 2) * 12).toFixed(1)}
                ry="14"
                fill="#F7EFE0"
                opacity="0.72"
              />
            ))}
          </g>

          {/* Backlit Flying Water Droplets & Golden Spruce Wood Fibers */}
          <g>
            {spray.map((p) => (
              <circle
                key={p.i}
                cx={p.x.toFixed(1)}
                cy={p.y.toFixed(1)}
                r={p.r}
                fill={p.isWater ? "#E6F4FA" : "#F5D08E"}
                opacity={p.op.toFixed(2)}
              />
            ))}
          </g>
        </svg>
      </ParallaxPlane>

      {/* Foreground Depth-of-Field Bokeh: Heavy Rotating Iron Gear Meshing on Right Edge */}
      <ParallaxPlane camera={camera} depth={1.48} blurPx={3.8} zIndex={3}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <g transform={`translate(1840, 880) rotate(${gearDeg.toFixed(2)})`} fill="#15110E">
            <circle cx="0" cy="0" r="240" />
            {Array.from({ length: 14 }, (_, i) => (
              <rect
                key={i}
                x="-22"
                y="-282"
                width="44"
                height="58"
                rx="6"
                transform={`rotate(${(i * 360) / 14})`}
              />
            ))}
            <circle cx="0" cy="0" r="115" fill="#2A2018" />
          </g>
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay frame={frame} recreationLabel={recreationLabel} paletteMode="mill_1865" />
    </AbsoluteFill>
  );
};

/**
 * SHOT 3 — MEDIUM 3/4 ACTION SHOT (1865 Mill Worker Pulling the Heavy Pulp-Press Lever).
 * Uses IK-solved MillWorkerMediumArt so both 5-finger hands stay physically locked onto the
 * oak lever grip as he transfers full body weight into the pull, compressing wet wood pulp.
 */
export const Shot03MediumMillWorkerAction: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const s = (v: number) => (v / 7.5) * dur;

  // Purposeful lateral dolly-track matching the worker's physical pull momentum
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.02 },
      { t: s(4.8), v: 1.08, ease: easeInOutCubic },
      { t: dur, v: 1.11, ease: easeOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: 26 },
      { t: s(5.2), v: -22, ease: easeInOutCubic },
      { t: dur, v: -32, ease: easeOutCubic },
    ]),
    panY: sampleTrack(t, [
      { t: 0, v: -12 },
      { t: dur, v: 8, ease: easeInOutCubic },
    ]),
    rollDeg: 0,
    focusDepth: 1.0,
  };

  // Choreographed physical lever-pull action: brace -> anticipation dip -> heavy pull -> follow-through hold
  const pullProgress = sampleTrack(t, [
    { t: 0, v: 0.08 },
    { t: s(1.4), v: 0.0, ease: easeInOutCubic }, // Anticipation brace upward
    { t: s(4.2), v: 1.0, ease: easeAnticipateOut }, // Heavy grounded pull downward
    { t: s(5.3), v: 0.92, ease: easeOutBackSoft }, // Mechanical settle
    { t: dur, v: 0.94, ease: easeOutCubic },
  ]);

  // Mechanical lever pivot at (1142, 748), arm length 285px
  const leverAngleDeg = -32 + pullProgress * 46; // pivots from -32deg (high/forward) to +14deg (engaged)
  const leverRad = ((leverAngleDeg - 90) * Math.PI) / 180;
  const gripX = 1142 + Math.cos(leverRad) * 246;
  const gripY = 748 + Math.sin(leverRad) * 246;

  const dustPuff = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: s(3.5), v: 0 },
    { t: s(4.3), v: 1.0, ease: easeOutCubic },
    { t: s(6.2), v: 0, ease: easeInOutCubic },
    { t: dur, v: 0 },
  ]);

  const blink = sampleNaturalBlink(t, [s(1.9), s(5.1)]);
  const breath = organicBreath(t);
  const wheelDeg = t * 26;
  const lanternPulse = 0.9 + Math.sin(t * 5.8) * 0.06;

  return (
    <AbsoluteFill style={{ backgroundColor: "#140E0A", overflow: "hidden" }}>
      {/* Plane 1: Tall Arched Mill Windows & Back Timber Interior */}
      <ParallaxPlane camera={camera} depth={0.48} blurPx={1.2} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s3" />
          <defs>
            <linearGradient id="s3Wall" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#3B2E24" />
              <stop offset="55%" stopColor="#231A14" />
              <stop offset="100%" stopColor="#120C09" />
            </linearGradient>
            <linearGradient id="s3SkyOut" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#5D7888" />
              <stop offset="55%" stopColor="#E6BE7C" />
              <stop offset="100%" stopColor="#FFF0C6" />
            </linearGradient>
          </defs>
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#s3Wall)" />
          {/* Two tall sunlit arched factory windows on left */}
          {[140, 520].map((wx, i) => (
            <g key={i}>
              <path
                d={`M ${wx} 740 L ${wx} 260 A 140 140 0 0 1 ${wx + 280} 260 L ${wx + 280} 740 Z`}
                fill="url(#s3SkyOut)"
              />
              <path
                d={`M ${wx} 740 L ${wx} 260 A 140 140 0 0 1 ${wx + 280} 260 L ${wx + 280} 740 Z`}
                fill="none"
                stroke="#221710"
                strokeWidth="14"
              />
              <line x1={wx + 94} y1="125" x2={wx + 94} y2="740" stroke="#221710" strokeWidth="7" />
              <line x1={wx + 188} y1="125" x2={wx + 188} y2="740" stroke="#221710" strokeWidth="7" />
              {[330, 470, 610].map((wy) => (
                <line key={wy} x1={wx} y1={wy} x2={wx + 280} y2={wy} stroke="#221710" strokeWidth="7" />
              ))}
            </g>
          ))}
          {/* Heavy structural cathedral timber columns & rafters */}
          <rect x="945" y="-40" width="96" height="1140" fill="#2A1D13" />
          <rect x="945" y="-40" width="96" height="1140" fill="url(#s3_woodGrain)" />
          <rect x="1585" y="-40" width="110" height="1140" fill="#1F150E" />
          <rect x="-120" y="160" width="2160" height="58" fill="#22170F" />
          {/* Turning background waterwheel drive pulley */}
          <g transform={`translate(460, 610) rotate(${wheelDeg.toFixed(1)})`} opacity="0.68">
            <circle cx="0" cy="0" r="145" fill="none" stroke="#3F342C" strokeWidth="20" />
            {[0, 45, 90, 135].map((a) => (
              <line key={a} x1="-138" y1="0" x2="138" y2="0" stroke="#3B3129" strokeWidth="12" transform={`rotate(${a})`} />
            ))}
          </g>
        </svg>
      </ParallaxPlane>

      {/* Plane 2 (Hero Depth 1.0): IK Mill Worker + Interactive Heavy Oak-and-Iron Pulp Press */}
      <ParallaxPlane camera={camera} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s3h" />
          <defs>
            <radialGradient id="s3DustMist" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFF0CE" stopOpacity="0.66" />
              <stop offset="55%" stopColor="#E5C896" stopOpacity="0.24" />
              <stop offset="100%" stopColor="#E5C896" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="s3Lantern" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFD076" stopOpacity={0.65 * lanternPulse} />
              <stop offset="55%" stopColor="#DF832E" stopOpacity={0.2 * lanternPulse} />
              <stop offset="100%" stopColor="#DF832E" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Heavy Oak Press Lever Bar (drawn right behind front hand & in front of back hand via order) */}
          <g transform={`translate(1142, 748) rotate(${leverAngleDeg.toFixed(2)})`}>
            <rect x="-11" y="-225" width="22" height="235" rx="6" fill="#463E38" stroke="#181310" strokeWidth="3" />
            {/* Turned Ash-Wood Handle Grip */}
            <rect x="-15" y="-290" width="30" height="92" rx="12" fill="#9E6F42" stroke="#22140B" strokeWidth="3" />
            <line x1="-6" y1="-282" x2="-6" y2="-206" stroke="#F0C990" strokeWidth="4" opacity="0.55" />
          </g>

          {/* Upgraded Anatomical IK Mill Worker (both hands locked seamlessly onto gripX, gripY!) */}
          <MillWorkerMediumArt
            prefix="s3h"
            pose={{
              pullProgress,
              headTurn: sampleTrack(t, [
                { t: 0, v: 0.25 },
                { t: s(4.4), v: 0.48, ease: easeInOutCubic },
                { t: dur, v: 0.36, ease: easeOutCubic },
              ]),
              headTiltDeg: sampleTrack(t, [
                { t: 0, v: -3 },
                { t: s(3.9), v: 6, ease: easeInOutCubic },
                { t: dur, v: 3.5, ease: easeOutCubic },
              ]),
              eyeOpenness: blink * 0.9,
              breath,
              gripX,
              gripY,
            }}
          />

          {/* Sturdy Heavy Timber Workbench & Press Mechanism */}
          <polygon points="975,745 1940,745 1980,850 930,850" fill="#5D3E24" stroke="#18100A" strokeWidth="4" />
          <polygon points="975,745 1940,745 1980,850 930,850" fill="url(#s3h_woodGrain)" />
          <rect x="930" y="850" width="1050" height="240" fill="#2A1B11" />

          {/* Stacked Wet Fibrous Wood-Pulp Sheets */}
          <g transform="translate(1225, 720)">
            {[18, 11, 4, -3].map((dy, idx) => (
              <path
                key={idx}
                d={`M 0 ${46 + dy} L 285 ${42 + dy} L 308 ${78 + dy} L -16 ${82 + dy} Z`}
                fill={idx === 3 ? "#E7DCC4" : "#C6B89C"}
                stroke="#5A4B38"
                strokeWidth="2"
              />
            ))}
          </g>

          {/* Cast-Iron Press Mount & Descending Oak Compression Plate */}
          <path d="M 1106 770 L 1184 770 L 1176 708 L 1114 708 Z" fill="#3B3530" stroke="#15110E" strokeWidth="3" />
          <circle cx="1142" cy="748" r="14" fill="#B58E52" stroke="#181310" strokeWidth="2.5" />
          <rect x="1352" y="595" width="16" height="165" fill="#463F3A" />
          <rect
            x="1265"
            y={(676 + pullProgress * 32).toFixed(1)}
            width="190"
            height="28"
            rx="4"
            fill="#7A5433"
            stroke="#1C110A"
            strokeWidth="3"
          />

          {/* Soft Radial Mist/Dust Puff Released Under Compression */}
          {dustPuff > 0.01 && (
            <g opacity={(dustPuff * 0.78).toFixed(3)}>
              <ellipse cx={1255 - dustPuff * 40} cy={716 - dustPuff * 24} rx={42 + dustPuff * 38} ry={24 + dustPuff * 22} fill="url(#s3DustMist)" />
              <ellipse cx={1460 + dustPuff * 40} cy={712 - dustPuff * 28} rx={42 + dustPuff * 38} ry={24 + dustPuff * 22} fill="url(#s3DustMist)" />
            </g>
          )}

          {/* Warm Flickering Brass Oil Lantern on Workbench */}
          <g transform="translate(1690, 620)">
            <circle cx="0" cy="60" r={190 * lanternPulse} fill="url(#s3Lantern)" />
            <path d="M -34 134 L 34 134 L 24 104 L -24 104 Z" fill="#9A7036" />
            <path d="M -22 104 C -30 74, -28 38, -18 20 L 18 20 C 28 38, 30 74, 22 104 Z" fill="#FFE096" fillOpacity="0.7" />
            <ellipse cx="0" cy="66" rx={9 * lanternPulse} ry={18 * lanternPulse} fill="#FFF7DA" />
            <path d="M -28 20 L 28 20 L 15 2 L -15 2 Z" fill="#7D5828" />
          </g>
        </svg>
      </ParallaxPlane>

      {/* Plane 3: Volumetric Sunbeams & Drifting Backlit Sawdust Motes */}
      <ParallaxPlane camera={camera} depth={1.26} zIndex={3}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s3Ray" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FFE9B0" stopOpacity="0.32" />
              <stop offset="55%" stopColor="#EEB968" stopOpacity="0.12" />
              <stop offset="100%" stopColor="#EEB968" stopOpacity="0" />
            </linearGradient>
          </defs>
          <polygon points="160,160 440,180 1440,1080 760,1080" fill="url(#s3Ray)" />
          <polygon points="530,170 810,190 1840,1080 1160,1080" fill="url(#s3Ray)" opacity="0.82" />
          {Array.from({ length: 30 }, (_, i) => {
            const x = ((i * 173 + t * (16 + (i % 4) * 5)) % 1840) + 40;
            const y = ((i * 97 + t * (5 + (i % 3) * 3)) % 920) + 80;
            return (
              <circle
                key={i}
                cx={x.toFixed(1)}
                cy={y.toFixed(1)}
                r={(1.8 + (i % 3) * 1.4).toFixed(1)}
                fill="#FFEAC0"
                opacity={(0.28 + 0.4 * Math.abs(Math.sin(t * 1.4 + i))).toFixed(2)}
              />
            );
          })}
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay frame={frame} recreationLabel={recreationLabel} paletteMode="mill_1865" />
    </AbsoluteFill>
  );
};

/**
 * SHOT 4 — INTIMATE CHARACTER CLOSE-UP (Rembrandt-Lit 1865 Mill Worker Reflection).
 * Shallow bokeh background, warm golden window key light vs cool Nordic slate fill,
 * expressive eyes leading a slow head lift, natural slow blink, quiet curiosity beat.
 */
export const Shot04CloseupMillWorker: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const s = (v: number) => (v / 6.5) * dur;

  // Intimate subtle cinematic breath-drift (NO aggressive zoom)
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.0 },
      { t: dur, v: 1.045, ease: easeOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -12 },
      { t: dur, v: 14, ease: easeInOutCubic },
    ]),
    panY: sampleTrack(t, [
      { t: 0, v: 10 },
      { t: dur, v: -8, ease: easeInOutCubic },
    ]),
    rollDeg: Math.sin(t * 0.5) * 0.14,
    focusDepth: 1.0,
  };

  const blink = sampleNaturalBlink(t, [s(1.6), s(4.5)]);
  const breath = organicBreath(t);

  // Expressive emotional arc: quiet focus down -> eyes lift toward bright window -> calm wonder
  const gazeX = sampleTrack(t, [
    { t: 0, v: 0.32 },
    { t: s(1.4), v: 0.28, ease: easeInOutCubic },
    { t: s(2.4), v: -0.45, ease: easeOutCubic }, // Eyes lead head toward window light
    { t: dur, v: -0.32, ease: easeInOutCubic },
  ]);

  const gazeY = sampleTrack(t, [
    { t: 0, v: 0.52 },
    { t: s(1.5), v: 0.45, ease: easeInOutCubic },
    { t: s(2.8), v: -0.14, ease: easeInOutCubic },
    { t: dur, v: -0.08, ease: easeOutCubic },
  ]);

  const headTurn = sampleTrack(t, [
    { t: 0, v: 0.24 },
    { t: s(1.8), v: 0.2, ease: easeInOutCubic },
    { t: s(3.8), v: -0.22, ease: easeOutBackSoft },
    { t: dur, v: -0.16, ease: easeOutCubic },
  ]);

  const headTiltDeg = sampleTrack(t, [
    { t: 0, v: 3.2 },
    { t: s(2.0), v: 2.2, ease: easeInOutCubic },
    { t: s(4.2), v: -2.6, ease: easeInOutCubic },
    { t: dur, v: -1.8, ease: easeOutCubic },
  ]);

  const browLift = sampleTrack(t, [
    { t: 0, v: -0.32 },
    { t: s(2.2), v: -0.18, ease: easeInOutCubic },
    { t: s(4.1), v: 0.44, ease: easeOutBackSoft }, // Soft quiet wonder
    { t: dur, v: 0.36, ease: easeOutCubic },
  ]);

  const mouthWarmth = sampleTrack(t, [
    { t: 0, v: -0.1 },
    { t: s(2.8), v: 0.04, ease: easeInOutCubic },
    { t: s(4.8), v: 0.28, ease: easeInOutCubic },
    { t: dur, v: 0.24, ease: easeOutCubic },
  ]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#120D0A", overflow: "hidden" }}>
      {/* Shallow Depth-of-Field Bokeh Mill Background */}
      <ParallaxPlane camera={camera} depth={0.32} blurPx={9} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s4Bg" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#6B4C2B" />
              <stop offset="48%" stopColor="#2A201A" />
              <stop offset="100%" stopColor="#11151B" />
            </linearGradient>
          </defs>
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#s4Bg)" />
          {/* Softly blurred glowing arched mill windows on left */}
          <path d="M 80 860 L 80 260 A 180 180 0 0 1 440 260 L 440 860 Z" fill="#F2C87E" opacity="0.65" />
          <path d="M 520 820 L 520 290 A 150 150 0 0 1 820 290 L 820 820 Z" fill="#DCA961" opacity="0.34" />
        </svg>
      </ParallaxPlane>

      {/* Hero Close-Up Rembrandt Portrait */}
      <ParallaxPlane camera={camera} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s4" />
          <MillWorkerCloseUpArt
            prefix="s4"
            expr={{
              browLift,
              gazeX,
              gazeY,
              eyeOpenness: blink,
              mouthWarmth,
              headTiltDeg,
              headTurn,
              breath,
              warmLight: 0.95,
            }}
          />
        </svg>
      </ParallaxPlane>

      {/* Soft Foreground Golden Bokeh Dust Orbs & Warm Key-Light Beam */}
      <ParallaxPlane camera={camera} depth={1.45} blurPx={2.4} zIndex={3}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s4Beam" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FFE8B0" stopOpacity="0.28" />
              <stop offset="60%" stopColor="#F0B968" stopOpacity="0.08" />
              <stop offset="100%" stopColor="#F0B968" stopOpacity="0" />
            </linearGradient>
          </defs>
          <polygon points="0,0 760,0 1420,1080 340,1080" fill="url(#s4Beam)" />
          {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => {
            const x = ((i * 210 + t * (18 + (i % 3) * 8)) % 1880) + 20;
            const y = ((i * 115 + t * (6 + (i % 4) * 3)) % 920) + 80;
            return (
              <circle
                key={i}
                cx={x.toFixed(1)}
                cy={y.toFixed(1)}
                r={(4 + (i % 4) * 4.5).toFixed(1)}
                fill="#FFE5A8"
                opacity={(0.14 + (i % 3) * 0.09).toFixed(2)}
              />
            );
          })}
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay frame={frame} recreationLabel={recreationLabel} paletteMode="mill_1865" />
    </AbsoluteFill>
  );
};

/**
 * SHOT 5 — TACTILE OBJECT CLOSE-UP (Late-1990s Mobile Phone Prototype & Circuit Workbench).
 * Sweeping macro camera angle across a dark Nordic R&D workbench: realistic articulated human
 * fingers placing & tilting a generic matte-charcoal keypad handset beside an etched green PCB,
 * brass calipers, warm tungsten pool of light, and live glowing oscilloscope trace in shallow bokeh.
 */
export const Shot05ObjectCloseupHandsetLab: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const s = (v: number) => (v / 7.5) * dur;

  // Purposeful sweeping tabletop arc across PCB -> Handset Prototype
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.08 },
      { t: dur, v: 1.02, ease: easeOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -75 },
      { t: dur, v: 42, ease: easeInOutCubic },
    ]),
    panY: sampleTrack(t, [
      { t: 0, v: 26 },
      { t: dur, v: -16, ease: easeInOutCubic },
    ]),
    rollDeg: sampleTrack(t, [
      { t: 0, v: 1.8 },
      { t: dur, v: -0.6, ease: easeInOutCubic },
    ]),
    focusDepth: 1.0,
  };

  // Engineer's hand enters smoothly to inspect & set down the handset prototype
  const handOffsetX = sampleTrack(t, [
    { t: 0, v: 340 },
    { t: s(1.8), v: 0, ease: easeOutCubic },
    { t: s(4.8), v: -18, ease: easeInOutCubic },
    { t: s(6.5), v: 165, ease: easeInOutQuint },
    { t: dur, v: 210, ease: easeOutCubic },
  ]);
  const handOffsetY = sampleTrack(t, [
    { t: 0, v: -180 },
    { t: s(1.8), v: 0, ease: easeOutCubic },
    { t: s(4.8), v: 8, ease: easeInOutCubic },
    { t: s(6.5), v: -90, ease: easeInOutQuint },
    { t: dur, v: -115, ease: easeOutCubic },
  ]);
  const phoneTilt = sampleTrack(t, [
    { t: 0, v: -16 },
    { t: s(2.4), v: -10, ease: easeInOutCubic },
    { t: s(4.6), v: -14, ease: easeInOutCubic },
    { t: dur, v: -14 },
  ]);

  // LCD screen illuminates smoothly when engineer tests it
  const lcdPower = sampleTrack(t, [
    { t: 0, v: 0.25 },
    { t: s(2.1), v: 0.25 },
    { t: s(2.6), v: 1.0, ease: easeOutCubic },
    { t: dur, v: 0.96 },
  ]);

  const eraOpacity = sampleTrack(t, [
    { t: 0, v: 0 },
    { t: s(0.9), v: 0 },
    { t: s(1.7), v: 0.96, ease: easeOutCubic },
    { t: dur - 0.9, v: 0.96 },
    { t: dur, v: 0, ease: easeInOutCubic },
  ]);

  // Live animated oscilloscope wave path in shallow background bokeh
  const oscPoints = Array.from({ length: 42 }, (_, i) => {
    const x = 1320 + i * 11;
    const y = 210 + Math.sin(i * 0.42 - t * 6.5) * 28 * Math.sin(i * 0.08 + 0.4);
    return `${x},${y.toFixed(1)}`;
  }).join(" ");

  return (
    <AbsoluteFill style={{ backgroundColor: "#0A0E14", overflow: "hidden" }}>
      {/* Shallow Bokeh Background: Dark R&D Lab Bench Wall & Glowing Green Oscilloscope */}
      <ParallaxPlane camera={camera} depth={0.35} blurPx={5} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <rect x="-200" y="-120" width="2320" height="1320" fill="#101720" />
          {/* Oscilloscope CRT bezel */}
          <rect x="1280" y="95" width="520" height="240" rx="18" fill="#1C252E" stroke="#0B1016" strokeWidth="6" />
          <rect x="1310" y="122" width="460" height="186" rx="10" fill="#0F211B" />
          <polyline points={oscPoints} fill="none" stroke="#62E8A8" strokeWidth="4.5" opacity="0.88" />
          {/* Warm tungsten overhead task lamp glow */}
          <ellipse cx="960" cy="220" rx="520" ry="260" fill="#FFCA7A" opacity="0.14" />
        </svg>
      </ParallaxPlane>

      {/* Hero Macro Workbench Plane: ESD Grid, Etched Green PCB, Drafting Calipers & Handset Prototype */}
      <ParallaxPlane camera={camera} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s5" />
          <defs>
            <radialGradient id="s5LampPool" cx="50%" cy="54%" r="54%">
              <stop offset="0%" stopColor="#FFE1A3" stopOpacity="0.34" />
              <stop offset="48%" stopColor="#86B4D4" stopOpacity="0.08" />
              <stop offset="100%" stopColor="#090D12" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="s5Body" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#4A5563" />
              <stop offset="45%" stopColor="#262D36" />
              <stop offset="100%" stopColor="#12161C" />
            </linearGradient>
          </defs>

          {/* Angled Dark Slate ESD Workbench Surface */}
          <polygon points="-240,340 2160,340 2160,1200 -240,1200" fill="#161E27" />
          {/* Subtle technical drafting grid lines */}
          <g stroke="#39536A" strokeWidth="1.5" opacity="0.24">
            {[420, 520, 620, 720, 820, 920].map((y) => (
              <line key={y} x1="-200" y1={y} x2="2120" y2={y} />
            ))}
            {[120, 340, 560, 780, 1000, 1220, 1440, 1660, 1880].map((x) => (
              <line key={x} x1={x} y1="340" x2={x - 160} y2="1120" />
            ))}
          </g>

          {/* Warm Tungsten Lamp Pool Across Workbench */}
          <ellipse cx="960" cy="670" rx="760" ry="380" fill="url(#s5LampPool)" />

          {/* Etched Forest-Green Circuit Board (Left Macro Prop) */}
          <g transform="translate(270, 535) rotate(-8)">
            <rect x="0" y="0" width="380" height="255" rx="10" fill="#194B38" stroke="#0C261C" strokeWidth="5" />
            {/* Gold/Copper PCB traces */}
            <g stroke="#CFA358" strokeWidth="3.5" fill="none" opacity="0.72">
              <path d="M 30 45 L 110 45 L 140 85 L 250 85" />
              <path d="M 30 75 L 95 75 L 125 115 L 250 115" />
              <path d="M 190 190 L 330 190 L 350 155" />
              <path d="M 45 210 L 140 210 L 175 160" />
            </g>
            {/* Silicon IC Microcontroller Chip */}
            <rect x="145" y="92" width="88" height="88" rx="4" fill="#181B20" stroke="#4D545E" strokeWidth="2.5" />
            {[0, 1, 2, 3, 4, 5].map((pin) => (
              <g key={pin} fill="#D9B773">
                <rect x={152 + pin * 13} y="82" width="6" height="10" />
                <rect x={152 + pin * 13} y="180" width="6" height="10" />
              </g>
            ))}
            {/* Copper solder pads */}
            {[45, 75, 110, 150, 210].map((py) => (
              <circle key={py} cx="32" cy={py} r="5.5" fill="#E3BC74" />
            ))}
          </g>

          {/* Precision Brushed-Steel Drafting Calipers (Right Macro Prop) */}
          <g transform="translate(1285, 680) rotate(14)">
            <rect x="0" y="0" width="460" height="28" rx="4" fill="#92A1B0" stroke="#242B33" strokeWidth="3" />
            <path d="M 40 28 L 40 120 L 76 92 L 76 28 Z" fill="#A8B6C4" stroke="#242B33" strokeWidth="3" />
            <path d="M 162 28 L 162 120 L 196 92 L 196 28 Z" fill="#8292A2" stroke="#242B33" strokeWidth="3" />
            <rect x="146" y="-8" width="94" height="44" rx="4" fill="#637282" stroke="#242B33" strokeWidth="3" />
          </g>

          {/* === HERO OBJECT: GENERIC LATE-1990s KEYPAD MOBILE HANDSET PROTOTYPE (Zero Logos) === */}
          <g transform={`translate(935, 650) rotate(${phoneTilt.toFixed(2)})`}>
            {/* Soft Cast Drop Shadow on ESD Mat */}
            <rect x="-112" y="-235" width="248" height="515" rx="56" fill="#06090D" opacity="0.65" filter="url(#s5_softBokeh)" />
            {/* Sculpted Matte-Charcoal Shell */}
            <rect x="-126" y="-258" width="252" height="516" rx="58" fill="url(#s5Body)" stroke="#0C1016" strokeWidth="5" />
            {/* Metallic Silver Bezel Accent */}
            <rect x="-110" y="-242" width="220" height="484" rx="48" fill="none" stroke="#9EB2C4" strokeWidth="3" opacity="0.45" />
            {/* Earpiece Speaker Grille */}
            <rect x="-36" y="-218" width="72" height="10" rx="5" fill="#0F1318" />

            {/* Backlit Sage-Green Monochrome LCD Display */}
            <rect
              x="-88"
              y="-180"
              width="176"
              height="148"
              rx="14"
              fill={lcdPower > 0.5 ? "#95BA87" : "#445443"}
              stroke="#141C16"
              strokeWidth="5"
            />
            {/* Warm LCD Glow Halo when powered on */}
            {lcdPower > 0.3 && (
              <rect
                x="-88"
                y="-180"
                width="176"
                height="148"
                rx="14"
                fill="#B8E8A5"
                opacity={(lcdPower * 0.25).toFixed(2)}
                filter="url(#s5_warmBloom)"
              />
            )}
            {/* Minimalist Signal Bars & Battery Indicator (Generic UI, Zero Trademarks) */}
            <g opacity={lcdPower.toFixed(2)} fill="#1D2E1A">
              <rect x="-70" y="-142" width="8" height="14" />
              <rect x="-58" y="-150" width="8" height="22" />
              <rect x="-46" y="-158" width="8" height="30" />
              <rect x="-34" y="-166" width="8" height="38" />
              <rect x="40" y="-162" width="28" height="14" rx="2" fill="none" stroke="#1D2E1A" strokeWidth="3" />
              <rect x="44" y="-158" width="18" height="6" />
              {/* Pixelated Signal Wave Icon */}
              <path d="M -52 -92 Q 0 -114 52 -92" fill="none" stroke="#1D2E1A" strokeWidth="4" />
              <path d="M -32 -76 Q 0 -90 32 -76" fill="none" stroke="#1D2E1A" strokeWidth="4" />
              <circle cx="0" cy="-62" r="5" />
            </g>

            {/* Navigation Pill & 12 Sculpted Tactile Keypad Keys */}
            <rect x="-42" y="-14" width="84" height="26" rx="13" fill="#4C5868" stroke="#141920" strokeWidth="3" />
            {[0, 1, 2, 3].map((r) =>
              [0, 1, 2].map((c) => (
                <g key={`${r}_${c}`}>
                  <rect
                    x={-84 + c * 60}
                    y={32 + r * 48}
                    width="48"
                    height="32"
                    rx="10"
                    fill="#394350"
                    stroke="#12171E"
                    strokeWidth="2.8"
                  />
                  {/* Specular highlight edge on each rubberized key */}
                  <line
                    x1={-76 + c * 60}
                    y1={36 + r * 48}
                    x2={-44 + c * 60}
                    y2={36 + r * 48}
                    stroke="#A6BACB"
                    strokeWidth="2"
                    opacity="0.38"
                  />
                </g>
              ))
            )}
          </g>

          {/* === REALISTIC ARTICULATED 5-FINGER ENGINEER HAND ENTERING FRAME TO TEST HANDSET === */}
          <g transform={`translate(${(1055 + handOffsetX).toFixed(1)}, ${(590 + handOffsetY).toFixed(1)})`}>
            {/* Soft Cast Hand Shadow on Workbench & Phone */}
            <ellipse cx="45" cy="78" rx="135" ry="52" fill="#06090D" opacity="0.45" filter="url(#s5_softBokeh)" />
            {/* Forearm & Textured Slate Knit Sweater Cuff */}
            <path d="M 162 -76 L 510 -248 L 580 -104 L 222 64 Z" fill="#2A4054" />
            <path d="M 162 -76 L 510 -248 L 580 -104 L 222 64 Z" fill="url(#s5_woolWeave)" />
            <path d="M 155 -80 L 198 -98 L 245 48 L 202 66 Z" fill="#3B556C" stroke="#182633" strokeWidth="2.5" />
            {/* Wrist & Sculpted Dorsal Palm with Warm Lamp Highlight */}
            <path
              d="M 178 -62 C 115 -56, 56 -32, 16 -2 C -8 18, -10 56, 22 76 C 64 98, 134 86, 198 52 Z"
              fill="#DFB18D"
            />
            <path d="M 150 -44 C 102 -36, 56 -16, 26 8" fill="none" stroke="#F7D3B0" strokeWidth="7" strokeLinecap="round" opacity="0.42" />
            {/* Extended Articulated Index Finger Pressing Navigation Key */}
            <path
              d="M 38 -12 C -14 -28, -68 -24, -100 -10 C -114 -2, -110 20, -88 24 C -46 32, 4 24, 48 16 Z"
              fill="#EBC09B"
              stroke="#7A523B"
              strokeWidth="1.8"
            />
            <line x1="-54" y1="-12" x2="-48" y2="14" stroke="#A67456" strokeWidth="1.8" opacity="0.55" />
            <ellipse cx="-95" cy="5" rx="10" ry="6.5" fill="#F6DCC4" opacity="0.78" />
            {/* Curled Middle Finger */}
            <path
              d="M 36 22 C -8 24, -46 34, -64 48 C -72 56, -58 72, -36 70 C 4 66, 38 56, 68 48 Z"
              fill="#D8A782"
              stroke="#744D38"
              strokeWidth="1.6"
            />
            {/* Curled Ring & Pinky Fingers Adding Natural Anatomical Depth */}
            <path
              d="M 46 48 C 12 52, -22 62, -34 74 C -40 82, -26 94, -4 92 C 28 88, 56 76, 84 68 Z"
              fill="#C79470"
              stroke="#684330"
              strokeWidth="1.5"
            />
            {/* Supporting Thumb Underneath */}
            <path
              d="M 68 68 C 46 82, 22 98, 34 112 C 48 124, 90 108, 134 82 Z"
              fill="#B88462"
              stroke="#5E3C2B"
              strokeWidth="1.5"
            />
          </g>

          {/* Subtle Business Visual Intelligence Evolution Strip (1865 -> 1967 -> 1990s) */}
          <g transform="translate(88, 128)" opacity={eraOpacity.toFixed(3)}>
            <rect x="0" y="0" width="540" height="66" rx="8" fill="rgba(12, 18, 26, 0.78)" stroke="rgba(122, 196, 230, 0.35)" strokeWidth="1.5" />
            <line x1="58" y1="33" x2="482" y2="33" stroke="#3D5970" strokeWidth="3" />
            <line x1="58" y1="33" x2={58 + 424 * Math.min(1, t / 2.6)} y2="33" stroke="#7AC4E6" strokeWidth="3.5" />
            {[
              { x: 58, yr: "1865", lbl: "Pulp Mill", active: true },
              { x: 268, yr: "1967", lbl: "Nokia Corp.", active: t > 0.9 },
              { x: 482, yr: "1990s", lbl: "Mobile Boom", active: t > 1.8 },
            ].map((node) => (
              <g key={node.yr}>
                <circle cx={node.x} cy="33" r="8" fill={node.active ? "#E5B463" : "#253445"} stroke="#F4ECE0" strokeWidth="2" />
                <text x={node.x} y="19" textAnchor="middle" fill="#F0C77B" fontSize="14" fontWeight="700" fontFamily="Georgia, serif">{node.yr}</text>
                <text x={node.x} y="56" textAnchor="middle" fill="#CFDCE8" fontSize="13" fontFamily="'Segoe UI', sans-serif">{node.lbl}</text>
              </g>
            ))}
          </g>
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={recreationLabel}
        paletteMode="lab_1990s"
        eraBadge={{ year: "1990s–2000s", subtitle: "Global Mobile Phone Era", opacity: eraOpacity }}
      />
    </AbsoluteFill>
  );
};

/**
 * SHOT 6 — MEDIUM-CLOSE CHARACTER & CLOSING SUSPENSE (Episode-Specific Mobile Phone Engineer).
 * Cool slate-blue R&D lab lighting contrasting warm tungsten desk glow; engineer studies the
 * handset prototype, then lifts his gaze toward an abstract shifting horizon of future change.
 */
export const Shot06MediumMobileEngineerSuspense: React.FC<ShotProps> = ({ recreationLabel }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const s = (v: number) => (v / 8.0) * dur;

  // Purposeful lateral camera truck-right opening up negative space & strategic suspense
  const camera: CameraState = {
    zoom: sampleTrack(t, [
      { t: 0, v: 1.02 },
      { t: dur, v: 1.07, ease: easeInOutCubic },
    ]),
    panX: sampleTrack(t, [
      { t: 0, v: -28 },
      { t: dur, v: 44, ease: easeInOutCubic },
    ]),
    panY: sampleTrack(t, [
      { t: 0, v: 8 },
      { t: dur, v: -10, ease: easeInOutCubic },
    ]),
    rollDeg: 0,
    focusDepth: 1.0,
  };

  const blink = sampleNaturalBlink(t, [s(1.8), s(4.9)]);
  const breath = organicBreath(t);

  // Acting arc: examines handset intently -> pauses -> lifts gaze calmly toward emerging future
  const gazeX = sampleTrack(t, [
    { t: 0, v: 0.45 },
    { t: s(2.4), v: 0.42, ease: easeInOutCubic },
    { t: s(3.8), v: -0.35, ease: easeOutCubic },
    { t: dur, v: -0.28, ease: easeInOutCubic },
  ]);
  const gazeY = sampleTrack(t, [
    { t: 0, v: 0.58 },
    { t: s(2.5), v: 0.5, ease: easeInOutCubic },
    { t: s(4.1), v: -0.1, ease: easeInOutCubic },
    { t: dur, v: -0.05, ease: easeOutCubic },
  ]);
  const headTurn = sampleTrack(t, [
    { t: 0, v: 0.25 },
    { t: s(2.7), v: 0.2, ease: easeInOutCubic },
    { t: s(4.8), v: -0.18, ease: easeOutBackSoft },
    { t: dur, v: -0.14, ease: easeOutCubic },
  ]);
  const headTiltDeg = sampleTrack(t, [
    { t: 0, v: 4.0 },
    { t: s(2.8), v: 3.0, ease: easeInOutCubic },
    { t: s(5.0), v: -1.8, ease: easeInOutCubic },
    { t: dur, v: -1.2, ease: easeOutCubic },
  ]);
  const handLiftY = sampleTrack(t, [
    { t: 0, v: 18 },
    { t: s(2.6), v: -14, ease: easeInOutCubic },
    { t: s(5.4), v: 6, ease: easeInOutCubic },
    { t: dur, v: 10, ease: easeOutCubic },
  ]);
  const handTiltDeg = sampleTrack(t, [
    { t: 0, v: 4 },
    { t: s(2.8), v: -8, ease: easeInOutCubic },
    { t: dur, v: -3, ease: easeOutCubic },
  ]);
  const fadeOpacity = sampleTrack(t, [
    { t: 0, v: 1 },
    { t: Math.max(0.5, dur - 0.85), v: 1 },
    { t: dur, v: 0, ease: easeInOutCubic },
  ]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#080D14", overflow: "hidden" }}>
      {/* Shallow Bokeh Nordic Glass R&D Lab & Subtle Shifting Ecosystem Light Grid */}
      <ParallaxPlane camera={camera} depth={0.35} blurPx={5.5} zIndex={1}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <defs>
            <linearGradient id="s6LabBg" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#14283D" />
              <stop offset="52%" stopColor="#0E1824" />
              <stop offset="100%" stopColor="#261C14" />
            </linearGradient>
            <radialGradient id="s6WarmLamp" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#F5BA68" stopOpacity="0.42" />
              <stop offset="52%" stopColor="#C9833C" stopOpacity="0.16" />
              <stop offset="100%" stopColor="#C9833C" stopOpacity="0" />
            </radialGradient>
          </defs>
          <rect x="-200" y="-120" width="2320" height="1320" fill="url(#s6LabBg)" />
          {/* Tall glass architectural mullions */}
          {[220, 560, 1460, 1740].map((gx) => (
            <rect key={gx} x={gx} y="-60" width="18" height="1200" fill="#080E16" opacity="0.65" />
          ))}
          {/* Subtle animated digital light nodes symbolizing the coming ecosystem shift (no brand logos) */}
          {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => {
            const x = 140 + i * 235 + Math.sin(t * 0.7 + i) * 18;
            const y = 260 + (i % 3) * 165;
            const pulse = 0.22 + 0.18 * Math.sin(t * 1.9 + i * 1.3);
            return (
              <g key={i} opacity={pulse.toFixed(2)}>
                <circle cx={x} cy={y} r="36" fill="#63B8E8" />
                <circle cx={x} cy={y} r="9" fill="#D4F0FF" />
              </g>
            );
          })}
          {/* Soft radial warm tungsten lamp glow on lower-right side */}
          <ellipse cx="1640" cy="840" rx="580" ry="420" fill="url(#s6WarmLamp)" />
        </svg>
      </ParallaxPlane>

      {/* Hero Episode-Specific Mobile Phone Engineer */}
      <ParallaxPlane camera={camera} depth={1.0} zIndex={2}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <PainterlySvgDefs prefix="s6" />
          <MobileEngineerMediumArt
            prefix="s6"
            pose={{
              gazeX,
              gazeY,
              eyeOpenness: blink,
              browLift: sampleTrack(t, [
                { t: 0, v: -0.15 },
                { t: s(4.5), v: 0.28, ease: easeInOutCubic },
                { t: dur, v: 0.2, ease: easeOutCubic },
              ]),
              headTurn,
              headTiltDeg,
              handLiftY,
              handTiltDeg,
              breath,
            }}
          />
        </svg>
      </ParallaxPlane>

      {/* Subtle Foreground Architectural Glass Pillar Depth Framing */}
      <ParallaxPlane camera={camera} depth={1.45} blurPx={4} zIndex={3}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <rect x="-120" y="-60" width="175" height="1200" fill="#070C12" opacity="0.88" />
          <line x1="56" y1="-40" x2="56" y2="1120" stroke="#76C0EA" strokeWidth="3" opacity="0.25" />
        </svg>
      </ParallaxPlane>

      <CinemaFinishingOverlay
        frame={frame}
        recreationLabel={recreationLabel}
        paletteMode="lab_1990s"
        fadeOpacity={fadeOpacity}
      />
    </AbsoluteFill>
  );
};
