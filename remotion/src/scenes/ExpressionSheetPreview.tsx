import React from "react";
import { AbsoluteFill } from "remotion";
import { CharacterRig } from "../engine/CharacterRig";
import { CharacterPalette, CharacterPoseState } from "../types";

export type ExpressionSheetProps = {
  characterId: string;
  role: string;
  period: string;
  continuityId: string;
  palette: CharacterPalette;
};

const EXPRESSIONS: Array<{
  name: string;
  browLeftAngle: number;
  browRightAngle: number;
  browLift: number;
  eyeOpenness: number;
  mouthCurve: number;
  headTiltDeg: number;
  headTurn: number;
}> = [
  {
    name: "Neutral Attentive",
    browLeftAngle: -2,
    browRightAngle: 2,
    browLift: 0,
    eyeOpenness: 0.94,
    mouthCurve: 0.04,
    headTiltDeg: 0,
    headTurn: 0.12,
  },
  {
    name: "Focused Craft",
    browLeftAngle: 6,
    browRightAngle: -6,
    browLift: -0.2,
    eyeOpenness: 0.84,
    mouthCurve: -0.05,
    headTiltDeg: 2.5,
    headTurn: 0.35,
  },
  {
    name: "Quiet Curiosity",
    browLeftAngle: -5,
    browRightAngle: 4.5,
    browLift: 0.32,
    eyeOpenness: 0.98,
    mouthCurve: 0.14,
    headTiltDeg: -2.5,
    headTurn: 0.22,
  },
  {
    name: "Measured Concern",
    browLeftAngle: -7,
    browRightAngle: 7,
    browLift: 0.1,
    eyeOpenness: 0.88,
    mouthCurve: -0.15,
    headTiltDeg: -1.5,
    headTurn: -0.2,
  },
];

/**
 * Reusable Casting Continuity & Expression Sheet composition (for V1.1 cast review).
 */
export const ExpressionSheetPreview: React.FC<ExpressionSheetProps> = ({
  characterId,
  role,
  period,
  continuityId,
  palette,
}) => {
  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(135deg, #1E1813 0%, #2C221A 100%)",
        padding: 48,
        color: "#F2E6D2",
        fontFamily: "'Segoe UI', sans-serif",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 28 }}>
        <div>
          <div style={{ fontSize: 18, letterSpacing: "0.1em", color: "#DFB169", textTransform: "uppercase" }}>
            V1.1 Episode-Specific Cast · Expression & Continuity Sheet
          </div>
          <div style={{ fontSize: 40, fontWeight: 700, fontFamily: "Georgia, serif", marginTop: 4 }}>
            {role} — {period}
          </div>
        </div>
        <div style={{ textAlign: "right", fontSize: 18, color: "#C8B8A2" }}>
          <div>Continuity ID: {continuityId}</div>
          <div>Portrayal: Fictional composite · Illustrative recreation</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 24, flex: 1 }}>
        {EXPRESSIONS.map((exp) => {
          const pose: CharacterPoseState = {
            rootX: 16,
            rootY: 16,
            bodyLeanDeg: 0,
            breathPhase: 0,
            shoulderLift: 0,
            leftUpperArmDeg: 6,
            leftForearmDeg: -28,
            leftHandDeg: 6,
            rightUpperArmDeg: -12,
            rightForearmDeg: -24,
            rightHandDeg: 4,
            apronSwayDeg: 0,
            expression: {
              browLeftAngle: exp.browLeftAngle,
              browRightAngle: exp.browRightAngle,
              browLift: exp.browLift,
              eyeGazeX: 0.15,
              eyeGazeY: 0,
              eyeOpenness: exp.eyeOpenness,
              mouthCurve: exp.mouthCurve,
              mouthWidth: 1,
              headTiltDeg: exp.headTiltDeg,
              headTurn: exp.headTurn,
            },
          };

          return (
            <div
              key={exp.name}
              style={{
                backgroundColor: "rgba(12, 9, 7, 0.55)",
                border: "1px solid rgba(226, 185, 118, 0.24)",
                borderRadius: 12,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "space-between",
                padding: 18,
              }}
            >
              <svg viewBox="85 20 270 370" width="320" height="440">
                <CharacterRig characterId={characterId} palette={palette} pose={pose} rimLightStrength={0.75} />
              </svg>
              <div style={{ fontSize: 22, fontWeight: 600, color: "#F3E4CB", marginTop: 8 }}>{exp.name}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
