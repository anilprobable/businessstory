/**
 * Reusable 2D cinematic animation easing & keyframe track helpers.
 * Supports anticipation, overshoot, smooth cubic/quint easing, organic breathing,
 * and non-repetitive naturalistic blinking.
 */

export type EasingFn = (t: number) => number;

export const clamp01 = (t: number): number => Math.max(0, Math.min(1, t));

export const easeInOutCubic: EasingFn = (t) => {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

export const easeOutCubic: EasingFn = (t) => 1 - Math.pow(1 - clamp01(t), 3);

export const easeInOutQuint: EasingFn = (t) => {
  const x = clamp01(t);
  return x < 0.5 ? 16 * x * x * x * x * x : 1 - Math.pow(-2 * x + 2, 5) / 2;
};

/** Subtle anticipation dip before moving forward toward target. */
export const easeAnticipateOut: EasingFn = (t) => {
  const x = clamp01(t);
  const c1 = 1.15;
  const c3 = c1 + 1;
  return x < 0.28
    ? -0.06 * Math.sin((x / 0.28) * Math.PI)
    : 1 + c3 * Math.pow((x - 0.28) / 0.72 - 1, 3) + c1 * Math.pow((x - 0.28) / 0.72 - 1, 2) * 0.15;
};

/** Subtle follow-through settle with soft overshoot. */
export const easeOutBackSoft: EasingFn = (t) => {
  const x = clamp01(t);
  const c1 = 0.75;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};

export interface Keyframe {
  t: number; // time in seconds
  v: number;
  ease?: EasingFn;
}

/**
 * Interpolates a sequence of time-stamped keyframes with per-segment easing.
 * Enables choreographed, story-driven motion instead of mechanical loops.
 */
export function sampleTrack(timeSec: number, keyframes: Keyframe[]): number {
  if (keyframes.length === 0) return 0;
  if (timeSec <= keyframes[0].t) return keyframes[0].v;
  const last = keyframes[keyframes.length - 1];
  if (timeSec >= last.t) return last.v;

  for (let i = 0; i < keyframes.length - 1; i++) {
    const a = keyframes[i];
    const b = keyframes[i + 1];
    if (timeSec >= a.t && timeSec <= b.t) {
      const span = Math.max(0.0001, b.t - a.t);
      const raw = (timeSec - a.t) / span;
      const fn = b.ease ?? easeInOutCubic;
      return a.v + (b.v - a.v) * fn(raw);
    }
  }
  return last.v;
}

/**
 * Natural irregular eye-blink closure curve (returns 1 = open, 0.06 = closed).
 * Uses specific choreographed blink timestamps so blinking feels alive and intentional.
 */
export function sampleNaturalBlink(timeSec: number, blinkTimes: number[]): number {
  let openness = 1.0;
  for (const bt of blinkTimes) {
    const dt = timeSec - bt;
    if (dt >= 0 && dt <= 0.24) {
      // Fast close (0..0.09s), slightly slower natural open (0.09..0.24s)
      const closeVal =
        dt < 0.09
          ? 1 - easeOutCubic(dt / 0.09) * 0.94
          : 0.06 + easeInOutCubic((dt - 0.09) / 0.15) * 0.94;
      openness = Math.min(openness, closeVal);
    }
  }
  return openness;
}

/**
 * Organic non-repetitive breathing wave combining a primary breath cycle
 * with a gentle secondary modulation so no two breaths are identical.
 */
export function organicBreath(timeSec: number): number {
  return (
    Math.sin(timeSec * 1.45 - 0.3) * 0.72 +
    Math.sin(timeSec * 0.63 + 1.1) * 0.28
  );
}
