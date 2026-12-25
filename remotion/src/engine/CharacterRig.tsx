import React from "react";
import { CharacterPalette, CharacterPoseState } from "../types";

interface CharacterRigProps {
  characterId: string;
  palette: CharacterPalette;
  pose: CharacterPoseState;
  /** Optional prop held in the worker's front/back hand, rendered inside the hand transform */
  heldTool?: "none" | "pulp_paddle";
  /** Dramatic warm rim-light intensity (0..1) from mill windows */
  rimLightStrength?: number;
}

/**
 * Reusable layered 2D articulated character rig.
 *
 * Technical rig architecture (hierarchical joints, breathing, 2.5D head-turn parallax,
 * independent eyes/eyelids/brows, overlapping arm/forearm/hand chains, secondary wardrobe sway)
 * is shared across scenes while visual identity, silhouette, wardrobe, and palette remain
 * strictly episode- and character-specific.
 *
 * Off-screen narration default: mouth stays naturally closed with subtle emotional expression
 * curves — NO forced lip-sync.
 */
export const CharacterRig: React.FC<CharacterRigProps> = ({
  characterId,
  palette,
  pose,
  heldTool = "none",
  rimLightStrength = 0.85,
}) => {
  const { expression } = pose;
  const breathY = pose.breathPhase * -2.6;
  const breathScaleY = 1 + pose.breathPhase * 0.012;
  const breathScaleX = 1 + pose.breathPhase * 0.008;

  // 2.5D head-turn parallax: features glide across the head dome while ear moves inversely
  const turn = Math.max(-1, Math.min(1, expression.headTurn));
  const faceShiftX = turn * 14;
  const earShiftX = -turn * 9;
  const farEyeScaleX = 1 - Math.max(0, turn) * 0.16;
  const nearEyeScaleX = 1 - Math.max(0, -turn) * 0.14;

  // Eyelid height (0 = open, 1 = closed)
  const lidClose = 1 - Math.max(0.06, Math.min(1, expression.eyeOpenness));
  const browYOffset = -expression.browLift * 5.5;

  // Unique SVG gradient ID prefix so multiple characters on expression sheets never collide
  const uid = `rig_${characterId}`;
  const ink = palette.ink_outline;
  const isMillWorker = characterId === "mill_worker";
  const isExecutive = characterId === "strategy_executive";

  // Subtle natural closed mouth curve (no lip-sync)
  const mouthY = 123;
  const mouthControlY = mouthY + expression.mouthCurve * 8;
  const mouthHalfW = 10 * expression.mouthWidth;

  return (
    <g
      transform={`translate(${pose.rootX.toFixed(2)}, ${pose.rootY.toFixed(2)})`}
      style={{ overflow: "visible" }}
    >
      <defs>
        {/* Painterly directional skin shading: warm sunlit left cheek, cool-umber right shadow */}
        <linearGradient id={`${uid}_skin`} x1="0%" y1="15%" x2="100%" y2="85%">
          <stop offset="0%" stopColor="#F2CCA9" />
          <stop offset="38%" stopColor={palette.skin_base} />
          <stop offset="100%" stopColor={palette.skin_shadow} />
        </linearGradient>

        <linearGradient id={`${uid}_arm_skin`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#E9BE99" />
          <stop offset="52%" stopColor={palette.skin_base} />
          <stop offset="100%" stopColor={palette.skin_shadow} />
        </linearGradient>

        {/* Coarse linen shirt with sunlit edge */}
        <linearGradient id={`${uid}_shirt`} x1="0%" y1="0%" x2="100%" y2="90%">
          <stop offset="0%" stopColor="#F4EBD8" />
          <stop offset="45%" stopColor={palette.shirt} />
          <stop offset="100%" stopColor="#9E917C" />
        </linearGradient>

        {/* Period wool waistcoat */}
        <linearGradient id={`${uid}_coat`} x1="0%" y1="10%" x2="100%" y2="95%">
          <stop offset="0%" stopColor="#72644F" />
          <stop offset="28%" stopColor={palette.waistcoat} />
          <stop offset="100%" stopColor="#262019" />
        </linearGradient>

        {/* Oiled leather apron */}
        <linearGradient id={`${uid}_apron`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#8F613E" />
          <stop offset="40%" stopColor={palette.apron} />
          <stop offset="100%" stopColor="#3B2314" />
        </linearGradient>

        {/* Wool tweed flat cap */}
        <linearGradient id={`${uid}_cap`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#655C50" />
          <stop offset="36%" stopColor={palette.cap} />
          <stop offset="100%" stopColor="#1E1B18" />
        </linearGradient>

        {/* Warm sunlight rim glow filter */}
        <linearGradient id={`${uid}_rim`} x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#FFE1A3" stopOpacity={0.75 * rimLightStrength} />
          <stop offset="100%" stopColor="#FFE1A3" stopOpacity={0} />
        </linearGradient>
      </defs>

      {/* === GROUNDED PELVIS / TROUSERS === */}
      <g transform={`translate(0, ${(breathY * 0.2).toFixed(2)})`}>
        <path
          d="M 142 365 L 274 365 L 284 560 L 218 560 L 208 445 L 198 560 L 132 560 Z"
          fill="#2B2622"
          stroke={ink}
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
        {/* Trouser sunlit highlight */}
        <path
          d="M 144 372 L 166 372 L 158 552 L 136 552 Z"
          fill="#4A4035"
          opacity="0.45"
        />
      </g>

      {/* === UPPER BODY ROOT (leans naturally from hips) === */}
      <g
        transform={`translate(208, 372) rotate(${pose.bodyLeanDeg.toFixed(2)}) translate(-208, -372)`}
      >
        {/* === BACK ARM (Right Arm — far side, renders behind torso) === */}
        <g
          transform={`translate(254, ${(206 + breathY - pose.shoulderLift * 3).toFixed(2)}) rotate(${pose.rightUpperArmDeg.toFixed(2)})`}
        >
          {/* Upper sleeve */}
          <path
            d="M -22 -14 C -24 22, -20 64, -15 86 L 24 84 C 28 54, 28 16, 22 -16 C 12 -24, -10 -24, -22 -14 Z"
            fill={`url(#${uid}_shirt)`}
            stroke={ink}
            strokeWidth="2.4"
          />
          {/* Rolled sleeve cuff */}
          <path
            d="M -18 76 Q 4 86 27 75 L 25 90 Q 4 98 -16 89 Z"
            fill="#C7BA9F"
            stroke={ink}
            strokeWidth="2"
          />

          {/* Elbow -> Forearm */}
          <g transform={`translate(4, 86) rotate(${pose.rightForearmDeg.toFixed(2)})`}>
            <path
              d="M -14 0 C -16 32, -13 68, -9 92 L 13 92 C 17 66, 18 32, 15 0 Z"
              fill={`url(#${uid}_arm_skin)`}
              stroke={ink}
              strokeWidth="2.2"
            />
            {/* Forearm muscle contour */}
            <path
              d="M -5 18 Q -2 44 -4 68"
              fill="none"
              stroke={palette.skin_shadow}
              strokeWidth="1.8"
              opacity="0.6"
            />

            {/* Wrist -> Right Hand */}
            <g transform={`translate(2, 92) rotate(${pose.rightHandDeg.toFixed(2)})`}>
              {/* Optional held wooden pulp inspection paddle (blade oriented upward toward gaze) */}
              {heldTool === "pulp_paddle" && (
                <g transform="translate(6, 12) rotate(138)">
                  <rect
                    x="-5.5"
                    y="-32"
                    width="11"
                    height="122"
                    rx="4"
                    fill="#8A613B"
                    stroke={ink}
                    strokeWidth="2"
                  />
                  <path
                    d="M -17 86 L 17 86 L 22 142 Q 0 152 -22 142 Z"
                    fill="#A67A4E"
                    stroke={ink}
                    strokeWidth="2"
                  />
                  {/* Wet fibrous wood pulp sample resting on paddle blade */}
                  <path
                    d="M -15 102 Q 0 94 16 104 Q 18 128 8 136 Q -8 140 -16 122 Z"
                    fill="#E6DCC6"
                    stroke="#8A7B64"
                    strokeWidth="1.4"
                  />
                </g>
              )}
              {/* Palm & curled working fingers */}
              <path
                d="M -11 -2 C -14 14, -12 28, -2 33 C 9 37, 21 30, 22 18 C 23 8, 18 -1, 11 -4 Z"
                fill={`url(#${uid}_arm_skin)`}
                stroke={ink}
                strokeWidth="2.1"
              />
              {/* Thumb */}
              <path
                d="M -10 8 C -20 12, -21 24, -11 26 C -6 27, -2 22, -4 16"
                fill={palette.skin_base}
                stroke={ink}
                strokeWidth="1.9"
              />
              {/* Finger separation creases */}
              <path
                d="M 4 21 L 12 28 M 10 15 L 18 22"
                stroke={palette.skin_shadow}
                strokeWidth="1.5"
                strokeLinecap="round"
              />
            </g>
          </g>
        </g>

        {/* === TORSO / SHIRT / WAISTCOAT / APRON === */}
        <g
          transform={`translate(208, 285) scale(${breathScaleX.toFixed(4)}, ${breathScaleY.toFixed(4)}) translate(-208, ${(-285 + breathY).toFixed(2)})`}
        >
          {/* Broad-shouldered inner shirt chest & collar */}
          <path
            d="M 145 196 C 166 178, 246 178, 268 196 L 278 375 L 138 375 Z"
            fill={`url(#${uid}_shirt)`}
            stroke={ink}
            strokeWidth="2.5"
            strokeLinejoin="round"
          />
          {/* Shirt open collar & chest shadow */}
          <path
            d="M 188 182 L 210 226 L 234 182"
            fill="#C79976"
            stroke={ink}
            strokeWidth="2"
          />
          <path
            d="M 176 184 L 194 212 L 208 200 L 186 178 Z"
            fill="#EFE5D0"
            stroke={ink}
            strokeWidth="2"
          />
          <path
            d="M 244 184 L 226 212 L 212 200 L 234 178 Z"
            fill="#D8CCB4"
            stroke={ink}
            strokeWidth="2"
          />

          {/* Period wool waistcoat / jacket */}
          <path
            d="M 146 196 C 164 184, 182 182, 186 186 L 212 238 L 236 186 C 248 184, 260 188, 269 198 L 276 376 L 140 376 Z"
            fill={`url(#${uid}_coat)`}
            stroke={ink}
            strokeWidth="2.6"
            strokeLinejoin="round"
          />
          {/* Warm window rim-light highlight along left shoulder & lapel */}
          <path
            d="M 148 200 C 160 189, 174 186, 183 189 L 170 368 L 142 368 Z"
            fill={`url(#${uid}_rim)`}
            opacity="0.55"
          />
          {/* Waistcoat center seam & brass buttons */}
          <path d="M 212 238 L 214 374" stroke={ink} strokeWidth="2" opacity="0.65" />
          {[262, 294, 326, 356].map((by) => (
            <circle
              key={by}
              cx={218}
              cy={by}
              r={3.5}
              fill={palette.accent_brass}
              stroke={ink}
              strokeWidth="1.2"
            />
          ))}

          {/* Oiled-leather work apron (for mill worker) with secondary sway */}
          {isMillWorker && (
            <g
              transform={`translate(208, 250) rotate(${pose.apronSwayDeg.toFixed(2)}) translate(-208, -250)`}
            >
              {/* Shoulder straps */}
              <path
                d="M 164 190 L 176 252 L 188 250 L 177 188 Z"
                fill="#5A3923"
                stroke={ink}
                strokeWidth="2"
              />
              <path
                d="M 244 190 L 234 252 L 246 252 L 255 191 Z"
                fill="#472C1A"
                stroke={ink}
                strokeWidth="2"
              />
              {/* Apron bib and skirt */}
              <path
                d="M 166 246 L 252 246 L 266 368 L 274 448 Q 210 460 144 448 L 152 368 Z"
                fill={`url(#${uid}_apron)`}
                stroke={ink}
                strokeWidth="2.5"
                strokeLinejoin="round"
              />
              {/* Brass buckles */}
              <rect
                x="173"
                y="242"
                width="14"
                height="10"
                rx="2"
                fill={palette.accent_brass}
                stroke={ink}
                strokeWidth="1.4"
              />
              <rect
                x="233"
                y="242"
                width="14"
                height="10"
                rx="2"
                fill={palette.accent_brass}
                stroke={ink}
                strokeWidth="1.4"
              />
              {/* Stitched tool pocket on apron */}
              <path
                d="M 176 312 L 242 312 L 246 362 Q 210 368 172 362 Z"
                fill="#5B3A24"
                stroke={ink}
                strokeWidth="1.8"
              />
              <path
                d="M 178 320 L 240 320"
                stroke={palette.accent_brass}
                strokeWidth="1.2"
                strokeDasharray="4 4"
                opacity="0.7"
              />
              {/* Sunlit apron edge */}
              <path
                d="M 167 248 L 180 248 L 160 444 L 146 444 Z"
                fill={`url(#${uid}_rim)`}
                opacity="0.4"
              />
            </g>
          )}
        </g>

        {/* === NECK & HEAD ASSEMBLY (independent layers + 2.5D head turn) === */}
        <g
          transform={`translate(210, ${(184 + breathY * 0.9).toFixed(2)}) rotate(${expression.headTiltDeg.toFixed(2)}) translate(-210, -184)`}
        >
          {/* Neck */}
          <path
            d="M 192 152 L 228 152 L 233 196 Q 210 206 188 196 Z"
            fill={`url(#${uid}_skin)`}
            stroke={ink}
            strokeWidth="2.3"
          />
          {/* Cast shadow under chin onto neck */}
          <path
            d="M 192 156 Q 210 176 230 158 L 229 170 Q 210 185 191 169 Z"
            fill={palette.skin_shadow}
            opacity="0.75"
          />

          {/* Back hair / side silhouette */}
          <path
            d="M 160 92 C 154 114, 160 134, 170 144 L 252 140 C 260 124, 260 100, 250 86 Z"
            fill={palette.hair_beard}
            stroke={ink}
            strokeWidth="2"
          />

          {/* Near Ear (shifts oppositely during head turn for 2.5D depth) */}
          <g transform={`translate(${earShiftX.toFixed(2)}, 0)`}>
            <path
              d="M 167 104 C 155 102, 152 124, 164 130 C 169 132, 174 128, 174 122"
              fill={palette.skin_base}
              stroke={ink}
              strokeWidth="2.2"
            />
            <path
              d="M 165 110 C 160 112, 160 121, 166 123"
              fill="none"
              stroke={palette.skin_shadow}
              strokeWidth="1.6"
            />
          </g>

          {/* Head Base (sculpted Nordic jawline & cheekbones) */}
          <path
            d="M 168 82 C 168 48, 248 48, 252 84 C 256 108, 252 136, 240 150 C 228 164, 200 166, 184 154 C 170 142, 165 112, 168 82 Z"
            fill={`url(#${uid}_skin)`}
            stroke={ink}
            strokeWidth="2.5"
          />

          {/* Warm sunlit cheekbone highlight from mill window */}
          <ellipse
            cx={182 + faceShiftX * 0.2}
            cy="115"
            rx="15"
            ry="22"
            fill="#FFE2B8"
            opacity={0.28 * rimLightStrength}
          />
          {/* Subtle shadow cast by flat cap brim across upper forehead */}
          {isMillWorker && (
            <path
              d="M 168 78 Q 214 88 254 78 L 252 92 Q 214 100 167 90 Z"
              fill="#3B2316"
              opacity="0.28"
            />
          )}

          {/* Sideburns */}
          <path
            d={`M ${168 + earShiftX * 0.4} 90 L ${178 + earShiftX * 0.3} 94 L ${176 + earShiftX * 0.3} 124 L ${167 + earShiftX * 0.4} 118 Z`}
            fill={palette.hair_beard}
          />

          {/* === FACIAL FEATURES GROUP (glides across face dome with headTurn) === */}
          <g transform={`translate(${faceShiftX.toFixed(2)}, 0)`}>
            {/* Left Eye (nearer side) */}
            <g transform={`translate(194, 102) scale(${nearEyeScaleX.toFixed(3)}, 1)`}>
              {/* Eye socket soft shadow */}
              <ellipse cx="0" cy="1" rx="11.5" ry="7.5" fill={palette.skin_shadow} opacity="0.32" />
              {/* Sclera */}
              <path
                d="M -9.5 0 Q 0 -6.2 9.5 0 Q 0 5.6 -9.5 0 Z"
                fill="#F7F1E5"
                stroke={ink}
                strokeWidth="1.6"
              />
              {/* Iris + Pupil + Window Catchlight */}
              <g
                transform={`translate(${(expression.eyeGazeX * 3.8).toFixed(2)}, ${(expression.eyeGazeY * 2.2).toFixed(2)})`}
              >
                <circle cx="0" cy="0" r="4.1" fill="#46575C" />
                <circle cx="0" cy="0" r="2.1" fill="#171615" />
                <circle cx="-1.5" cy="-1.5" r="1.2" fill="#FFF7DF" />
              </g>
              {/* Animated Upper Eyelid (organic blinks & focus squints) */}
              <path
                d={`M -10.5 -1 Q 0 ${(-7 + lidClose * 13.5).toFixed(2)} 10.5 -1 L 10.5 -8 L -10.5 -8 Z`}
                fill={palette.skin_base}
              />
              {/* Upper lash line */}
              <path
                d={`M -10 0 Q 0 ${(-6.5 + lidClose * 12).toFixed(2)} 10 0`}
                fill="none"
                stroke={ink}
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            </g>

            {/* Right Eye (farther side) */}
            <g transform={`translate(229, 102) scale(${farEyeScaleX.toFixed(3)}, 1)`}>
              <ellipse cx="0" cy="1" rx="11" ry="7.2" fill={palette.skin_shadow} opacity="0.34" />
              <path
                d="M -9 0 Q 0 -6 9 0 Q 0 5.4 -9 0 Z"
                fill="#F2EBD9"
                stroke={ink}
                strokeWidth="1.6"
              />
              <g
                transform={`translate(${(expression.eyeGazeX * 3.5).toFixed(2)}, ${(expression.eyeGazeY * 2.2).toFixed(2)})`}
              >
                <circle cx="0" cy="0" r="3.9" fill="#46575C" />
                <circle cx="0" cy="0" r="2.0" fill="#171615" />
                <circle cx="-1.4" cy="-1.4" r="1.15" fill="#FFF7DF" />
              </g>
              <path
                d={`M -10 -1 Q 0 ${(-6.8 + lidClose * 13.2).toFixed(2)} 10 -1 L 10 -8 L -10 -8 Z`}
                fill={palette.skin_base}
              />
              <path
                d={`M -9.5 0 Q 0 ${(-6.2 + lidClose * 11.6).toFixed(2)} 9.5 0`}
                fill="none"
                stroke={ink}
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            </g>

            {/* Optional Glasses (for Strategy Executive continuity) */}
            {isExecutive && (
              <g stroke="#2B323C" strokeWidth="2.2" fill="rgba(220,235,250,0.12)">
                <rect x="180" y="94" width="26" height="16" rx="3" />
                <rect x="216" y="94" width="25" height="16" rx="3" />
                <line x1="206" y1="101" x2="216" y2="101" />
              </g>
            )}

            {/* Expressive Eyebrows */}
            <g
              transform={`translate(193, ${(89 + browYOffset).toFixed(2)}) rotate(${expression.browLeftAngle.toFixed(2)})`}
            >
              <path
                d="M -12 2 Q -2 -4 11 -1"
                fill="none"
                stroke={palette.hair_beard}
                strokeWidth="4.2"
                strokeLinecap="round"
              />
            </g>
            <g
              transform={`translate(228, ${(89 + browYOffset).toFixed(2)}) rotate(${expression.browRightAngle.toFixed(2)})`}
            >
              <path
                d="M -10 -1 Q 1 -4 12 2"
                fill="none"
                stroke={palette.hair_beard}
                strokeWidth="4.0"
                strokeLinecap="round"
              />
            </g>

            {/* Sculpted Nose */}
            <path
              d={`M 212 96 L ${(215 + turn * 4).toFixed(1)} 118 Q 211 122 204 119`}
              fill="none"
              stroke={ink}
              strokeWidth="2.1"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <path
              d={`M 210 99 L ${(212 + turn * 3).toFixed(1)} 115`}
              stroke="#FFE3BD"
              strokeWidth="2"
              strokeLinecap="round"
              opacity="0.45"
            />

            {/* 1860s Trimmed Mustache (Mill Worker distinctive silhouette) */}
            {isMillWorker && (
              <path
                d={`M 193 128 C 199 120, 209 120, 213 124 C 218 120, 228 121, 232 128 C 226 132, 217 131, 213 128 C 208 131, 199 132, 193 128 Z`}
                fill={palette.hair_beard}
                stroke={ink}
                strokeWidth="1.6"
              />
            )}

            {/* Natural Closed Mouth (subtle emotional beat only — no lip-sync) */}
            <path
              d={`M ${(212 - mouthHalfW).toFixed(1)} ${mouthY + (isMillWorker ? 9 : 4)} Q 212 ${(mouthControlY + (isMillWorker ? 9 : 4)).toFixed(1)} ${(212 + mouthHalfW).toFixed(1)} ${mouthY + (isMillWorker ? 9 : 4)}`}
              fill="none"
              stroke={ink}
              strokeWidth="2.0"
              strokeLinecap="round"
            />
          </g>

          {/* === HEADWEAR / HAIR === */}
          {isMillWorker ? (
            <g transform={`translate(${(turn * 3).toFixed(2)}, 0)`}>
              {/* Tweed flat cap crown */}
              <path
                d="M 157 78 C 156 46, 194 34, 232 42 C 254 46, 265 60, 262 74 C 242 78, 188 80, 157 78 Z"
                fill={`url(#${uid}_cap)`}
                stroke={ink}
                strokeWidth="2.6"
                strokeLinejoin="round"
              />
              {/* Cap stitched panel seam */}
              <path
                d="M 188 42 Q 212 56 218 74"
                fill="none"
                stroke="#231E1A"
                strokeWidth="1.6"
                opacity="0.55"
              />
              {/* Curved flat cap bill/visor */}
              <path
                d={`M 164 76 Q 216 72 ${(268 + turn * 8).toFixed(1)} 78 Q 254 89 208 86 Q 178 84 164 76 Z`}
                fill="#292521"
                stroke={ink}
                strokeWidth="2.3"
              />
              {/* Warm sunlit cap crown rim */}
              <path
                d="M 162 72 C 164 52, 192 40, 224 44"
                fill="none"
                stroke="#F5D397"
                strokeWidth="3"
                strokeLinecap="round"
                opacity={0.55 * rimLightStrength}
              />
            </g>
          ) : (
            <path
              d="M 164 84 C 162 48, 206 38, 238 48 C 254 54, 258 72, 254 88 C 242 74, 208 66, 174 84 Z"
              fill={palette.hair_beard}
              stroke={ink}
              strokeWidth="2.4"
            />
          )}
        </g>

        {/* === FRONT ARM (Left Arm — near side, articulated shoulder -> elbow -> wrist -> hand) === */}
        <g
          transform={`translate(162, ${(214 + breathY - pose.shoulderLift * 4).toFixed(2)}) rotate(${pose.leftUpperArmDeg.toFixed(2)})`}
        >
          {/* Upper rolled linen sleeve */}
          <path
            d="M -24 -12 C -30 22, -26 66, -18 90 L 24 88 C 30 56, 28 16, 22 -14 C 10 -24, -14 -24, -24 -12 Z"
            fill={`url(#${uid}_shirt)`}
            stroke={ink}
            strokeWidth="2.5"
          />
          {/* Sunlit sleeve rim */}
          <path
            d="M -22 -8 C -27 22, -24 62, -16 84"
            fill="none"
            stroke="#FFF2D2"
            strokeWidth="3.5"
            strokeLinecap="round"
            opacity={0.6 * rimLightStrength}
          />
          {/* Rolled linen cuff folds */}
          <path
            d="M -21 80 Q 3 92 27 80 L 25 96 Q 3 105 -18 95 Z"
            fill="#CFC3AA"
            stroke={ink}
            strokeWidth="2.2"
          />

          {/* Elbow -> Forearm */}
          <g transform={`translate(4, 92) rotate(${pose.leftForearmDeg.toFixed(2)})`}>
            <path
              d="M -15 0 C -18 34, -15 70, -10 96 L 14 96 C 18 68, 19 34, 16 0 Z"
              fill={`url(#${uid}_arm_skin)`}
              stroke={ink}
              strokeWidth="2.3"
            />
            {/* Warm rim light on forearm */}
            <path
              d="M -12 8 C -15 36, -13 66, -8 90"
              fill="none"
              stroke="#FFE3B8"
              strokeWidth="2.6"
              strokeLinecap="round"
              opacity={0.55 * rimLightStrength}
            />

            {/* Wrist -> Front Hand */}
            <g transform={`translate(2, 96) rotate(${pose.leftHandDeg.toFixed(2)})`}>
              <path
                d="M -12 -2 C -15 14, -12 29, -2 34 C 9 38, 22 31, 24 19 C 25 8, 19 -1, 11 -4 Z"
                fill={`url(#${uid}_arm_skin)`}
                stroke={ink}
                strokeWidth="2.2"
              />
              {/* Thumb */}
              <path
                d="M 10 4 C 22 7, 26 19, 17 25 C 12 28, 7 24, 9 17"
                fill={palette.skin_base}
                stroke={ink}
                strokeWidth="2"
              />
              {/* Knuckle/finger creases */}
              <path
                d="M -4 20 L -2 31 M 3 21 L 5 32 M 10 19 L 13 29"
                stroke={palette.skin_shadow}
                strokeWidth="1.5"
                strokeLinecap="round"
              />
            </g>
          </g>
        </g>
      </g>
    </g>
  );
};
