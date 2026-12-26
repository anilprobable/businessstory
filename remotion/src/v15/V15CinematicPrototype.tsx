import React from "react";
import { AbsoluteFill, Sequence, interpolate, useCurrentFrame } from "remotion";
import { AtmosphericFX } from "./AtmosphericFX";
import { CinematicLayeredShot } from "./CinematicCamera";
import { V15PrototypeProps, V15ShotSpec, V15SingleSceneProps } from "./types";

const TRANSITION_FRAMES = 14;

const SceneBlock: React.FC<{
  shot: V15ShotSpec;
  fps: number;
  isFirst: boolean;
  isLast: boolean;
}> = ({ shot, fps, isFirst, isLast }) => {
  const frame = useCurrentFrame();
  const dur = Math.max(1, shot.durationInFrames);

  // Smooth cinematic transition envelopes (cross-dissolve, fade, dip-to-warm-light)
  const fadeIn = interpolate(frame, [0, isFirst ? 22 : TRANSITION_FRAMES], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = isLast
    ? interpolate(frame, [dur - 26, dur], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 1;

  const warmDipOpacity =
    shot.transitionType === "dip_to_warm_light"
      ? interpolate(frame, [0, 8, 20], [0.45, 0.18, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  return (
    <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>
      <CinematicLayeredShot shot={shot} fps={fps} />
      <AtmosphericFX fxMode={shot.fxMode} fps={fps} durationInFrames={dur} />
      {warmDipOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            backgroundColor: `rgba(255, 206, 128, ${warmDipOpacity.toFixed(3)})`,
            mixBlendMode: "screen",
            pointerEvents: "none",
          }}
        />
      )}
    </AbsoluteFill>
  );
};

export const V15CinematicSingleScene: React.FC<V15SingleSceneProps> = ({
  shot,
  fps,
  contentLabel,
}) => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0a0d12" }}>
      <SceneBlock shot={shot} fps={fps} isFirst={true} isLast={true} />
      {/* Minimal subtle corner label distinguishing illustrative fictional story (no presentation clutter) */}
      <div
        style={{
          position: "absolute",
          right: 28,
          bottom: 20,
          fontSize: 15,
          fontFamily: "Inter, Segoe UI, sans-serif",
          letterSpacing: "0.04em",
          color: "rgba(255, 245, 230, 0.56)",
          textShadow: "0 1px 4px rgba(0,0,0,0.7)",
        }}
      >
        {contentLabel}
      </div>
    </AbsoluteFill>
  );
};

export const V15CinematicPrototype60s: React.FC<V15PrototypeProps> = ({
  shots,
  fps,
  contentLabel,
}) => {
  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#0a0d12" }}>
      {shots.map((shot, idx) => {
        const isFirst = idx === 0;
        const isLast = idx === shots.length - 1;
        const startFrame = Math.max(0, cursor - (isFirst ? 0 : TRANSITION_FRAMES));
        const paddedDuration = shot.durationInFrames + (isFirst ? 0 : TRANSITION_FRAMES);
        cursor += shot.durationInFrames;
        return (
          <Sequence
            key={shot.shotId}
            from={startFrame}
            durationInFrames={paddedDuration}
            name={shot.shotId}
          >
            <SceneBlock
              shot={{ ...shot, durationInFrames: paddedDuration }}
              fps={fps}
              isFirst={isFirst}
              isLast={isLast}
            />
          </Sequence>
        );
      })}
      {/* Discreet corner disclosure label for fictional illustrative story */}
      <div
        style={{
          position: "absolute",
          right: 28,
          bottom: 20,
          fontSize: 15,
          fontFamily: "Inter, Segoe UI, sans-serif",
          letterSpacing: "0.04em",
          color: "rgba(255, 245, 230, 0.54)",
          textShadow: "0 1px 4px rgba(0,0,0,0.75)",
          pointerEvents: "none",
        }}
      >
        {contentLabel}
      </div>
    </AbsoluteFill>
  );
};
