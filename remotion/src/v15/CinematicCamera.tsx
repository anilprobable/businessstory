import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { V15ShotSpec } from "./types";

/**
 * Hardware-Friendly Multi-Plane 2.5D Cinematic Camera & Organic Character Motion (Engines A + B).
 *
 * Uses compositor-accelerated CSS translate3d/scale/rotate transforms (avoiding slow
 * per-frame CPU software blur filters on 1080p images) while delivering:
 * - Distinct camera angles & purposeful movements (pan, track, push-in, pull-out, tilt, parallax, focus)
 * - Natural eased human breathing & subtle articulated Engine B focal motion
 * - Foreground depth rim & subtle optical edge parallax
 */
export const CinematicLayeredShot: React.FC<{
  shot: V15ShotSpec;
  fps: number;
}> = ({ shot, fps }) => {
  const frame = useCurrentFrame();
  const total = Math.max(1, shot.durationInFrames);
  const t = Math.min(1, frame / total);
  const eased = Easing.inOut(Easing.cubic)(t);
  const preset = shot.cameraPreset;

  const scale = interpolate(eased, [0, 1], [preset.start_scale, preset.end_scale]);
  const tx = interpolate(eased, [0, 1], [preset.start_x_pct, preset.end_x_pct]);
  const ty = interpolate(eased, [0, 1], [preset.start_y_pct, preset.end_y_pct]);

  // Organic human breathing & gentle handheld documentary float (non-robotic multi-frequency sine)
  const sec = frame / Math.max(1, fps);
  const breathY = Math.sin(sec * 1.45) * 0.24 + Math.sin(sec * 0.72) * 0.14;
  const microRoll = Math.sin(sec * 0.65) * 0.18;

  // Articulated focal emphasis for Engine B character-interaction & prop-interaction shots
  const isEngineB = shot.animationProvider === "engine_b_rigged_2d";
  const gestureScale = isEngineB ? 1 + Math.sin(sec * 1.9) * 0.0085 : 1;
  const gestureX = isEngineB ? Math.sin(sec * 1.15) * 0.38 : 0;

  // Simulated rack-focus crispness pull via subtle contrast/opacity ramp on focus_transition
  const focusContrast = preset.focus_rack
    ? interpolate(frame, [0, Math.round(total * 0.18), total], [0.92, 1.03, 1.02], {
        extrapolateRight: "clamp",
      })
    : 1.02;

  const src = staticFile(shot.imageFile);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0c0f14", overflow: "hidden" }}>
      {/* Primary Semi-Realistic Illustrated Scene & Character Plate */}
      <AbsoluteFill
        style={{
          transform: `translate3d(${(tx + gestureX).toFixed(3)}%, ${(ty + breathY).toFixed(
            3
          )}%, 0) scale(${(scale * gestureScale).toFixed(4)}) rotate(${microRoll.toFixed(3)}deg)`,
          filter: `contrast(${focusContrast.toFixed(3)}) saturate(1.04)`,
          willChange: "transform",
        }}
      >
        <Img
          src={src}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      </AbsoluteFill>

      {/* Subtle Moving Foreground Atmospheric Depth Parallax Shadow Framing */}
      <AbsoluteFill
        style={{
          transform: `translate3d(${(tx * 1.65).toFixed(2)}%, ${(ty * 1.45).toFixed(2)}%, 0) scale(1.16)`,
          background:
            "radial-gradient(ellipse 76% 74% at 50% 48%, transparent 56%, rgba(8,11,16,0.34) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
