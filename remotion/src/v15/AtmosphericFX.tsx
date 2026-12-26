import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

/**
 * Scene-Specific Environmental Animation, Dramatic Lighting & Atmospheric Motion (Engine A).
 * Adds genuine moving light beams, drifting morning haze, workshop dust motes, glowing
 * lathe cutting sparks, tungsten lamp warmth, metallic sheen sweeps, and subtle cinema vignette.
 * Zero presentation charts or text clutter.
 */
export const AtmosphericFX: React.FC<{
  fxMode: string;
  fps: number;
  durationInFrames: number;
}> = ({ fxMode, fps, durationInFrames }) => {
  const frame = useCurrentFrame();
  const sec = frame / Math.max(1, fps);
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));

  const isMorning = fxMode === "s01_morning_town";
  const isWorkshopDust = fxMode === "s02_workshop_craft" || fxMode === "s08_thriving_workshop";
  const isLampMood = fxMode === "s03_financial_pressure";
  const isSparks = fxMode === "s05_process_upgrade";
  const isMetalGlint = fxMode === "s06_product_inspection";
  const isGoldenRelief = fxMode === "s07_first_order" || fxMode === "s08_thriving_workshop";

  // Subtle warm tungsten flicker on financial pressure scene
  const lampPulse = isLampMood
    ? 0.24 + Math.sin(sec * 5.2) * 0.025 + Math.sin(sec * 11.7) * 0.012
    : 0;

  // Sweeping metallic specular glint on finished product inspection
  const glintX = isMetalGlint ? interpolate(progress, [0.1, 0.9], [-20, 120]) : -40;

  // Deterministic floating dust / mist motes
  const dustParticles = Array.from({ length: 18 }, (_, i) => {
    const seed = i * 37.3;
    const baseX = (seed * 19.1) % 100;
    const baseY = (seed * 11.7) % 100;
    const x = (baseX + sec * (1.2 + (i % 4) * 0.45)) % 104 - 2;
    const y = baseY + Math.sin(sec * 0.9 + i) * 3.2;
    const r = 1.6 + (i % 3) * 1.4;
    const op = 0.14 + ((Math.sin(sec * 1.6 + i * 1.3) + 1) * 0.16);
    return { x, y, r, op };
  });

  // Animated golden-orange cutting sparks for Scene 5 lathe upgrade
  const sparks = Array.from({ length: 22 }, (_, i) => {
    const cycle = ((sec * (1.7 + (i % 5) * 0.35) + i * 0.19) % 1.0);
    const originX = 48;
    const originY = 58;
    const angle = -2.5 + (i % 9) * 0.22;
    const speed = 22 + (i % 6) * 7;
    const sx = originX + Math.cos(angle) * speed * cycle;
    const sy = originY + Math.sin(angle) * speed * cycle + 24 * cycle * cycle;
    const op = cycle < 0.8 ? 1 - cycle : 0;
    return { sx, sy, op, len: 10 + (i % 4) * 6, angle: (angle * 180) / Math.PI + cycle * 28 };
  });

  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      {/* Warm Sunrise Volumetric Haze & Sunbeams (Scene 1 & Golden Relief Scenes 7-8) */}
      {(isMorning || isGoldenRelief) && (
        <AbsoluteFill
          style={{
            background: isMorning
              ? `linear-gradient(118deg, rgba(255,204,112,0.22) 0%, rgba(255,180,82,0.08) 38%, rgba(16,24,38,0.12) 100%)`
              : `radial-gradient(circle at ${55 + Math.sin(sec * 0.5) * 6}% 32%, rgba(255,206,115,0.28) 0%, rgba(255,172,72,0.08) 42%, transparent 74%)`,
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Drifting Morning Mist Ribbon (Scene 1) */}
      {isMorning && (
        <div
          style={{
            position: "absolute",
            left: `${-12 + progress * 14}%`,
            bottom: "6%",
            width: "130%",
            height: "36%",
            background:
              "radial-gradient(ellipse 65% 50% at 50% 60%, rgba(255,232,192,0.22) 0%, transparent 72%)",
          }}
        />
      )}

      {/* Intimate Tungsten Desk Lamp Glow vs Cool Evening Shadows (Scene 3) */}
      {isLampMood && (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 38% 58%, rgba(255,176,78,${lampPulse.toFixed(
              3
            )}) 0%, rgba(22,34,54,0.28) 65%, rgba(8,12,20,0.52) 100%)`,
          }}
        />
      )}

      {/* Illuminated Dust Motes & Atmospheric Air Particles */}
      {(isMorning || isWorkshopDust || isLampMood || isGoldenRelief) && (
        <svg
          width="1920"
          height="1080"
          viewBox="0 0 1920 1080"
          style={{ position: "absolute", inset: 0 }}
        >
          {dustParticles.map((p, idx) => (
            <circle
              key={idx}
              cx={(p.x / 100) * 1920}
              cy={(p.y / 100) * 1080}
              r={p.r}
              fill={isLampMood ? "#ffd494" : "#ffe6b8"}
              opacity={p.op}
            />
          ))}
        </svg>
      )}

      {/* Animated Glowing Orange Machining Sparks (Scene 5) */}
      {isSparks && (
        <>
          <AbsoluteFill
            style={{
              background: `radial-gradient(circle at 49% 59%, rgba(255,152,52,${(
                0.24 +
                Math.sin(sec * 16) * 0.06
              ).toFixed(3)}) 0%, transparent 45%)`,
              mixBlendMode: "screen",
            }}
          />
          <svg
            width="1920"
            height="1080"
            viewBox="0 0 1920 1080"
            style={{ position: "absolute", inset: 0 }}
          >
            {sparks.map((sp, idx) => (
              <line
                key={idx}
                x1={(sp.sx / 100) * 1920}
                y1={(sp.sy / 100) * 1080}
                x2={(sp.sx / 100) * 1920 + Math.cos((sp.angle * Math.PI) / 180) * sp.len * 2.4}
                y2={(sp.sy / 100) * 1080 + Math.sin((sp.angle * Math.PI) / 180) * sp.len * 2.4}
                stroke={idx % 2 === 0 ? "#ffd97d" : "#ff8c24"}
                strokeWidth={2.6}
                strokeLinecap="round"
                opacity={sp.op * 0.92}
              />
            ))}
          </svg>
        </>
      )}

      {/* Metallic Specular Glint Sweep (Scene 6 Product Inspection) */}
      {isMetalGlint && (
        <div
          style={{
            position: "absolute",
            top: "-15%",
            left: `${glintX}%`,
            width: "18%",
            height: "130%",
            transform: "rotate(22deg)",
            background:
              "linear-gradient(90deg, transparent 0%, rgba(255,244,214,0.24) 50%, transparent 100%)",
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Subtle Filmic Anamorphic Vignette (Zero Text Clutter) */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse 84% 82% at 50% 50%, transparent 58%, rgba(6,9,14,0.46) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
