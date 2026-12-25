import React from "react";

export interface EngineerPose {
  gazeX: number;
  gazeY: number;
  eyeOpenness: number;
  browLift: number;
  headTurn: number;
  headTiltDeg: number;
  handLiftY: number;
  handTiltDeg: number;
  breath: number;
}

/**
 * Episode-specific 2D Character Art: Late 1990s–2000s Nordic Mobile Phone Engineer.
 * Distinct silhouette, bone structure, glasses, knit wardrobe, and cool-teal/warm-amber
 * chiaroscuro lighting (proving episode-specific multi-character cast with zero presenter reuse).
 */
export const MobileEngineerMediumArt: React.FC<{ pose: EngineerPose; prefix: string }> = ({
  pose,
  prefix,
}) => {
  const turn = pose.headTurn;
  const shiftX = turn * 18;
  const earShiftX = -turn * 10;
  const lidClose = 1 - Math.max(0.06, Math.min(1, pose.eyeOpenness));
  const breathY = pose.breath * -3.0;
  const browY = -pose.browLift * 7;

  return (
    <g transform={`translate(0, ${breathY.toFixed(2)})`}>
      <defs>
        {/* Cool studio cyan-slate key shadow + warm tungsten lamp bounce on right cheek */}
        <linearGradient id={`${prefix}_engSkin`} x1="0%" y1="15%" x2="100%" y2="85%">
          <stop offset="0%" stopColor="#8AA0B2" />
          <stop offset="18%" stopColor="#B4927B" />
          <stop offset="56%" stopColor="#E1B593" />
          <stop offset="100%" stopColor="#F5CCA0" />
        </linearGradient>
        <linearGradient id={`${prefix}_engSweater`} x1="0%" y1="0%" x2="100%" y2="95%">
          <stop offset="0%" stopColor="#1B2A3A" />
          <stop offset="48%" stopColor="#2E455C" />
          <stop offset="92%" stopColor="#4F687B" />
          <stop offset="100%" stopColor="#89A0A6" />
        </linearGradient>
        <linearGradient id={`${prefix}_lensGlint`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#FFE6B8" stopOpacity="0.45" />
          <stop offset="45%" stopColor="#A6D9F5" stopOpacity="0.12" />
          <stop offset="100%" stopColor="#FFFFFF" stopOpacity="0.02" />
        </linearGradient>
        <radialGradient id={`${prefix}_engIris`} cx="45%" cy="45%" r="55%">
          <stop offset="0%" stopColor="#6D8696" />
          <stop offset="60%" stopColor="#394E5C" />
          <stop offset="100%" stopColor="#172026" />
        </radialGradient>
      </defs>

      {/* === LEAN STUDIO SHOULDERS & RIBBED KNIT SWEATER === */}
      <g>
        <path
          d="M 590 1090 C 618 855, 710 760, 845 734 L 1140 734 C 1272 762, 1365 858, 1396 1090 Z"
          fill={`url(#${prefix}_engSweater)`}
        />
        <path
          d="M 590 1090 C 618 855, 710 760, 845 734 L 1140 734 C 1272 762, 1365 858, 1396 1090 Z"
          fill={`url(#${prefix}_woolWeave)`}
        />
        {/* Crisp collared cotton shirt peeking from sweater crew-neck */}
        <path d="M 875 724 L 986 818 L 1096 724 L 1066 692 L 906 692 Z" fill="#DDE6EE" />
        <path d="M 885 712 L 946 782 L 982 760 L 920 694 Z" fill="#EEF4F9" />
        <path d="M 1085 712 L 1026 782 L 990 760 L 1052 694 Z" fill="#C6D4E0" />
        {/* Warm tungsten desk lamp highlight along right shoulder & sleeve */}
        <path
          d="M 1142 742 C 1254 770, 1338 864, 1372 1085"
          fill="none"
          stroke="#FFD394"
          strokeWidth="6.5"
          strokeLinecap="round"
          opacity="0.52"
        />
        {/* Cool cyan lab monitor rim on left shoulder */}
        <path
          d="M 840 742 C 722 770, 642 864, 608 1085"
          fill="none"
          stroke="#7CC6EC"
          strokeWidth="6"
          strokeLinecap="round"
          opacity="0.5"
        />
      </g>

      {/* === NECK & SCULPTED NORDIC HEAD === */}
      <g
        transform={`translate(988, 665) rotate(${pose.headTiltDeg.toFixed(2)}) translate(-988, -665)`}
      >
        <path d="M 910 590 L 1068 590 L 1082 745 Q 988 784 896 745 Z" fill={`url(#${prefix}_engSkin)`} />
        <path d="M 912 602 Q 988 672 1068 606 L 1072 672 Q 988 712 906 668 Z" fill="#2A262D" opacity="0.58" />

        {/* Back swept dark-brown hair */}
        <path
          d="M 822 400 C 814 300, 902 238, 1012 246 C 1110 254, 1166 322, 1158 432 L 1140 508 L 838 510 Z"
          fill="#26201D"
        />

        {/* Ears */}
        <g transform={`translate(${earShiftX.toFixed(1)}, 0)`}>
          <path d="M 845 452 C 812 448, 808 518, 838 540 C 852 548, 864 536, 864 516 Z" fill="#B68F79" />
          <path d="M 1128 452 C 1160 448, 1164 518, 1134 540 C 1120 548, 1108 536, 1108 516 Z" fill="#E8BA94" />
        </g>

        {/* Lean sculpted face silhouette */}
        <path
          d="M 848 378 C 854 274, 1118 274, 1126 382 C 1132 456, 1124 534, 1094 590 C 1066 644, 1024 666, 986 666 C 948 666, 906 642, 878 588 C 850 532, 842 454, 848 378 Z"
          fill={`url(#${prefix}_engSkin)`}
        />
        {/* Cool cyan shadow wrapping left cheek */}
        <path
          d="M 848 380 C 874 396, 898 440, 896 510 C 894 568, 920 622, 968 662 C 920 652, 886 620, 868 574 C 846 516, 842 448, 848 380 Z"
          fill="#355570"
          opacity="0.34"
        />

        {/* Facial Features */}
        <g transform={`translate(${shiftX.toFixed(2)}, 0)`}>
          {/* Left Eye */}
          <g transform="translate(928, 462)">
            <ellipse cx="0" cy="3" rx="34" ry="20" fill="#4C3B37" opacity="0.28" />
            <path d="M -27 1 C -16 -14, 16 -14, 27 1 C 16 14, -16 14, -27 1 Z" fill="#EEF1F4" />
            <g transform={`translate(${(pose.gazeX * 10).toFixed(1)}, ${(pose.gazeY * 6).toFixed(1)})`}>
              <circle cx="0" cy="1" r="12.5" fill={`url(#${prefix}_engIris)`} />
              <circle cx="0" cy="1" r="6" fill="#101418" />
              <circle cx="-4" cy="-4" r="3.4" fill="#FFF4D8" opacity="0.92" />
              <circle cx="4" cy="3" r="1.6" fill="#9FD6F5" opacity="0.7" />
            </g>
            <path
              d={`M -30 -1 Q 0 ${(-20 + lidClose * 36).toFixed(1)} 30 -1 L 30 -25 L -30 -25 Z`}
              fill="#B99178"
            />
            <path
              d={`M -28 1 Q 0 ${(-16 + lidClose * 30).toFixed(1)} 28 1`}
              fill="none"
              stroke="#1C191A"
              strokeWidth="4"
              strokeLinecap="round"
            />
          </g>

          {/* Right Eye */}
          <g transform="translate(1046, 462)">
            <ellipse cx="0" cy="3" rx="34" ry="20" fill="#5D4438" opacity="0.25" />
            <path d="M -27 1 C -16 -14, 16 -14, 27 1 C 16 14, -16 14, -27 1 Z" fill="#F4F1EB" />
            <g transform={`translate(${(pose.gazeX * 10).toFixed(1)}, ${(pose.gazeY * 6).toFixed(1)})`}>
              <circle cx="0" cy="1" r="12.5" fill={`url(#${prefix}_engIris)`} />
              <circle cx="0" cy="1" r="6" fill="#101418" />
              <circle cx="-4" cy="-4" r="3.4" fill="#FFF4D8" opacity="0.95" />
              <circle cx="4" cy="3" r="1.6" fill="#9FD6F5" opacity="0.7" />
            </g>
            <path
              d={`M -30 -1 Q 0 ${(-20 + lidClose * 36).toFixed(1)} 30 -1 L 30 -25 L -30 -25 Z`}
              fill="#D5A683"
            />
            <path
              d={`M -28 1 Q 0 ${(-16 + lidClose * 30).toFixed(1)} 28 1`}
              fill="none"
              stroke="#1C191A"
              strokeWidth="4"
              strokeLinecap="round"
            />
          </g>

          {/* Expressive Eyebrows */}
          <path
            d={`M 892 ${(426 + browY).toFixed(1)} Q 928 ${(414 + browY).toFixed(1)} 962 ${(426 + browY).toFixed(1)}`}
            fill="none"
            stroke="#2B231F"
            strokeWidth="7.5"
            strokeLinecap="round"
          />
          <path
            d={`M 1012 ${(426 + browY).toFixed(1)} Q 1046 ${(414 + browY).toFixed(1)} 1082 ${(426 + browY).toFixed(1)}`}
            fill="none"
            stroke="#2B231F"
            strokeWidth="7.5"
            strokeLinecap="round"
          />

        {/* Sculpted Nose with Rembrandt Shadow Plane & Warm Rim */}
          <path
            d={`M 986 446 L ${(1004 + turn * 10).toFixed(1)} 534 L 976 544 L 976 454 Z`}
            fill="#825E4C"
            opacity="0.38"
          />
          <path
            d={`M 966 534 C 976 544, ${(996 + turn * 8).toFixed(1)} 544, ${(1008 + turn * 10).toFixed(1)} 534`}
            fill="none"
            stroke="#5E4032"
            strokeWidth="3.2"
            strokeLinecap="round"
          />
          <path
            d={`M 992 454 L ${(997 + turn * 8).toFixed(1)} 524`}
            stroke="#FFE5C2"
            strokeWidth="5"
            strokeLinecap="round"
            opacity="0.52"
          />
          {/* Subtle cheekbone shadow & cross-hatch depth */}
          <path
            d="M 852 490 C 874 510, 892 558, 912 608 C 884 592, 864 554, 852 490 Z"
            fill={`url(#${prefix}_hatchShadow)`}
          />

          {/* Calm Thoughtful Closed Mouth (NO lip-sync) */}
          <path
            d="M 952 586 Q 988 591 1024 585"
            fill="none"
            stroke="#593B31"
            strokeWidth="3.8"
            strokeLinecap="round"
          />
          <path d="M 968 601 Q 988 606 1008 601" fill="none" stroke="#8A6554" strokeWidth="3.4" opacity="0.48" />

          {/* Architectural Thin-Frame Glasses with Gliding Lens Reflection */}
          <g>
            <rect
              x="882"
              y="436"
              width="90"
              height="54"
              rx="10"
              fill={`url(#${prefix}_lensGlint)`}
              stroke="#202830"
              strokeWidth="4.2"
            />
            <rect
              x="1002"
              y="436"
              width="90"
              height="54"
              rx="10"
              fill={`url(#${prefix}_lensGlint)`}
              stroke="#202830"
              strokeWidth="4.2"
            />
            <path d="M 972 458 Q 987 451 1002 458" fill="none" stroke="#202830" strokeWidth="4.2" />
            {/* Gliding specular reflection streak across lenses */}
            <path
              d={`M ${(898 + turn * 16).toFixed(1)} 484 L ${(924 + turn * 16).toFixed(1)} 442`}
              stroke="#FFF2D6"
              strokeWidth="6"
              opacity="0.28"
              strokeLinecap="round"
            />
            <path
              d={`M ${(1022 + turn * 16).toFixed(1)} 484 L ${(1048 + turn * 16).toFixed(1)} 442`}
              stroke="#FFF2D6"
              strokeWidth="6"
              opacity="0.28"
              strokeLinecap="round"
            />
          </g>
        </g>

        {/* Sculpted Parted Hair with Cool-Cyan & Warm-Amber Rim Highlights */}
        <path
          d="M 838 394 C 836 300, 916 250, 1018 258 C 1094 264, 1144 316, 1138 392 C 1100 342, 1034 314, 962 326 C 912 334, 872 362, 838 394 Z"
          fill="#2E2622"
        />
        <path
          d="M 852 346 C 884 282, 956 260, 1022 268"
          fill="none"
          stroke="#8AD2F4"
          strokeWidth="5"
          strokeLinecap="round"
          opacity="0.52"
        />
        <path
          d="M 1054 276 C 1106 296, 1132 334, 1134 382"
          fill="none"
          stroke="#FFCF8B"
          strokeWidth="5"
          strokeLinecap="round"
          opacity="0.58"
        />
      </g>

      {/* === FOREGROUND ARTICULATED HAND HOLDING GENERIC KEYPAD HANDSET PROTOTYPE === */}
      <g
        transform={`translate(1135, ${(820 + pose.handLiftY).toFixed(2)}) rotate(${pose.handTiltDeg.toFixed(2)})`}
      >
        {/* Generic Matte-Charcoal Late-1990s Mobile Phone Prototype (Zero brand logos) */}
        <g transform="translate(-45, -140) rotate(-14)">
          <rect
            x="0"
            y="0"
            width="92"
            height="218"
            rx="24"
            fill="#272D36"
            stroke="#10141A"
            strokeWidth="3.5"
          />
          {/* Subtle warm tungsten metallic bevel */}
          <rect
            x="4"
            y="4"
            width="84"
            height="210"
            rx="20"
            fill="none"
            stroke="#9CB0C2"
            strokeWidth="1.5"
            opacity="0.35"
          />
          {/* Earpiece */}
          <rect x="33" y="16" width="26" height="5" rx="2.5" fill="#12161C" />
          {/* Backlit Monochrome Sage-Green LCD Screen */}
          <rect
            x="14"
            y="34"
            width="64"
            height="56"
            rx="6"
            fill="#87A97C"
            stroke="#1A241A"
            strokeWidth="2.5"
          />
          {/* Subtle LCD signal bars & minimalist grid */}
          <rect x="20" y="42" width="4" height="10" fill="#2A3E24" opacity="0.7" />
          <rect x="26" y="40" width="4" height="12" fill="#2A3E24" opacity="0.7" />
          <rect x="32" y="38" width="4" height="14" fill="#2A3E24" opacity="0.7" />
          <line x1="20" y1="68" x2="70" y2="68" stroke="#2A3E24" strokeWidth="2" opacity="0.5" />
          {/* Tactile Keypad Buttons */}
          {[0, 1, 2, 3].map((row) =>
            [0, 1, 2].map((col) => (
              <rect
                key={`${row}_${col}`}
                x={16 + col * 21}
                y={110 + row * 22}
                width="16"
                height="13"
                rx="4"
                fill="#404A58"
                stroke="#181D24"
                strokeWidth="1.5"
              />
            ))
          )}
        </g>

        {/* Articulated Realistic Fingers Wrapping Around Handset */}
        <path
          d="M 10 -20 C 48 -42, 86 -20, 92 42 L 106 240 L -18 240 L -10 56 C -14 14, -8 -8, 10 -20 Z"
          fill="#DFB18D"
        />
        {/* Articulated curled thumb resting against left edge of handset */}
        <path
          d="M -24 -12 C -50 -24, -64 -8, -56 12 C -48 28, -22 30, 0 18 Z"
          fill="#ECC19C"
          stroke="#6A4531"
          strokeWidth="2"
        />
        {/* 3 fingers gripping right edge */}
        {[-68, -38, -8].map((fy, i) => (
          <rect
            key={i}
            x={26}
            y={fy}
            width={44 - i * 3}
            height={22}
            rx={10}
            fill={i === 0 ? "#EBC09B" : "#D5A47F"}
            stroke="#6C4834"
            strokeWidth="1.8"
          />
        ))}
      </g>
    </g>
  );
};
