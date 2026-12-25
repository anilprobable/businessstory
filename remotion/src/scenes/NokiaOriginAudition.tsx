import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { CameraState, ParallaxPlane } from "../engine/camera";
import { CharacterRig } from "../engine/CharacterRig";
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
import {
  MillBackInteriorPlane,
  MillExteriorPlane,
  MillForegroundPlane,
  MillHeroWorkbench,
  MillLightAndDustLayer,
} from "../environments/Mill1865Environment";
import { AuditionSceneProps, CharacterPoseState } from "../types";

/**
 * V1.1 Nokia Pilot Audition Scene ("origin" — 1865 Finnish Wood Pulp Mill).
 *
 * 10–15 second choreographed 2D cinematic storytelling scene:
 *   Beat 1 (0.0s – 3.2s): Wide establishing shot — mill worker watches the turning
 *                         water-powered grindstone in dusty Nordic morning sunbeams.
 *   Beat 2 (3.2s – 7.4s): Slow restrained push-in + multi-plane parallax. Worker's eyes
 *                         lead head turn toward the workbench; natural anticipation dip
 *                         and overlapping arm/forearm/hand motion engages the pulp-press lever.
 *   Beat 3 (7.4s – 11.0s): Intimate medium-close framing. Worker lifts & inspects the wet
 *                          wood-pulp paddle; eyebrows soften into quiet curiosity & wonder.
 *   Beat 4 (11.0s – end): Calm eased camera settle, warm backlit dust & machinery motion.
 *
 * Strictly off-screen narration (NO forced lip-sync), fictional composite worker clearly
 * labeled "Illustrative recreation".
 */
export const NokiaOriginAudition: React.FC<AuditionSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const timeSec = frame / fps;
  const totalSec = durationInFrames / fps;

  // Normalized progress helper so choreography adapts cleanly to measured audio duration (10–15s)
  const scaleT = (tRef: number) => (tRef / 13.0) * totalSec;

  // === CINEMATIC CAMERA CHOREOGRAPHY (restrained push-in + subtle lateral drift) ===
  const camera: CameraState = {
    zoom: sampleTrack(timeSec, [
      { t: 0, v: 1.0 },
      { t: scaleT(2.6), v: 1.025, ease: easeInOutCubic },
      { t: scaleT(7.8), v: 1.18, ease: easeInOutCubic },
      { t: scaleT(11.4), v: 1.24, ease: easeOutCubic },
      { t: totalSec, v: 1.255, ease: easeOutCubic },
    ]),
    panX: sampleTrack(timeSec, [
      { t: 0, v: -20 },
      { t: scaleT(3.0), v: 0, ease: easeInOutCubic },
      { t: scaleT(8.2), v: 64, ease: easeInOutCubic },
      { t: totalSec, v: 78, ease: easeOutCubic },
    ]),
    panY: sampleTrack(timeSec, [
      { t: 0, v: 10 },
      { t: scaleT(3.4), v: 4, ease: easeInOutCubic },
      { t: scaleT(8.6), v: -24, ease: easeInOutCubic },
      { t: totalSec, v: -28, ease: easeOutCubic },
    ]),
    rollDeg: Math.sin(timeSec * 0.42) * 0.16,
    focusDepth: 1.0,
  };

  // === STORY-DRIVEN CHARACTER ACTING (anticipation, overlapping action, natural blinks) ===
  const breath = organicBreath(timeSec);
  const blinkOpen = sampleNaturalBlink(timeSec, [
    scaleT(1.55),
    scaleT(4.35),
    scaleT(7.85),
    scaleT(10.95),
  ]);

  // Worker's gaze leads head turn by ~0.35s (classic animation principle)
  const eyeGazeX = sampleTrack(timeSec, [
    { t: 0, v: -0.65 },
    { t: scaleT(2.5), v: -0.5, ease: easeInOutCubic },
    { t: scaleT(3.35), v: 0.7, ease: easeOutCubic }, // Eyes dart to lever BEFORE head finishes turning
    { t: scaleT(6.6), v: 0.55, ease: easeInOutCubic },
    { t: scaleT(8.2), v: 0.35, ease: easeInOutCubic }, // Look gently at wet pulp sample
    { t: scaleT(10.4), v: 0.12, ease: easeInOutCubic },
    { t: totalSec, v: 0.08, ease: easeOutCubic },
  ]);

  const eyeGazeY = sampleTrack(timeSec, [
    { t: 0, v: -0.05 },
    { t: scaleT(2.8), v: 0.05, ease: easeInOutCubic },
    { t: scaleT(4.4), v: 0.48, ease: easeInOutCubic }, // Look down at press lever
    { t: scaleT(7.3), v: 0.38, ease: easeInOutCubic },
    { t: scaleT(9.0), v: 0.12, ease: easeInOutCubic }, // Look up slightly as paddle lifts
    { t: totalSec, v: 0.05, ease: easeOutCubic },
  ]);

  // Head turns smoothly with subtle follow-through after eyes lead
  const headTurn = sampleTrack(timeSec, [
    { t: 0, v: -0.45 },
    { t: scaleT(2.9), v: -0.35, ease: easeInOutCubic },
    { t: scaleT(4.3), v: 0.52, ease: easeOutBackSoft },
    { t: scaleT(7.8), v: 0.44, ease: easeInOutCubic },
    { t: scaleT(10.6), v: 0.28, ease: easeInOutCubic },
    { t: totalSec, v: 0.24, ease: easeOutCubic },
  ]);

  const headTiltDeg = sampleTrack(timeSec, [
    { t: 0, v: -1.8 },
    { t: scaleT(2.7), v: -0.8, ease: easeInOutCubic },
    { t: scaleT(4.2), v: 3.4, ease: easeAnticipateOut }, // Attentive lean-in toward lever
    { t: scaleT(6.8), v: 4.2, ease: easeInOutCubic },
    { t: scaleT(9.2), v: -2.4, ease: easeInOutCubic }, // Quiet reflective curiosity tilt
    { t: totalSec, v: -1.6, ease: easeOutCubic },
  ]);

  // Emotional expression arc: calm focus -> concentrated effort -> quiet curiosity
  const browLift = sampleTrack(timeSec, [
    { t: 0, v: -0.05 },
    { t: scaleT(3.5), v: -0.22, ease: easeInOutCubic }, // Focused concentration
    { t: scaleT(6.8), v: -0.14, ease: easeInOutCubic },
    { t: scaleT(8.9), v: 0.34, ease: easeOutBackSoft }, // Quiet wonder / curiosity beat
    { t: totalSec, v: 0.24, ease: easeOutCubic },
  ]);

  const browLeftAngle = sampleTrack(timeSec, [
    { t: 0, v: 2 },
    { t: scaleT(4.4), v: 6, ease: easeInOutCubic },
    { t: scaleT(8.8), v: -5, ease: easeInOutCubic },
    { t: totalSec, v: -3.5, ease: easeOutCubic },
  ]);

  const browRightAngle = sampleTrack(timeSec, [
    { t: 0, v: -2 },
    { t: scaleT(4.4), v: -6, ease: easeInOutCubic },
    { t: scaleT(8.8), v: 4.5, ease: easeInOutCubic },
    { t: totalSec, v: 3.0, ease: easeOutCubic },
  ]);

  const mouthCurve = sampleTrack(timeSec, [
    { t: 0, v: 0.0 },
    { t: scaleT(4.6), v: -0.06, ease: easeInOutCubic }, // Focused set jaw
    { t: scaleT(9.1), v: 0.14, ease: easeInOutCubic }, // Subtle warm reflective curl
    { t: totalSec, v: 0.11, ease: easeOutCubic },
  ]);

  // Torso anticipation & lean when adjusting the mill pulp-press lever
  const bodyLeanDeg = sampleTrack(timeSec, [
    { t: 0, v: -1.6 },
    { t: scaleT(3.1), v: -2.4, ease: easeInOutCubic }, // Slight weight-shift anticipation back
    { t: scaleT(5.3), v: 5.8, ease: easeAnticipateOut }, // Lean forward toward press lever
    { t: scaleT(7.2), v: 4.2, ease: easeInOutCubic },
    { t: scaleT(9.6), v: 1.2, ease: easeInOutCubic }, // Upright contemplative hold
    { t: totalSec, v: 0.6, ease: easeOutCubic },
  ]);

  const shoulderLift = sampleTrack(timeSec, [
    { t: 0, v: 0 },
    { t: scaleT(4.7), v: 0.55, ease: easeInOutCubic },
    { t: scaleT(6.5), v: 0.8, ease: easeInOutCubic },
    { t: scaleT(9.4), v: 0.25, ease: easeOutCubic },
    { t: totalSec, v: 0.12, ease: easeOutCubic },
  ]);

  // Front (Left) Arm reaches naturally to grasp & pull the wooden press lever handle
  // Overlapping action: shoulder leads -> forearm follows by 0.25s -> hand settles by 0.4s
  const leftUpperArmDeg = sampleTrack(timeSec, [
    { t: 0, v: 6 },
    { t: scaleT(3.0), v: 11, ease: easeInOutCubic }, // Anticipation pullback
    { t: scaleT(4.8), v: -22, ease: easeAnticipateOut }, // Reach cleanly onto wooden lever handle
    { t: scaleT(6.5), v: -28, ease: easeInOutQuint }, // Pull lever smoothly forward with weight
    { t: scaleT(8.6), v: -14, ease: easeInOutCubic }, // Rest hand naturally near press base
    { t: totalSec, v: -12, ease: easeOutCubic },
  ]);

  const leftForearmDeg = sampleTrack(timeSec, [
    { t: 0, v: -32 },
    { t: scaleT(3.25), v: -38, ease: easeInOutCubic },
    { t: scaleT(5.05), v: -56, ease: easeOutBackSoft }, // Hand wraps onto wooden lever grip
    { t: scaleT(6.75), v: -34, ease: easeInOutCubic }, // Follow-through as lever engages
    { t: scaleT(8.85), v: -42, ease: easeInOutCubic },
    { t: totalSec, v: -38, ease: easeOutCubic },
  ]);

  const leftHandDeg = sampleTrack(timeSec, [
    { t: 0, v: 8 },
    { t: scaleT(4.9), v: -10, ease: easeInOutCubic },
    { t: scaleT(6.8), v: 8, ease: easeOutBackSoft },
    { t: scaleT(9.0), v: -4, ease: easeInOutCubic },
    { t: totalSec, v: -2, ease: easeOutCubic },
  ]);

  // Back (Right) Arm holds the wooden pulp inspection paddle and raises it gently in Beat 3
  const rightUpperArmDeg = sampleTrack(timeSec, [
    { t: 0, v: -14 },
    { t: scaleT(4.0), v: -18, ease: easeInOutCubic },
    { t: scaleT(6.8), v: -26, ease: easeInOutCubic },
    { t: scaleT(9.0), v: -44, ease: easeAnticipateOut }, // Lift paddle for reflective inspection
    { t: totalSec, v: -40, ease: easeOutCubic },
  ]);

  const rightForearmDeg = sampleTrack(timeSec, [
    { t: 0, v: -28 },
    { t: scaleT(4.2), v: -34, ease: easeInOutCubic },
    { t: scaleT(7.0), v: -42, ease: easeInOutCubic },
    { t: scaleT(9.25), v: -54, ease: easeOutBackSoft },
    { t: totalSec, v: -50, ease: easeOutCubic },
  ]);

  const rightHandDeg = sampleTrack(timeSec, [
    { t: 0, v: 10 },
    { t: scaleT(7.2), v: 4, ease: easeInOutCubic },
    { t: scaleT(9.4), v: -18, ease: easeInOutCubic },
    { t: totalSec, v: -14, ease: easeOutCubic },
  ]);

  // Secondary wardrobe motion: leather apron sways softly with body lean lag
  const apronSwayDeg =
    sampleTrack(timeSec, [
      { t: 0, v: 0.4 },
      { t: scaleT(3.4), v: 1.6, ease: easeInOutCubic },
      { t: scaleT(5.7), v: -3.2, ease: easeOutBackSoft },
      { t: scaleT(7.8), v: -1.4, ease: easeInOutCubic },
      { t: scaleT(10.0), v: 0.6, ease: easeOutCubic },
      { t: totalSec, v: 0.2, ease: easeOutCubic },
    ]) +
    breath * 0.35;

  // Mechanical pulp-press lever responds smoothly when the worker pulls it in Beat 2
  const leverAngleDeg = sampleTrack(timeSec, [
    { t: 0, v: 0 },
    { t: scaleT(5.15), v: 0 },
    { t: scaleT(6.65), v: 24, ease: easeInOutQuint },
    { t: scaleT(7.6), v: 21, ease: easeOutBackSoft },
    { t: totalSec, v: 21 },
  ]);

  const dustBurst = sampleTrack(timeSec, [
    { t: 0, v: 0 },
    { t: scaleT(6.2), v: 0 },
    { t: scaleT(6.65), v: 1.0, ease: easeOutCubic },
    { t: scaleT(7.85), v: 0.0, ease: easeInOutCubic },
    { t: totalSec, v: 0 },
  ]);

  const workerPose: CharacterPoseState = {
    rootX: 830,
    rootY: 345,
    bodyLeanDeg,
    breathPhase: breath,
    shoulderLift,
    leftUpperArmDeg,
    leftForearmDeg,
    leftHandDeg,
    rightUpperArmDeg,
    rightForearmDeg,
    rightHandDeg,
    apronSwayDeg,
    expression: {
      browLeftAngle,
      browRightAngle,
      browLift,
      eyeGazeX,
      eyeGazeY,
      eyeOpenness: blinkOpen * (timeSec > scaleT(3.4) && timeSec < scaleT(7.0) ? 0.9 : 0.97),
      mouthCurve,
      mouthWidth: 1.0,
      headTiltDeg,
      headTurn,
    },
  };

  // Documentary era title fade (appears cleanly during Beat 1, recedes gracefully)
  const eraOpacity = sampleTrack(timeSec, [
    { t: 0, v: 0 },
    { t: 0.7, v: 0 },
    { t: 1.45, v: 0.94, ease: easeOutCubic },
    { t: scaleT(5.0), v: 0.94 },
    { t: scaleT(6.0), v: 0, ease: easeInOutCubic },
    { t: totalSec, v: 0 },
  ]);

  // Subtle fade-in from dark & gentle fade-out tail
  const sceneOpacity = sampleTrack(timeSec, [
    { t: 0, v: 0 },
    { t: 0.45, v: 1, ease: easeOutCubic },
    { t: Math.max(0.5, totalSec - 0.55), v: 1 },
    { t: totalSec, v: 0.08, ease: easeInOutCubic },
  ]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#110D0A", overflow: "hidden" }}>
      <AbsoluteFill style={{ opacity: sceneOpacity }}>
        {/* PLANE 1: Deep Nordic Dawn & Finnish Pine Forest Exterior */}
        <ParallaxPlane camera={camera} depth={0.22} blurPx={1.2} zIndex={1}>
          <MillExteriorPlane timeSec={timeSec} />
        </ParallaxPlane>

        {/* PLANE 2: 1865 Mill Stone Interior, Rotating Grindstone Wheel, Belt & Pulp Steam */}
        <ParallaxPlane camera={camera} depth={0.56} blurPx={0.4} zIndex={2}>
          <MillBackInteriorPlane timeSec={timeSec} />
        </ParallaxPlane>

        {/* PLANE 3: Hero Midground — Expressive Layered 2D Mill Worker + Interactive Workbench */}
        <ParallaxPlane camera={camera} depth={1.0} zIndex={3}>
          <svg
            viewBox="0 0 1920 1080"
            width="1920"
            height="1080"
            style={{ position: "absolute", inset: 0, display: "block" }}
          >
            <CharacterRig
              characterId={props.character.id}
              palette={props.character.palette}
              pose={workerPose}
              heldTool="pulp_paddle"
              rimLightStrength={0.92}
            />
          </svg>
          <div style={{ position: "absolute", inset: 0 }}>
            <MillHeroWorkbench
              timeSec={timeSec}
              leverAngleDeg={leverAngleDeg}
              dustBurst={dustBurst}
            />
          </div>
        </ParallaxPlane>

        {/* PLANE 4A: Volumetric Sunbeams & Drifting Backlit Sawdust Motes */}
        <ParallaxPlane camera={camera} depth={1.22} zIndex={4}>
          <MillLightAndDustLayer timeSec={timeSec} />
        </ParallaxPlane>

        {/* PLANE 4B: Out-of-Focus Foreground Timber Pillar, Swaying Hook & Birch Logs */}
        <ParallaxPlane camera={camera} depth={1.48} blurPx={2.6} zIndex={5}>
          <MillForegroundPlane timeSec={timeSec} />
        </ParallaxPlane>

        {/* Cinematic Film Vignette & Warm Atmospheric Grading Overlay */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            zIndex: 6,
            pointerEvents: "none",
            background:
              "radial-gradient(ellipse at 48% 46%, rgba(255,220,160,0.04) 0%, rgba(18,12,8,0.18) 64%, rgba(8,5,3,0.68) 100%)",
          }}
        />

        {/* Subtle Documentary Letterbox Framing Bars */}
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            height: 36,
            backgroundColor: "#0B0806",
            zIndex: 8,
          }}
        />
        <div
          style={{
            position: "absolute",
            bottom: 0,
            left: 0,
            right: 0,
            height: 36,
            backgroundColor: "#0B0806",
            zIndex: 8,
          }}
        />

        {/* Mandatory Clear Historical Recreation Label (Non-deceptive Documentary Badge) */}
        <div
          style={{
            position: "absolute",
            top: 56,
            right: 58,
            zIndex: 10,
            display: "flex",
            alignItems: "center",
            gap: 10,
            padding: "9px 18px",
            borderRadius: 6,
            backgroundColor: "rgba(18, 13, 9, 0.74)",
            border: "1px solid rgba(235, 200, 140, 0.35)",
            backdropFilter: "blur(4px)",
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              backgroundColor: "#E5B567",
              display: "inline-block",
            }}
          />
          <span
            style={{
              color: "#F3E6CE",
              fontSize: 19,
              fontWeight: 500,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              fontFamily: "'Segoe UI', Georgia, serif",
            }}
          >
            {props.recreationLabel}
          </span>
        </div>

        {/* Understated Historical Period & Place Lower-Third Motif */}
        <div
          style={{
            position: "absolute",
            left: 72,
            bottom: 72,
            zIndex: 10,
            opacity: eraOpacity,
            transform: `translateY(${((1 - eraOpacity) * 14).toFixed(1)}px)`,
          }}
        >
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              gap: 18,
              padding: "14px 24px",
              borderLeft: "4px solid #E2AD5B",
              background:
                "linear-gradient(90deg, rgba(16,11,8,0.82) 0%, rgba(16,11,8,0.45) 75%, rgba(16,11,8,0) 100%)",
            }}
          >
            <span
              style={{
                color: "#F0C377",
                fontSize: 44,
                fontWeight: 700,
                letterSpacing: "0.04em",
                fontFamily: "Georgia, 'Times New Roman', serif",
              }}
            >
              {props.eraTitle}
            </span>
            <span
              style={{
                color: "#EFE5D4",
                fontSize: 24,
                fontWeight: 400,
                letterSpacing: "0.05em",
                fontFamily: "'Segoe UI', sans-serif",
              }}
            >
              {props.locationSubtitle}
            </span>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
