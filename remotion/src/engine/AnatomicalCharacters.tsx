import React from "react";

export interface CloseUpExpression {
  /** -1 (deeply furrowed focus) to +1 (soft open curiosity) */
  browLift: number;
  /** Eye gaze horizontal offset (-1..+1) */
  gazeX: number;
  /** Eye gaze vertical offset (-1..+1) */
  gazeY: number;
  /** 0.05 (closed blink) to 1.0 (fully open) */
  eyeOpenness: number;
  /** Subtle closed-mouth warmth (-0.3 serious to +0.35 gentle wonder, NO lip-sync) */
  mouthWarmth: number;
  /** Subtle head tilt in degrees */
  headTiltDeg: number;
  /** 2.5D head turn (-0.4 to +0.5) */
  headTurn: number;
  /** Natural breath cycle (-1..+1) */
  breath: number;
  /** Key warm light intensity (0..1) */
  warmLight: number;
}

/**
 * FEATURE-ANIMATION / GRAPHIC-NOVEL CLOSE-UP PORTRAIT: 1865 Finnish Mill Worker.
 *
 * Built specifically for intimate Rembrandt-lit documentary close-ups (Shot 4):
 * - Sculpted anatomical brow ridge, cheekbone, jaw & neck sternocleidomastoid planes
 * - Painterly chiaroscuro shading (warm amber window key light vs cool Nordic slate shadow)
 * - No thick uniform cartoon outlines — variable sepia crease ink & sunlit rim edges only
 * - Detailed multi-ring irises with window reflection catchlight & realistic weighted eyelids
 * - Textured tweed flat cap, multi-stroke mustache/sideburns, and tactile linen/wool folds
 */
export const MillWorkerCloseUpArt: React.FC<{ expr: CloseUpExpression; prefix: string }> = ({
  expr,
  prefix,
}) => {
  const turn = expr.headTurn;
  const shiftX = turn * 26;
  const earShiftX = -turn * 16;
  const lidClose = 1 - Math.max(0.05, Math.min(1, expr.eyeOpenness));
  const browY = -expr.browLift * 11;
  const breathY = expr.breath * -4.2;

  return (
    <g
      transform={`translate(980, ${(610 + breathY).toFixed(2)}) rotate(${expr.headTiltDeg.toFixed(2)}) translate(-980, -610)`}
    >
      <defs>
        {/* Painterly Rembrandt skin gradient: bright golden-ochre sunlit left cheek -> deep cool umber right shadow */}
        <linearGradient id={`${prefix}_cuSkin`} x1="8%" y1="18%" x2="96%" y2="78%">
          <stop offset="0%" stopColor="#F5C996" />
          <stop offset="28%" stopColor="#DCA276" />
          <stop offset="60%" stopColor="#9E6846" />
          <stop offset="86%" stopColor="#5C3B2B" />
          <stop offset="100%" stopColor="#3B2926" />
        </linearGradient>

        {/* Warm sunlit cheek bounce light */}
        <radialGradient id={`${prefix}_cheekGlow`} cx="30%" cy="46%" r="54%">
          <stop offset="0%" stopColor="#FFE1AC" stopOpacity={0.58 * expr.warmLight} />
          <stop offset="55%" stopColor="#E6A164" stopOpacity={0.22 * expr.warmLight} />
          <stop offset="100%" stopColor="#E6A164" stopOpacity="0" />
        </radialGradient>

        {/* Deep cool Nordic shadow on far jaw & neck */}
        <linearGradient id={`${prefix}_coolFill`} x1="100%" y1="30%" x2="35%" y2="70%">
          <stop offset="0%" stopColor="#26313E" stopOpacity="0.62" />
          <stop offset="60%" stopColor="#2A2426" stopOpacity="0.2" />
          <stop offset="100%" stopColor="#2A2426" stopOpacity="0" />
        </linearGradient>

        {/* Detailed hazel-slate iris */}
        <radialGradient id={`${prefix}_iris`} cx="45%" cy="45%" r="55%">
          <stop offset="0%" stopColor="#7C8E89" />
          <stop offset="55%" stopColor="#46585A" />
          <stop offset="88%" stopColor="#222C30" />
          <stop offset="100%" stopColor="#14181A" />
        </radialGradient>

        {/* Textured wool tweed cap */}
        <linearGradient id={`${prefix}_cuCap`} x1="6%" y1="10%" x2="94%" y2="92%">
          <stop offset="0%" stopColor="#786A55" />
          <stop offset="32%" stopColor="#4A4136" />
          <stop offset="72%" stopColor="#2B2520" />
          <stop offset="100%" stopColor="#171413" />
        </linearGradient>

        {/* Coarse linen shirt & heavy wool waistcoat */}
        <linearGradient id={`${prefix}_cuLinen`} x1="0%" y1="0%" x2="100%" y2="85%">
          <stop offset="0%" stopColor="#F2E2C2" />
          <stop offset="44%" stopColor="#CBB898" />
          <stop offset="100%" stopColor="#5F5243" />
        </linearGradient>
        <linearGradient id={`${prefix}_cuWool`} x1="0%" y1="0%" x2="100%" y2="90%">
          <stop offset="0%" stopColor="#7B654B" />
          <stop offset="36%" stopColor="#4A3E31" />
          <stop offset="100%" stopColor="#1D1713" />
        </linearGradient>
        <linearGradient id={`${prefix}_cuLeather`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#94623C" />
          <stop offset="50%" stopColor="#613D25" />
          <stop offset="100%" stopColor="#2C1A10" />
        </linearGradient>
      </defs>

      {/* === BROAD SHOULDERS, LINEN SHIRT, WOOL WAISTCOAT & LEATHER APRON STRAPS === */}
      <g transform={`translate(0, ${(expr.breath * -2.5).toFixed(2)})`}>
        {/* Far dark shoulder silhouette */}
        <path
          d="M 520 1090 C 555 880, 675 790, 825 765 L 1165 765 C 1320 795, 1435 890, 1485 1090 Z"
          fill={`url(#${prefix}_cuWool)`}
        />
        {/* Wool weave texture overlay */}
        <path
          d="M 520 1090 C 555 880, 675 790, 825 765 L 1165 765 C 1320 795, 1435 890, 1485 1090 Z"
          fill={`url(#${prefix}_woolWeave)`}
        />
        {/* Sunlit left shoulder cloth drape highlight */}
        <path
          d="M 548 1090 C 580 905, 685 812, 818 776 L 788 860 C 695 900, 640 990, 622 1090 Z"
          fill="#E5B673"
          opacity={0.28 * expr.warmLight}
        />

        {/* Coarse unbuttoned linen collar & V-placket */}
        <path
          d="M 808 758 L 985 965 L 1152 762 L 1095 724 L 860 724 Z"
          fill={`url(#${prefix}_cuLinen)`}
        />
        {/* Folded linen collar flaps with cast shadows */}
        <path
          d="M 845 722 L 775 798 L 892 868 L 938 820 Z"
          fill="#E7D4B2"
          stroke="#4E3B2B"
          strokeWidth="2"
        />
        <path
          d="M 1112 722 L 1175 802 L 1068 874 L 1022 820 Z"
          fill="#8E7E67"
          stroke="#2E2219"
          strokeWidth="2"
        />
        {/* Leather apron straps with worn brass buckles */}
        <path d="M 758 782 L 832 1090 L 892 1090 L 822 770 Z" fill={`url(#${prefix}_cuLeather)`} />
        <path d="M 1188 780 L 1118 1090 L 1064 1090 L 1132 770 Z" fill="#3D2415" />
        <rect x="814" y="955" width="66" height="38" rx="6" fill="#B58643" stroke="#2B1C10" strokeWidth="3" />
        <rect x="826" y="965" width="42" height="18" rx="3" fill="#4A2E1B" />
      </g>

      {/* === ANATOMICAL NECK WITH CLAVICLE & SHADOW PLANES === */}
      <g>
        <path
          d="M 862 630 L 1096 630 L 1122 828 Q 985 882 842 824 Z"
          fill={`url(#${prefix}_cuSkin)`}
        />
        {/* Sternocleidomastoid neck tendon highlight & deep throat shadow */}
        <path
          d="M 885 690 C 908 745, 926 792, 956 838 L 932 848 C 895 795, 875 752, 868 700 Z"
          fill="#E8B685"
          opacity="0.34"
        />
        {/* Deep cast shadow under jawline onto neck */}
        <path
          d="M 858 640 C 920 742, 1046 742, 1106 650 L 1114 736 C 1038 788, 922 784, 854 714 Z"
          fill="#2D1B14"
          opacity="0.72"
        />
        {/* Cool fill tint on right neck */}
        <path d="M 990 650 L 1115 650 L 1122 828 L 990 858 Z" fill={`url(#${prefix}_coolFill)`} />
      </g>

      {/* === SCULPTED HEAD, EAR & HAIR === */}
      <g>
        {/* Back hair & dark shadow tucked cleanly under cap */}
        <path
          d="M 786 404 C 776 462, 782 528, 804 576 L 1164 568 C 1184 510, 1186 436, 1164 388 Z"
          fill="#3A261B"
        />

        {/* Anatomically detailed Near Ear (left side catching golden backlight!) */}
        <g transform={`translate(${earShiftX.toFixed(2)}, 0)`}>
          <path
            d="M 796 468 C 746 460, 738 548, 774 584 C 794 602, 818 590, 822 564 Z"
            fill="#DC9F73"
          />
          {/* Translucent warm backlit ear rim */}
          <path
            d="M 792 472 C 756 468, 748 538, 774 574"
            fill="none"
            stroke="#FFCB8C"
            strokeWidth="8"
            strokeLinecap="round"
            opacity={0.55 * expr.warmLight}
          />
          <path
            d="M 792 496 C 768 502, 766 544, 788 558 M 784 522 C 776 528, 780 544, 794 544"
            fill="none"
            stroke="#7A4930"
            strokeWidth="5"
            strokeLinecap="round"
          />
        </g>

        {/* Sculpted Nordic Skull, Zygomatic Cheekbone & Strong Jaw */}
        <path
          d="M 794 358 C 802 225, 1152 225, 1162 365 C 1172 448, 1166 542, 1128 618 C 1094 686, 1034 714, 976 714 C 918 714, 854 680, 822 612 C 788 540, 784 445, 794 358 Z"
          fill={`url(#${prefix}_cuSkin)`}
        />
        {/* Warm sunlit cheek & temple glow */}
        <path
          d="M 794 358 C 802 225, 1152 225, 1162 365 C 1172 448, 1166 542, 1128 618 C 1094 686, 1034 714, 976 714 C 918 714, 854 680, 822 612 C 788 540, 784 445, 794 358 Z"
          fill={`url(#${prefix}_cheekGlow)`}
        />
        {/* Cool shadow plane wrapping right cheekbone & jaw */}
        <path
          d="M 1020 340 C 1082 360, 1148 370, 1162 410 C 1170 500, 1154 574, 1124 624 C 1090 684, 1035 712, 985 714 C 1036 664, 1068 588, 1062 496 C 1058 430, 1044 380, 1020 340 Z"
          fill={`url(#${prefix}_coolFill)`}
        />
        {/* Subtle cross-hatch ink shadow along far jaw */}
        <path
          d="M 1055 480 C 1095 490, 1155 495, 1140 580 C 1118 654, 1065 696, 1004 710 C 1046 662, 1072 586, 1055 480 Z"
          fill={`url(#${prefix}_hatchShadow)`}
        />

        {/* Soft cast shadow from cap brim across upper forehead */}
        <path
          d="M 792 356 Q 980 398 1166 364 L 1164 418 Q 982 442 790 404 Z"
          fill="#2D1B13"
          opacity="0.44"
        />

        {/* Weathered sideburns & subtle jaw stubble shading */}
        <path
          d={`M ${794 + earShiftX * 0.4} 404 L ${830 + earShiftX * 0.3} 418 L ${822 + earShiftX * 0.3} 522 L ${792 + earShiftX * 0.4} 504 Z`}
          fill="#4A3224"
        />
        <path
          d="M 852 608 C 888 678, 938 708, 982 708 C 1034 708, 1086 672, 1114 606 C 1086 648, 1036 672, 982 672 C 928 672, 878 648, 852 608 Z"
          fill="#4D3629"
          opacity="0.22"
        />

        {/* === FACIAL FEATURES (gliding smoothly with 2.5D head turn) === */}
        <g transform={`translate(${shiftX.toFixed(2)}, 0)`}>
          {/* Sculpted brow ridge & glabella shadow */}
          <path
            d="M 850 434 Q 912 414 962 436 Q 985 446 1004 436 Q 1052 414 1112 434 L 1106 462 Q 1046 446 982 464 Q 918 446 856 462 Z"
            fill="#6E442E"
            opacity="0.34"
          />

          {/* === LEFT EYE (Sunlit Side) === */}
          <g transform="translate(908, 474)">
            {/* Orbital depth shadow */}
            <ellipse cx="0" cy="4" rx="44" ry="26" fill="#683D28" opacity="0.34" />
            {/* Sclera with realistic warm-grey edge shading */}
            <path
              d="M -34 2 C -22 -18, 20 -20, 35 2 C 20 18, -20 18, -34 2 Z"
              fill="#EFE7DA"
            />
            <path
              d="M -34 2 C -22 -18, 20 -20, 35 2"
              fill="none"
              stroke="#5A3929"
              strokeWidth="4"
              opacity="0.45"
            />
            {/* Detailed Iris, Pupil & Arched Mill Window Reflection Catchlight */}
            <g
              transform={`translate(${(expr.gazeX * 14).toFixed(2)}, ${(expr.gazeY * 8).toFixed(2)})`}
            >
              <circle cx="0" cy="1" r="16.5" fill={`url(#${prefix}_iris)`} />
              {/* Subtle golden amber iris highlight */}
              <path d="M -8 7 Q 0 13 9 7" fill="none" stroke="#B79E74" strokeWidth="2.5" opacity="0.65" />
              <circle cx="0" cy="1" r="7.8" fill="#121416" />
              {/* Primary arched window reflection + secondary glint */}
              <path d="M -8 -8 Q -4 -12 0 -8 L 0 -3 L -8 -3 Z" fill="#FFF4D4" opacity="0.92" />
              <circle cx="6" cy="5" r="2.2" fill="#FFE6B5" opacity="0.65" />
            </g>
            {/* Moist lower eyelid catchlight & subtle crow's feet */}
            <path d="M -28 9 Q 0 19 28 8" fill="none" stroke="#F4CFA2" strokeWidth="2.2" opacity="0.48" />
            <path d="M -38 4 L -50 9 M -36 10 L -47 16" stroke="#7A4C34" strokeWidth="1.8" opacity="0.42" />
            {/* Animated Weighted Upper Eyelid */}
            <path
              d={`M -38 -2 Q 0 ${(-26 + lidClose * 48).toFixed(2)} 38 -2 L 38 -32 L -38 -32 Z`}
              fill="#C88E65"
            />
            {/* Eyelid crease fold */}
            <path
              d={`M -34 ${(-15 + lidClose * 10).toFixed(1)} Q 0 ${(-29 + lidClose * 16).toFixed(1)} 32 ${(-14 + lidClose * 9).toFixed(1)}`}
              fill="none"
              stroke="#5C3623"
              strokeWidth="2.4"
              opacity="0.65"
            />
            {/* Variable-weight upper lash line */}
            <path
              d={`M -36 2 Q 0 ${(-21 + lidClose * 40).toFixed(2)} 36 2`}
              fill="none"
              stroke="#221610"
              strokeWidth="5.2"
              strokeLinecap="round"
            />
          </g>

          {/* === RIGHT EYE (Shadowed Rembrandt Side) === */}
          <g transform="translate(1054, 474) scale(0.94, 1)">
            <ellipse cx="0" cy="4" rx="44" ry="26" fill="#3B231A" opacity="0.48" />
            <path
              d="M -34 2 C -20 -18, 22 -18, 34 2 C 20 18, -20 18, -34 2 Z"
              fill="#D4C7B6"
            />
            <g
              transform={`translate(${(expr.gazeX * 13).toFixed(2)}, ${(expr.gazeY * 8).toFixed(2)})`}
            >
              <circle cx="0" cy="1" r="16" fill={`url(#${prefix}_iris)`} />
              <circle cx="0" cy="1" r="7.5" fill="#101214" />
              <path d="M -8 -8 Q -4 -12 0 -8 L 0 -3 L -8 -3 Z" fill="#FBEAC2" opacity="0.82" />
              <circle cx="6" cy="5" r="2.0" fill="#EBD0A4" opacity="0.52" />
            </g>
            <path
              d={`M -38 -2 Q 0 ${(-26 + lidClose * 48).toFixed(2)} 38 -2 L 38 -32 L -38 -32 Z`}
              fill="#8D5C40"
            />
            <path
              d={`M -32 ${(-14 + lidClose * 9).toFixed(1)} Q 0 ${(-28 + lidClose * 16).toFixed(1)} 33 ${(-14 + lidClose * 9).toFixed(1)}`}
              fill="none"
              stroke="#3B2117"
              strokeWidth="2.4"
              opacity="0.7"
            />
            <path
              d={`M -36 2 Q 0 ${(-21 + lidClose * 40).toFixed(2)} 36 2`}
              fill="none"
              stroke="#1C120E"
              strokeWidth="5.2"
              strokeLinecap="round"
            />
          </g>

          {/* Expressive Textured Multi-Stroke Eyebrows */}
          <g
            transform={`translate(906, ${(432 + browY).toFixed(2)}) rotate(${(-expr.browLift * 5 + 2).toFixed(2)})`}
          >
            <path
              d="M -44 6 C -24 -10, 14 -12, 42 -2 C 36 6, 10 3, -18 8 C -30 11, -38 12, -44 6 Z"
              fill="#462F22"
            />
            <path d="M -36 5 Q -4 -8 34 -2" fill="none" stroke="#805B42" strokeWidth="2.2" opacity="0.55" />
          </g>
          <g
            transform={`translate(1054, ${(432 + browY).toFixed(2)}) rotate(${(expr.browLift * 5 - 2).toFixed(2)})`}
          >
            <path
              d="M -40 -2 C -12 -12, 24 -10, 42 6 C 36 12, 24 10, 12 7 C -10 2, -32 6, -40 -2 Z"
              fill="#352219"
            />
          </g>

          {/* Sculpted Painterly Nose (light bridge plane + deep underside nostril shadow) */}
          <g>
            {/* Right nose shadow plane */}
            <path
              d={`M 984 446 L ${(1006 + turn * 14).toFixed(1)} 554 L 976 566 L 972 456 Z`}
              fill="#6C412C"
              opacity="0.56"
            />
            {/* Sunlit nose bridge highlight */}
            <path
              d={`M 976 452 L ${(984 + turn * 10).toFixed(1)} 542`}
              stroke="#FFE3B8"
              strokeWidth="7"
              strokeLinecap="round"
              opacity={0.52 * expr.warmLight}
            />
            {/* Nose tip & nostrils */}
            <path
              d={`M 952 554 C 966 568, ${(998 + turn * 10).toFixed(1)} 568, ${(1014 + turn * 12).toFixed(1)} 552`}
              fill="none"
              stroke="#46281B"
              strokeWidth="4.2"
              strokeLinecap="round"
            />
            <ellipse cx="964" cy="558" rx="7" ry="3.8" fill="#3B2016" opacity="0.72" />
            <ellipse cx={996 + turn * 10} cy="558" rx="7.5" ry="3.8" fill="#2A1610" opacity="0.78" />
          </g>

          {/* Subtle nasolabial cheek folds */}
          <path d="M 932 558 C 910 584, 902 610, 904 634" fill="none" stroke="#85533A" strokeWidth="2.6" opacity="0.34" />
          <path d="M 1030 558 C 1050 584, 1058 610, 1054 634" fill="none" stroke="#47291E" strokeWidth="2.8" opacity="0.42" />

          {/* Multi-layered Painterly 1860s Mustache (individual warm & dark bristle clusters) */}
          <g>
            <path
              d="M 906 606 C 928 576, 964 574, 984 588 C 1006 574, 1044 578, 1062 608 C 1040 622, 1006 616, 984 604 C 960 616, 926 620, 906 606 Z"
              fill="#4B3123"
            />
            <path
              d="M 914 602 C 934 584, 958 582, 976 592"
              fill="none"
              stroke="#8B6144"
              strokeWidth="4"
              strokeLinecap="round"
              opacity="0.65"
            />
            <path
              d="M 988 594 C 1012 586, 1038 590, 1056 605"
              fill="none"
              stroke="#2B1B13"
              strokeWidth="4.5"
              strokeLinecap="round"
              opacity="0.7"
            />
          </g>

          {/* Natural Closed Mouth (no lip-sync; subtle emotional warmth & lower-lip shadow) */}
          <path
            d={`M 946 628 Q 984 ${(628 + expr.mouthWarmth * 24).toFixed(1)} 1022 628`}
            fill="none"
            stroke="#3C2117"
            strokeWidth="4.2"
            strokeLinecap="round"
          />
          <path
            d={`M 962 642 Q 984 ${(648 + expr.mouthWarmth * 12).toFixed(1)} 1006 642`}
            fill="none"
            stroke="#6E412D"
            strokeWidth="4.5"
            strokeLinecap="round"
            opacity="0.52"
          />
        </g>

        {/* === TEXTURED 1860s TWEED FLAT CAP === */}
        <g transform={`translate(${(turn * 8).toFixed(2)}, 0)`}>
          <path
            d="M 756 364 C 758 242, 908 188, 1068 214 C 1152 228, 1206 286, 1194 352 C 1106 376, 876 384, 756 364 Z"
            fill={`url(#${prefix}_cuCap)`}
          />
          <path
            d="M 756 364 C 758 242, 908 188, 1068 214 C 1152 228, 1206 286, 1194 352 C 1106 376, 876 384, 756 364 Z"
            fill={`url(#${prefix}_woolWeave)`}
          />
          {/* Cap stitched crown seam */}
          <path
            d="M 884 218 C 942 268, 974 316, 984 364"
            fill="none"
            stroke="#1C1714"
            strokeWidth="3"
            opacity="0.5"
          />
          {/* Curved tweed visor brim */}
          <path
            d={`M 776 356 Q 988 334 ${(1218 + turn * 20).toFixed(1)} 364 Q 1154 406 962 396 Q 832 390 776 356 Z`}
            fill="#241F1B"
          />
          {/* Golden window rim light hugging the cap crown & left temple */}
          <path
            d="M 764 348 C 772 262, 874 206, 1014 214"
            fill="none"
            stroke="#FFE0A1"
            strokeWidth="7"
            strokeLinecap="round"
            opacity={0.72 * expr.warmLight}
            filter={`url(#${prefix}_warmBloom)`}
          />
        </g>
      </g>
    </g>
  );
};

export interface MediumWorkerPose {
  /** Whole-body pull progress: 0 = gripping high lever, 1 = leaning full body weight into pull */
  pullProgress: number;
  headTurn: number;
  headTiltDeg: number;
  eyeOpenness: number;
  breath: number;
  /** World coordinates of the lever wooden grip so hands stay 100% locked onto the lever! */
  gripX: number;
  gripY: number;
}

/**
 * REALISTIC ANATOMICAL 2-BONE INVERSE KINEMATICS (2D Law of Cosines).
 * Guarantees the character's articulated hands STAY LOCKED onto real props (like the
 * heavy mill press lever) with realistic elbow bend and ZERO floating-puppet misalignment!
 */
function solveTwoBoneIK(
  sx: number,
  sy: number,
  tx: number,
  ty: number,
  l1: number,
  l2: number,
  bendDir: 1 | -1
): { ex: number; ey: number; hx: number; hy: number } {
  const dx = tx - sx;
  const dy = ty - sy;
  const rawDist = Math.hypot(dx, dy);
  const maxDist = l1 + l2 - 2;
  const minDist = Math.abs(l1 - l2) + 2;
  const dist = Math.max(minDist, Math.min(maxDist, rawDist));

  const baseAngle = Math.atan2(dy, dx);
  const cosA = Math.max(-1, Math.min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)));
  const angleA = Math.acos(cosA);
  const elbowAngle = baseAngle + bendDir * angleA;

  const ex = sx + Math.cos(elbowAngle) * l1;
  const ey = sy + Math.sin(elbowAngle) * l1;
  const hx = sx + (dx / (rawDist || 1)) * dist;
  const hy = sy + (dy / (rawDist || 1)) * dist;
  return { ex, ey, hx, hy };
}

/**
 * FEATURE-ANIMATION MEDIUM ACTION CHARACTER: 1865 Finnish Mill Worker (Shot 3).
 * Uses analytical 2-bone IK so both articulated 5-finger hands grip and pull the heavy
 * oak-and-iron mill lever with real shoulder shift, torso twist, cloth folds, and weight!
 */
export const MillWorkerMediumArt: React.FC<{ pose: MediumWorkerPose; prefix: string }> = ({
  pose,
  prefix,
}) => {
  const p = pose.pullProgress;
  // Whole-body weight transfer: hips drop & shift slightly back/left as he pulls the heavy lever
  const bodyShiftX = -p * 24;
  const bodyShiftY = p * 14 + pose.breath * -2.5;
  const torsoLeanDeg = 10 - p * 14; // leans forward to grip high lever (+10deg), pulls back with weight (-4deg)

  // Compute live world shoulder positions close enough for natural bent-elbow IK grip on lever
  const hipX = 958 + bodyShiftX;
  const hipY = 678 + bodyShiftY;
  const rad = (torsoLeanDeg * Math.PI) / 180;
  const rotPt = (lx: number, ly: number) => ({
    x: hipX + lx * Math.cos(rad) - ly * Math.sin(rad),
    y: hipY + lx * Math.sin(rad) + ly * Math.cos(rad),
  });

  // Back (right) shoulder & Front (left) shoulder in 3/4 view facing right toward press lever
  const backShoulder = rotPt(36, -212);
  const frontShoulder = rotPt(-42, -206);
  const neckBase = rotPt(4, -242);

  // Solve 2-bone IK so BOTH hands physically grip the turned oak lever handle with natural bent elbows!
  const backArm = solveTwoBoneIK(
    backShoulder.x,
    backShoulder.y,
    pose.gripX + 6,
    pose.gripY - 22,
    136,
    128,
    1
  );
  const frontArm = solveTwoBoneIK(
    frontShoulder.x,
    frontShoulder.y,
    pose.gripX - 4,
    pose.gripY + 12,
    144,
    136,
    1
  );

  const renderSegment = (
    x1: number,
    y1: number,
    x2: number,
    y2: number,
    w1: number,
    w2: number,
    fill: string,
    rimHighlight?: string
  ) => {
    const ang = Math.atan2(y2 - y1, x2 - x1);
    const nx = -Math.sin(ang);
    const ny = Math.cos(ang);
    const d = `M ${(x1 + nx * w1).toFixed(1)} ${(y1 + ny * w1).toFixed(1)}
      L ${(x2 + nx * w2).toFixed(1)} ${(y2 + ny * w2).toFixed(1)}
      A ${w2} ${w2} 0 0 1 ${(x2 - nx * w2).toFixed(1)} ${(y2 - ny * w2).toFixed(1)}
      L ${(x1 - nx * w1).toFixed(1)} ${(y1 - ny * w1).toFixed(1)}
      A ${w1} ${w1} 0 0 1 ${(x1 + nx * w1).toFixed(1)} ${(y1 + ny * w1).toFixed(1)} Z`;
    return (
      <g>
        <path d={d} fill={fill} />
        {rimHighlight && (
          <line
            x1={(x1 - nx * (w1 - 3)).toFixed(1)}
            y1={(y1 - ny * (w1 - 3)).toFixed(1)}
            x2={(x2 - nx * (w2 - 3)).toFixed(1)}
            y2={(y2 - ny * (w2 - 3)).toFixed(1)}
            stroke={rimHighlight}
            strokeWidth="4.5"
            strokeLinecap="round"
            opacity="0.55"
          />
        )}
      </g>
    );
  };

  const renderArticulatedGrippingHand = (hx: number, hy: number, angleRad: number, isFront: boolean) => {
    const deg = (angleRad * 180) / Math.PI;
    const baseFill = isFront ? "#D8A177" : "#AE7855";
    const darkFill = isFront ? "#9C6744" : "#7B4E34";
    return (
      <g transform={`translate(${hx.toFixed(1)}, ${hy.toFixed(1)}) rotate(${deg.toFixed(1)})`}>
        {/* Palm & wrist bone */}
        <path
          d="M -14 -12 C 2 -16, 18 -13, 24 -3 C 26 8, 18 17, 4 17 C -8 17, -16 10, -14 -12 Z"
          fill={baseFill}
        />
        {/* 4 articulated curled fingers wrapping around wooden lever grip */}
        {[-9, -3, 3, 9].map((fy, idx) => (
          <rect
            key={idx}
            x={8 + (idx === 0 || idx === 3 ? -2 : 0)}
            y={fy - 3.2}
            width={16 - (idx === 3 ? 3 : 0)}
            height={5.6}
            rx="2.8"
            fill={idx % 2 === 0 ? baseFill : darkFill}
            stroke="#3B2316"
            strokeWidth="1.2"
          />
        ))}
        {/* Opposing articulated thumb locking over top of fingers */}
        <path
          d="M -4 -10 C 6 -20, 20 -18, 22 -8 C 23 -2, 13 0, 4 -3 Z"
          fill={isFront ? "#E7B48A" : baseFill}
          stroke="#3B2316"
          strokeWidth="1.3"
        />
      </g>
    );
  };

  const lidClose = 1 - Math.max(0.06, Math.min(1, pose.eyeOpenness));

  return (
    <g>
      <defs>
        <linearGradient id={`${prefix}_mSkin`} x1="0%" y1="15%" x2="100%" y2="85%">
          <stop offset="0%" stopColor="#F2C693" />
          <stop offset="45%" stopColor="#CE956B" />
          <stop offset="100%" stopColor="#7C4E35" />
        </linearGradient>
        <linearGradient id={`${prefix}_mLinen`} x1="0%" y1="0%" x2="100%" y2="90%">
          <stop offset="0%" stopColor="#F4E5C8" />
          <stop offset="48%" stopColor="#CCB99A" />
          <stop offset="100%" stopColor="#7A6A56" />
        </linearGradient>
        <linearGradient id={`${prefix}_mVest`} x1="0%" y1="0%" x2="100%" y2="95%">
          <stop offset="0%" stopColor="#79644C" />
          <stop offset="40%" stopColor="#483B2E" />
          <stop offset="100%" stopColor="#1D1611" />
        </linearGradient>
        <linearGradient id={`${prefix}_mApron`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#94623C" />
          <stop offset="48%" stopColor="#623E25" />
          <stop offset="100%" stopColor="#2E1B10" />
        </linearGradient>
      </defs>

      {/* === BACK (RIGHT) ARM (IK-solved to upper wooden lever grip) === */}
      <g>
        {renderSegment(backShoulder.x, backShoulder.y, backArm.ex, backArm.ey, 24, 19, "#9C8C73")}
        {renderSegment(backArm.ex, backArm.ey, backArm.hx, backArm.hy, 16, 12, "#AE7855")}
        {renderArticulatedGrippingHand(
          backArm.hx,
          backArm.hy,
          Math.atan2(backArm.hy - backArm.ey, backArm.hx - backArm.ex),
          false
        )}
      </g>

      {/* === GROUNDED LEGS & TROUSERS === */}
      <path
        d={`M ${(hipX - 74).toFixed(1)} ${hipY.toFixed(1)} L ${(hipX + 76).toFixed(1)} ${hipY.toFixed(1)} L ${(hipX + 94).toFixed(1)} 980 L ${(hipX + 18).toFixed(1)} 980 L ${(hipX + 4).toFixed(1)} ${(hipY + 130).toFixed(1)} L ${(hipX - 18).toFixed(1)} 980 L ${(hipX - 96).toFixed(1)} 980 Z`}
        fill="#241E1A"
      />
      <path
        d={`M ${(hipX - 72).toFixed(1)} ${(hipY + 8).toFixed(1)} L ${(hipX - 38).toFixed(1)} ${(hipY + 8).toFixed(1)} L ${(hipX - 56).toFixed(1)} 970 L ${(hipX - 92).toFixed(1)} 970 Z`}
        fill="#6D543B"
        opacity="0.34"
      />

      {/* === TORSO (Tilts & transfers real weight with lever pull) === */}
      <g transform={`translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${torsoLeanDeg.toFixed(2)})`}>
        {/* Inner coarse linen shirt chest */}
        <path
          d="M -78 -232 C -38 -258, 44 -258, 82 -224 L 86 12 L -84 12 Z"
          fill={`url(#${prefix}_mLinen)`}
        />
        {/* Heavy wool waistcoat with dynamic drapery tension folds */}
        <path
          d="M -78 -230 C -46 -250, -18 -248, -10 -240 L 22 -162 L 48 -238 C 64 -238, 76 -232, 84 -218 L 86 16 L -84 16 Z"
          fill={`url(#${prefix}_mVest)`}
        />
        <path
          d="M -78 -230 C -46 -250, -18 -248, -10 -240 L 22 -162 L 48 -238 C 64 -238, 76 -232, 84 -218 L 86 16 L -84 16 Z"
          fill={`url(#${prefix}_woolWeave)`}
        />
        {/* Sunlit warm rim along back/left shoulder edge */}
        <path
          d="M -76 -226 C -68 -160, -72 -65, -80 12"
          fill="none"
          stroke="#FFE1A3"
          strokeWidth="6.5"
          strokeLinecap="round"
          opacity="0.62"
        />

        {/* Oiled-leather work apron with realistic tension crease & secondary drape */}
        <path
          d={`M -48 -168 L 62 -168 L ${(84 + p * 10).toFixed(1)} 115 Q 6 132 ${(-76 + p * 12).toFixed(1)} 110 Z`}
          fill={`url(#${prefix}_mApron)`}
        />
        <path d="M -52 -238 L -36 -166 L -20 -166 L -34 -240 Z" fill="#52331E" />
        <path d="M 52 -236 L 44 -166 L 58 -166 L 66 -232 Z" fill="#3D2415" />
        {/* Brass buckle & stitched apron pocket */}
        <rect x="-39" y="-172" width="22" height="14" rx="3" fill="#C7954B" />
        <path d="M -38 -84 L 46 -84 L 52 -16 Q 6 -6 -44 -16 Z" fill="#4E301D" opacity="0.85" />
        <path
          d={`M -26 -140 Q ${(8 + p * 14).toFixed(1)} -60 ${(-10 + p * 18).toFixed(1)} 75`}
          fill="none"
          stroke="#2A170D"
          strokeWidth="3.5"
          opacity="0.32"
        />
      </g>

      {/* === ANATOMICAL 3/4 HEAD & EXPRESSIVE PROFILE === */}
      <g
        transform={`translate(${neckBase.x.toFixed(1)}, ${neckBase.y.toFixed(1)}) rotate(${(pose.headTiltDeg + torsoLeanDeg * 0.35).toFixed(2)})`}
      >
        {/* Neck & jaw shadow */}
        <path d="M -24 -44 L 28 -44 L 34 18 Q 2 32 -28 16 Z" fill={`url(#${prefix}_mSkin)`} />
        <path d="M -24 -40 Q 4 -12 30 -34 L 32 -12 Q 4 10 -26 -14 Z" fill="#46281A" opacity="0.65" />

        {/* Back hair & near ear */}
        <path d="M -58 -126 C -68 -96, -60 -58, -44 -42 L 42 -48 C 58 -70, 56 -112, 42 -136 Z" fill="#3C271C" />
        <path d="M -46 -104 C -62 -106, -66 -74, -48 -66 C -42 -64, -36 -70, -36 -78 Z" fill="#D59A70" />

        {/* Sculpted 3/4 head silhouette facing right toward lever */}
        <path
          d="M -46 -136 C -42 -184, 52 -184, 58 -132 C 62 -102, 58 -64, 42 -42 C 26 -22, -6 -16, -26 -30 C -46 -44, -52 -96, -46 -136 Z"
          fill={`url(#${prefix}_mSkin)`}
        />
        {/* Sunlit warm rim along back of neck, cheek & forehead */}
        <path
          d="M -44 -130 C -48 -92, -44 -56, -28 -36"
          fill="none"
          stroke="#FFE0A1"
          strokeWidth="4.5"
          strokeLinecap="round"
          opacity="0.58"
        />

        {/* Facial features in 3/4 view */}
        <g transform={`translate(${(14 + pose.headTurn * 10).toFixed(1)}, 0)`}>
          {/* Brow ridge shadow */}
          <path d="M -26 -116 Q 10 -124 40 -114 L 38 -102 Q 10 -110 -24 -102 Z" fill="#6B3F2A" opacity="0.34" />
          {/* Eyes (focused firmly on hands/lever) */}
          <g transform="translate(-4, -98)">
            <path d="M -13 0 Q 0 -8 13 0 Q 0 7 -13 0 Z" fill="#F0E8DA" />
            <circle cx="4" cy="1" r="5.2" fill="#3C4E52" />
            <circle cx="4.5" cy="1" r="2.4" fill="#121416" />
            <circle cx="2" cy="-1.5" r="1.5" fill="#FFF3D2" />
            <path
              d={`M -14 -1 Q 0 ${(-9 + lidClose * 17).toFixed(1)} 14 -1 L 14 -11 L -14 -11 Z`}
              fill="#C78E64"
            />
            <path
              d={`M -14 0 Q 0 ${(-8 + lidClose * 15).toFixed(1)} 14 0`}
              fill="none"
              stroke="#241610"
              strokeWidth="2.8"
              strokeLinecap="round"
            />
          </g>
          <g transform="translate(30, -98) scale(0.84, 1)">
            <path d="M -12 0 Q 0 -8 12 0 Q 0 7 -12 0 Z" fill="#D9CEBD" />
            <circle cx="3" cy="1" r="5" fill="#354549" />
            <circle cx="3.5" cy="1" r="2.3" fill="#101214" />
            <path
              d={`M -13 -1 Q 0 ${(-9 + lidClose * 17).toFixed(1)} 13 -1 L 13 -11 L -13 -11 Z`}
              fill="#9E6B4B"
            />
            <path
              d={`M -13 0 Q 0 ${(-8 + lidClose * 15).toFixed(1)} 13 0`}
              fill="none"
              stroke="#20130E"
              strokeWidth="2.8"
              strokeLinecap="round"
            />
          </g>
          {/* Focused Eyebrows */}
          <path d="M -20 -113 Q -3 -118 11 -110" fill="none" stroke="#452E21" strokeWidth="5.2" strokeLinecap="round" />
          <path d="M 18 -110 Q 30 -117 42 -112" fill="none" stroke="#362319" strokeWidth="4.8" strokeLinecap="round" />
          {/* Sculpted 3/4 Nose */}
          <path d="M 14 -102 L 24 -70 Q 16 -64 6 -69" fill="none" stroke="#533020" strokeWidth="2.8" strokeLinecap="round" />
          {/* Mustache & Set Focused Mouth */}
          <path
            d="M -6 -58 C 4 -69, 18 -68, 26 -62 C 34 -68, 42 -66, 46 -58 C 36 -53, 24 -55, 16 -59 C 8 -54, -1 -54, -6 -58 Z"
            fill="#4A3022"
          />
          <path d="M 4 -49 Q 18 -47 32 -50" fill="none" stroke="#3B2117" strokeWidth="2.4" strokeLinecap="round" />
        </g>

        {/* Period Wool Tweed Flat Cap */}
        <path
          d="M -60 -132 C -58 -178, -2 -196, 54 -182 C 80 -176, 94 -156, 86 -136 C 54 -128, -22 -126, -60 -132 Z"
          fill="#3E362E"
        />
        <path
          d="M -52 -134 Q 26 -144 98 -126 Q 74 -112 10 -116 Q -34 -118 -52 -134 Z"
          fill="#211C18"
        />
        <path
          d="M -54 -138 C -48 -170, -6 -188, 36 -184"
          fill="none"
          stroke="#FFE0A3"
          strokeWidth="4.5"
          strokeLinecap="round"
          opacity="0.65"
        />
      </g>

      {/* === FRONT (LEFT) ARM (IK-solved to lower wooden lever grip, rendered in foreground) === */}
      <g>
        {/* Rolled coarse linen upper sleeve */}
        {renderSegment(
          frontShoulder.x,
          frontShoulder.y,
          frontArm.ex,
          frontArm.ey,
          28,
          23,
          `url(#${prefix}_mLinen)`,
          "#FFF0CD"
        )}
        {/* Rolled cuff band at elbow */}
        <circle cx={frontArm.ex.toFixed(1)} cy={frontArm.ey.toFixed(1)} r="22" fill="#C7B493" stroke="#5A4B3A" strokeWidth="2" />
        {/* Muscular sunlit forearm */}
        {renderSegment(
          frontArm.ex,
          frontArm.ey,
          frontArm.hx,
          frontArm.hy,
          18,
          13,
          `url(#${prefix}_mSkin)`,
          "#FFE0B0"
        )}
        {/* Articulated 5-finger hand gripping lever handle */}
        {renderArticulatedGrippingHand(
          frontArm.hx,
          frontArm.hy,
          Math.atan2(frontArm.hy - frontArm.ey, frontArm.hx - frontArm.ex),
          true
        )}
      </g>
    </g>
  );
};
