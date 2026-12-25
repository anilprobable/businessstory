import React from "react";

export interface CameraState {
  /** Zoom factor (1.0 = wide establishing, 1.24 = intimate medium-close) */
  zoom: number;
  /** Pan in canvas pixels (+x shifts camera right, moving world left) */
  panX: number;
  /** Vertical pan in canvas pixels (+y shifts camera down, moving world up) */
  panY: number;
  /** Subtle cinematic Dutch / breathing roll in degrees */
  rollDeg: number;
  /** Normalized focal plane depth (1.0 = hero midground plane) */
  focusDepth: number;
}

interface ParallaxPlaneProps {
  camera: CameraState;
  /** Depth parallax multiplier: 0.22 = distant exterior, 0.52 = back wall, 1.0 = hero, 1.48 = foreground */
  depth: number;
  /** Optional subtle depth-of-field blur in px for foreground/deep background planes */
  blurPx?: number;
  zIndex?: number;
  children: React.ReactNode;
}

/**
 * Reusable 2.5D multi-plane parallax layer.
 * Translates and scales proportionally to depth relative to the active camera focal plane,
 * creating genuine spatial parallax instead of flat 2D pan/zoom.
 */
export const ParallaxPlane: React.FC<ParallaxPlaneProps> = ({
  camera,
  depth,
  blurPx = 0,
  zIndex,
  children,
}) => {
  const depthScale = 1 + (camera.zoom - 1) * (0.42 + depth * 0.58);
  const tx = -camera.panX * depth;
  const ty = -camera.panY * depth;
  const roll = camera.rollDeg * (0.6 + depth * 0.4);

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        zIndex,
        transformOrigin: "54% 48%",
        transform: `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${depthScale.toFixed(4)}) rotate(${roll.toFixed(3)}deg)`,
        filter: blurPx > 0 ? `blur(${blurPx.toFixed(1)}px)` : undefined,
        willChange: "transform",
      }}
    >
      {children}
    </div>
  );
};
