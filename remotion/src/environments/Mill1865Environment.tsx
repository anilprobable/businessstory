import React from "react";

interface TimeProps {
  timeSec: number;
}

interface WorkbenchProps {
  timeSec: number;
  /** Mechanical press lever rotation in degrees (0 = resting, 24 = engaged by worker) */
  leverAngleDeg: number;
  /** 0..1 puff intensity triggered when worker engages the pulp press */
  dustBurst: number;
}

/**
 * PLANE 1 (Depth 0.22): Distant 1860s Nordic dawn sky, Finnish pine silhouettes & drifting river mist.
 * Seen through the tall arched factory windows of the wood pulp mill.
 */
export const MillExteriorPlane: React.FC<TimeProps> = ({ timeSec }) => {
  const mistShiftA = (timeSec * 14) % 420;
  const mistShiftB = (timeSec * 9) % 380;

  return (
    <svg viewBox="0 0 1920 1080" width="1920" height="1080" style={{ display: "block" }}>
      <defs>
        <linearGradient id="nordicSky" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#263B52" />
          <stop offset="38%" stopColor="#4F6B7E" />
          <stop offset="72%" stopColor="#C9A87A" />
          <stop offset="100%" stopColor="#F2D196" />
        </linearGradient>
        <radialGradient id="morningSunGlow" cx="28%" cy="46%" r="42%">
          <stop offset="0%" stopColor="#FFF4D1" stopOpacity="0.95" />
          <stop offset="45%" stopColor="#F2C879" stopOpacity="0.45" />
          <stop offset="100%" stopColor="#F2C879" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="mistBand" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#F8E7C2" stopOpacity="0" />
          <stop offset="50%" stopColor="#F8E7C2" stopOpacity="0.45" />
          <stop offset="100%" stopColor="#F8E7C2" stopOpacity="0" />
        </linearGradient>
      </defs>

      <rect width="1920" height="1080" fill="url(#nordicSky)" />
      <rect width="1920" height="1080" fill="url(#morningSunGlow)" />

      {/* Distant Finnish pine ridges */}
      <path
        d="M -80 610 L 60 540 L 120 565 L 210 495 L 290 545 L 380 485 L 470 540 L 580 500 L 690 555 L 820 490 L 950 545 L 1090 505 L 1220 560 L 1360 510 L 1540 555 L 1760 505 L 2000 560 L 2000 1080 L -80 1080 Z"
        fill="#394B57"
        opacity="0.72"
      />
      {/* Closer spruce treeline */}
      <path
        d="M -60 660 L 40 580 L 75 618 L 135 545 L 195 612 L 265 552 L 325 620 L 405 555 L 485 625 L 555 568 L 645 630 L 740 562 L 830 628 L 925 572 L 1040 635 L 1180 578 L 1320 640 L 1500 580 L 1720 635 L 2000 590 L 2000 1080 L -60 1080 Z"
        fill="#27343C"
        opacity="0.88"
      />

      {/* Drifting Nokianvirta morning river mist */}
      <g transform={`translate(${mistShiftA - 180}, 0)`} opacity="0.65">
        <ellipse cx="320" cy="560" rx="340" ry="44" fill="url(#mistBand)" />
        <ellipse cx="860" cy="595" rx="420" ry="52" fill="url(#mistBand)" />
      </g>
      <g transform={`translate(${-mistShiftB + 120}, 0)`} opacity="0.45">
        <ellipse cx="520" cy="630" rx="460" ry="48" fill="url(#mistBand)" />
      </g>
    </svg>
  );
};

/**
 * PLANE 2 (Depth 0.56): 1865 Mill stone-and-timber interior, tall arched windows,
 * rotating water-powered wooden/iron grindstone, moving leather drive belt, and rising pulp steam.
 */
export const MillBackInteriorPlane: React.FC<TimeProps> = ({ timeSec }) => {
  // Smooth continuous machinery motion (subtle natural speed)
  const mainWheelDeg = timeSec * 19;
  const upperPulleyDeg = timeSec * 36;
  const beltTravel = (timeSec * 62) % 36;

  // Deterministic rising steam wisps from the wet wood-pulp vat
  const steamWisps = [0, 1, 2, 3, 4, 5].map((i) => {
    const cycle = (timeSec * 0.28 + i * 0.17) % 1;
    const x = 445 + Math.sin(timeSec * 0.9 + i * 1.4) * 28 + i * 26;
    const y = 760 - cycle * 280;
    const scale = 0.65 + cycle * 1.15;
    const opacity = Math.sin(cycle * Math.PI) * 0.26;
    return { i, x, y, scale, opacity };
  });

  return (
    <svg viewBox="0 0 1920 1080" width="1920" height="1080" style={{ display: "block" }}>
      <defs>
        <linearGradient id="wallStone" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#3B3128" />
          <stop offset="48%" stopColor="#2A221C" />
          <stop offset="100%" stopColor="#1B1511" />
        </linearGradient>
        <linearGradient id="timberBeam" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#5C422B" />
          <stop offset="35%" stopColor="#3B291B" />
          <stop offset="100%" stopColor="#21160E" />
        </linearGradient>
        <linearGradient id="ironWheel" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#726557" />
          <stop offset="50%" stopColor="#463E36" />
          <stop offset="100%" stopColor="#26211D" />
        </linearGradient>
        <radialGradient id="steamPuff" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#F5E7CE" stopOpacity="0.7" />
          <stop offset="65%" stopColor="#E4D4B8" stopOpacity="0.24" />
          <stop offset="100%" stopColor="#E4D4B8" stopOpacity="0" />
        </radialGradient>
        {/* Wall cutout mask so the 2 tall arched windows reveal the Nordic exterior plane behind */}
        <mask id="millWindowCutout">
          <rect x="-240" y="-120" width="2400" height="1320" fill="white" />
          {/* Left grand arched window */}
          <path d="M 190 660 L 190 280 A 150 150 0 0 1 490 280 L 490 660 Z" fill="black" />
          {/* Center-left grand arched window */}
          <path d="M 600 640 L 600 280 A 145 145 0 0 1 890 280 L 890 640 Z" fill="black" />
        </mask>
      </defs>

      {/* Main interior stone & weathered plank wall with window cutouts (overscanned for parallax) */}
      <g mask="url(#millWindowCutout)">
        <rect x="-240" y="-120" width="2400" height="1320" fill="url(#wallStone)" />

        {/* Subtle masonry stonework & plank texture lines */}
        <g stroke="#18120E" strokeWidth="2" opacity="0.45">
          {[140, 220, 300, 380, 460, 540, 620, 700, 780, 860].map((y) => (
            <line key={y} x1="0" y1={y} x2="1920" y2={y} />
          ))}
          {[160, 410, 690, 980, 1210, 1460, 1690].map((x) => (
            <line key={x} x1={x} y1="0" x2={x} y2="1080" opacity="0.35" />
          ))}
        </g>

        {/* Warm window bounce light splashed across right interior wall */}
        <polygon
          points="900,260 1580,580 1580,960 900,720"
          fill="#C9924F"
          opacity="0.09"
        />

        {/* Heavy structural roof rafters & diagonal timber trusses */}
        <rect x="0" y="0" width="1920" height="68" fill="url(#timberBeam)" stroke="#140D08" strokeWidth="3" />
        <polygon points="0,68 380,68 0,320" fill="#2A1D13" opacity="0.85" />
        <polygon points="1080,68 1560,68 1340,260" fill="#231810" opacity="0.7" />
        <rect x="965" y="65" width="76" height="940" fill="url(#timberBeam)" stroke="#140D08" strokeWidth="3" />
        <rect x="1595" y="65" width="84" height="940" fill="url(#timberBeam)" stroke="#140D08" strokeWidth="3" />
        {/* Horizontal structural beam */}
        <rect x="965" y="210" width="955" height="44" fill="url(#timberBeam)" stroke="#140D08" strokeWidth="2.5" />
        <path d="M 1041 254 L 1185 385 L 1152 385 L 1041 286 Z" fill="#322317" stroke="#140D08" strokeWidth="2" />
      </g>

      {/* Window Mullions & Arched Iron Frames */}
      {[
        { x: 190, w: 300, h: 660 },
        { x: 600, w: 290, h: 640 },
      ].map((win, idx) => (
        <g key={idx}>
          <path
            d={`M ${win.x} ${win.h} L ${win.x} 280 A ${win.w / 2} ${win.w / 2} 0 0 1 ${win.x + win.w} 280 L ${win.x + win.w} ${win.h} Z`}
            fill="none"
            stroke="#241B14"
            strokeWidth="12"
          />
          {/* Sunlit inner bevel */}
          <path
            d={`M ${win.x + 6} ${win.h - 4} L ${win.x + 6} 280 A ${win.w / 2 - 6} ${win.w / 2 - 6} 0 0 1 ${win.x + win.w - 6} 280`}
            fill="none"
            stroke="#F4D396"
            strokeWidth="3"
            opacity="0.55"
          />
          {/* Vertical & horizontal iron mullions */}
          <line x1={win.x + win.w * 0.33} y1={145} x2={win.x + win.w * 0.33} y2={win.h} stroke="#231A13" strokeWidth="6" />
          <line x1={win.x + win.w * 0.67} y1={145} x2={win.x + win.w * 0.67} y2={win.h} stroke="#231A13" strokeWidth="6" />
          {[320, 440, 560].map((my) => (
            <line key={my} x1={win.x} y1={my} x2={win.x + win.w} y2={my} stroke="#231A13" strokeWidth="6" />
          ))}
        </g>
      ))}

      {/* Mill Plank Floor */}
      <path
        d="M 0 795 L 1920 795 L 1920 1080 L 0 1080 Z"
        fill="#221913"
        stroke="#120C09"
        strokeWidth="3"
      />
      <polygon points="180,795 950,795 1280,1080 340,1080" fill="#B58042" opacity="0.14" />

      {/* Stacked Split Birch & Spruce Pulpwood Logs (Left-Mid Background) */}
      <g transform="translate(80, 690)">
        {[
          { cx: 40, cy: 115, r: 34 },
          { cx: 105, cy: 118, r: 32 },
          { cx: 168, cy: 115, r: 35 },
          { cx: 232, cy: 118, r: 31 },
          { cx: 72, cy: 64, r: 31 },
          { cx: 136, cy: 62, r: 33 },
          { cx: 198, cy: 66, r: 30 },
          { cx: 108, cy: 14, r: 29 },
        ].map((log, i) => (
          <g key={i}>
            <circle cx={log.cx} cy={log.cy} r={log.r} fill="#4D3724" stroke="#1B120C" strokeWidth="3" />
            <circle cx={log.cx} cy={log.cy} r={log.r * 0.78} fill="#B89365" stroke="#6E4E30" strokeWidth="2" />
            <circle cx={log.cx} cy={log.cy} r={log.r * 0.42} fill="none" stroke="#8C6842" strokeWidth="1.5" />
          </g>
        ))}
      </g>

      {/* === ANIMATED 1860s WATER-POWERED WOOD PULP GRINDSTONE & BELT DRIVE === */}
      <g>
        {/* Overhead steel drive shaft */}
        <rect x="440" y="218" width="540" height="14" fill="#3B3530" stroke="#14100D" strokeWidth="2" />

        {/* Leather Drive Belt connecting upper pulley (670, 225) to main grindstone wheel (545, 620) */}
        <path
          d="M 622 220 L 420 578 L 656 668 L 718 232 Z"
          fill="none"
          stroke="#4F3320"
          strokeWidth="12"
          strokeLinejoin="round"
        />
        {/* Animated moving leather belt seam ticks showing mechanical motion */}
        <path
          d="M 622 220 L 420 578"
          fill="none"
          stroke="#A87A50"
          strokeWidth="4"
          strokeDasharray="10 26"
          strokeDashoffset={beltTravel}
        />
        <path
          d="M 656 668 L 718 232"
          fill="none"
          stroke="#A87A50"
          strokeWidth="4"
          strokeDasharray="10 26"
          strokeDashoffset={beltTravel}
        />

        {/* Upper Wooden Pulley Wheel (rotating) */}
        <g transform={`translate(670, 225) rotate(${upperPulleyDeg.toFixed(2)})`}>
          <circle cx="0" cy="0" r="54" fill="#5A402A" stroke="#18110B" strokeWidth="4" />
          <circle cx="0" cy="0" r="40" fill="#2A1E15" stroke="#18110B" strokeWidth="2.5" />
          {[0, 60, 120, 180, 240, 300].map((ang) => (
            <line
              key={ang}
              x1="0"
              y1="0"
              x2={Math.cos((ang * Math.PI) / 180) * 44}
              y2={Math.sin((ang * Math.PI) / 180) * 44}
              stroke="#6C4E35"
              strokeWidth="7"
            />
          ))}
          <circle cx="0" cy="0" r="14" fill="#3B3530" stroke="#14100D" strokeWidth="2.5" />
        </g>

        {/* Main Heavy Timber & Iron Grindstone Flywheel (rotating smoothly) */}
        <g transform={`translate(545, 615) rotate(${mainWheelDeg.toFixed(2)})`}>
          <circle cx="0" cy="0" r="152" fill="url(#ironWheel)" stroke="#16120F" strokeWidth="6" />
          <circle cx="0" cy="0" r="126" fill="#221B16" stroke="#16120F" strokeWidth="3" />
          {/* 8 heavy structural spokes */}
          {[0, 45, 90, 135, 180, 225, 270, 315].map((ang) => (
            <g key={ang} transform={`rotate(${ang})`}>
              <rect x="-8" y="-128" width="16" height="128" fill="#54473C" stroke="#18130F" strokeWidth="2" />
              <circle cx="0" cy="-139" r="4" fill="#C79F62" />
            </g>
          ))}
          <circle cx="0" cy="0" r="32" fill="#463E36" stroke="#16120F" strokeWidth="3.5" />
          <circle cx="0" cy="0" r="14" fill="#9A7A50" stroke="#16120F" strokeWidth="2" />
        </g>

        {/* Wooden Pulp Trough / Vat housing lower half of grindstone */}
        <path
          d="M 355 685 L 745 685 L 725 835 L 375 835 Z"
          fill="#4A3321"
          stroke="#18110B"
          strokeWidth="3.5"
        />
        <rect x="348" y="672" width="405" height="22" rx="4" fill="#694B32" stroke="#18110B" strokeWidth="3" />
        {/* Iron binding bands on vat */}
        <rect x="366" y="732" width="368" height="10" fill="#302B27" />
        <rect x="372" y="790" width="356" height="10" fill="#302B27" />
      </g>

      {/* Animated Rising Warm Steam / Vapor Wisps from Wet Wood Pulp Vat */}
      <g>
        {steamWisps.map((w) => (
          <ellipse
            key={w.i}
            cx={w.x.toFixed(1)}
            cy={w.y.toFixed(1)}
            rx={(48 * w.scale).toFixed(1)}
            ry={(68 * w.scale).toFixed(1)}
            fill="url(#steamPuff)"
            opacity={w.opacity.toFixed(3)}
          />
        ))}
      </g>
    </svg>
  );
};

/**
 * PLANE 3B (Depth 1.0 — Hero Midground Workbench & Interactive Mechanical Pulp-Press Lever).
 * Sits in front of the worker's lower legs; responds mechanically to the worker's hand adjustment.
 */
export const MillHeroWorkbench: React.FC<WorkbenchProps> = ({
  timeSec,
  leverAngleDeg,
  dustBurst,
}) => {
  // Subtle natural oil-lantern warmth flicker (organic, never strobing)
  const lanternGlow =
    0.88 + Math.sin(timeSec * 5.2) * 0.06 + Math.sin(timeSec * 8.7 + 1.3) * 0.04;
  // Mechanical vertical travel of the wooden press plate linked to leverAngleDeg
  const pressDropY = (leverAngleDeg / 24) * 18;

  return (
    <svg viewBox="0 0 1920 1080" width="1920" height="1080" style={{ display: "block" }}>
      <defs>
        <linearGradient id="benchTop" x1="0%" y1="0%" x2="100%" y2="20%">
          <stop offset="0%" stopColor="#855E3B" />
          <stop offset="55%" stopColor="#614228" />
          <stop offset="100%" stopColor="#3F2918" />
        </linearGradient>
        <linearGradient id="benchFront" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#4A321F" />
          <stop offset="100%" stopColor="#24170E" />
        </linearGradient>
        <radialGradient id="lanternAura" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFCA6B" stopOpacity={0.62 * lanternGlow} />
          <stop offset="45%" stopColor="#E68B35" stopOpacity={0.22 * lanternGlow} />
          <stop offset="100%" stopColor="#E68B35" stopOpacity="0" />
        </radialGradient>
        <radialGradient id="pressDustPuff" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFF0CF" stopOpacity="0.62" />
          <stop offset="55%" stopColor="#E8CFA0" stopOpacity="0.24" />
          <stop offset="100%" stopColor="#E8CFA0" stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Heavy Timber Workbench Surface */}
      <polygon
        points="885,738 1870,738 1920,828 845,828"
        fill="url(#benchTop)"
        stroke="#19100A"
        strokeWidth="3.5"
      />
      {/* Front Bench Apron & Sturdy Legs */}
      <rect x="845" y="828" width="1075" height="62" fill="url(#benchFront)" stroke="#19100A" strokeWidth="3.5" />
      <rect x="895" y="890" width="68" height="190" fill="#2A1B11" stroke="#140C07" strokeWidth="3" />
      <rect x="1690" y="890" width="72" height="190" fill="#22160D" stroke="#140C07" strokeWidth="3" />

      {/* Wet Pressed Wood-Pulp Sheets Stacked on Bench */}
      <g transform="translate(1155, 720)">
        {[16, 10, 4, -2].map((dy, idx) => (
          <path
            key={idx}
            d={`M 0 ${46 + dy} L 235 ${42 + dy} L 255 ${72 + dy} L -14 ${76 + dy} Z`}
            fill={idx === 3 ? "#E3D8C0" : "#C9BCA1"}
            stroke="#5C4E3C"
            strokeWidth="1.8"
          />
        ))}
      </g>

      {/* === INTERACTIVE 1860s MECHANICAL IRON & WOOD PULP-PRESS LEVER === */}
      <g transform="translate(1110, 742)">
        {/* Iron mounting bracket bolted to workbench */}
        <path
          d="M -22 18 L 42 18 L 36 -28 L -14 -28 Z"
          fill="#3E3934"
          stroke="#151210"
          strokeWidth="2.6"
        />
        <circle cx="-4" cy="4" r="4" fill="#9E8255" />
        <circle cx="24" cy="4" r="4" fill="#9E8255" />

        {/* Vertical iron guide rod & wooden press plate that responds to lever */}
        <rect x="112" y={-110} width="12" height="125" fill="#46413C" stroke="#151210" strokeWidth="2" />
        <rect
          x="52"
          y={(-52 + pressDropY).toFixed(2)}
          width="134"
          height="22"
          rx="3"
          fill="#7D5836"
          stroke="#19100A"
          strokeWidth="2.5"
        />

        {/* Pivoting Lever Arm & Turned Wooden Handle */}
        <g transform={`translate(12, -14) rotate(${(-32 + leverAngleDeg).toFixed(2)})`}>
          <rect x="-8" y="-138" width="15" height="145" rx="4" fill="#524A42" stroke="#151210" strokeWidth="2.4" />
          {/* Turned ash-wood grip handle */}
          <rect x="-12" y="-175" width="23" height="54" rx="9" fill="#A67647" stroke="#1A110A" strokeWidth="2.4" />
          <line x1="-5" y1="-168" x2="-5" y2="-128" stroke="#E5BE8A" strokeWidth="2.5" opacity="0.55" />
          <circle cx="0" cy="0" r="9" fill="#B58E52" stroke="#151210" strokeWidth="2" />
        </g>

        {/* Subtle tactile radial mist/dust puff when worker engages lever */}
        {dustBurst > 0.01 && (
          <g opacity={(dustBurst * 0.72).toFixed(3)}>
            <ellipse
              cx={(84 - dustBurst * 26).toFixed(1)}
              cy={(-22 - dustBurst * 18).toFixed(1)}
              rx={(26 + dustBurst * 26).toFixed(1)}
              ry={(18 + dustBurst * 18).toFixed(1)}
              fill="url(#pressDustPuff)"
            />
            <ellipse
              cx={(146 + dustBurst * 24).toFixed(1)}
              cy={(-20 - dustBurst * 22).toFixed(1)}
              rx={(24 + dustBurst * 24).toFixed(1)}
              ry={(16 + dustBurst * 16).toFixed(1)}
              fill="url(#pressDustPuff)"
            />
            <ellipse
              cx="116"
              cy={(-32 - dustBurst * 28).toFixed(1)}
              rx={(22 + dustBurst * 20).toFixed(1)}
              ry={(16 + dustBurst * 14).toFixed(1)}
              fill="url(#pressDustPuff)"
            />
          </g>
        )}
      </g>

      {/* Brass Inspection Caliper & Wooden Mallet */}
      <g transform="translate(1445, 765)">
        <path d="M 0 18 L 78 6 L 84 18 L 6 30 Z" fill="#8C6239" stroke="#1C120B" strokeWidth="2" />
        <rect x="64" y="-8" width="38" height="24" rx="4" transform="rotate(-10 64 -8)" fill="#6C492B" stroke="#1C120B" strokeWidth="2" />
      </g>

      {/* Warm Glowing 1860s Brass Oil Lantern (Right Edge of Workbench) */}
      <g transform="translate(1615, 635)">
        <circle cx="0" cy="52" r={168 * lanternGlow} fill="url(#lanternAura)" />
        {/* Brass base */}
        <path d="M -32 128 L 32 128 L 24 102 L -24 102 Z" fill="#9A723A" stroke="#1B120B" strokeWidth="2.4" />
        {/* Glass globe with live warm flame */}
        <path
          d="M -22 102 C -30 74, -28 40, -18 22 L 18 22 C 28 40, 30 74, 22 102 Z"
          fill="#FFDF94"
          fillOpacity="0.65"
          stroke="#46321B"
          strokeWidth="2.2"
        />
        <ellipse cx="0" cy="64" rx={8 * lanternGlow} ry={17 * lanternGlow} fill="#FFF6D6" />
        <ellipse cx="0" cy="68" rx={4.5} ry={10} fill="#FFAE38" />
        {/* Brass lantern cap & bail handle */}
        <path d="M -28 22 L 28 22 L 16 4 L -16 4 Z" fill="#8A6330" stroke="#1B120B" strokeWidth="2.4" />
        <path d="M -18 8 C -26 -24, 26 -24, 18 8" fill="none" stroke="#5A4020" strokeWidth="3.2" />
      </g>
    </svg>
  );
};

/**
 * PLANE 4A (Depth 1.22): Volumetric window god-rays & multi-depth floating sunlit sawdust motes.
 */
export const MillLightAndDustLayer: React.FC<TimeProps> = ({ timeSec }) => {
  const beamPulse = 0.92 + Math.sin(timeSec * 0.7) * 0.08;

  // 34 deterministic drifting backlit sawdust motes across the sunbeams
  const motes = Array.from({ length: 34 }, (_, idx) => {
    const seed = idx * 137.508;
    const baseX = 160 + ((seed * 19.3) % 1450);
    const baseY = 140 + ((seed * 11.7) % 780);
    const speedX = 11 + (idx % 5) * 4.5;
    const speedY = 4 + (idx % 4) * 2.4;
    const x = ((baseX + timeSec * speedX + Math.sin(timeSec * 0.8 + idx) * 14) % 1760) + 80;
    const y = ((baseY + timeSec * speedY + Math.cos(timeSec * 0.6 + idx * 1.7) * 10) % 860) + 100;
    const r = 1.6 + (idx % 4) * 1.15;
    const alpha = (0.28 + 0.42 * (0.5 + 0.5 * Math.sin(timeSec * 1.6 + idx * 2.1))) * beamPulse;
    return { idx, x, y, r, alpha };
  });

  return (
    <svg
      viewBox="0 0 1920 1080"
      width="1920"
      height="1080"
      style={{ display: "block", pointerEvents: "none" }}
    >
      <defs>
        <linearGradient id="godRayGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#FFE7AC" stopOpacity={0.34 * beamPulse} />
          <stop offset="55%" stopColor="#F0BE6E" stopOpacity={0.14 * beamPulse} />
          <stop offset="100%" stopColor="#E6A955" stopOpacity="0" />
        </linearGradient>
      </defs>

      {/* Diagonal volumetric window sunbeams slicing through dusty mill air */}
      <polygon points="210,200 490,220 1320,1080 680,1080" fill="url(#godRayGrad)" />
      <polygon points="610,200 885,220 1760,1080 1120,1080" fill="url(#godRayGrad)" opacity="0.82" />
      <polygon points="320,260 440,270 1020,1080 820,1080" fill="url(#godRayGrad)" opacity="0.48" />

      {/* Floating backlit wood-dust motes */}
      {motes.map((m) => (
        <circle
          key={m.idx}
          cx={m.x.toFixed(1)}
          cy={m.y.toFixed(1)}
          r={m.r.toFixed(1)}
          fill="#FFE8B5"
          opacity={m.alpha.toFixed(3)}
        />
      ))}
    </svg>
  );
};

/**
 * PLANE 4B (Depth 1.48): Foreground depth-of-field framing silhouette (dark timber beam,
 * gently swaying iron pulley hook & foreground log stack).
 */
export const MillForegroundPlane: React.FC<TimeProps> = ({ timeSec }) => {
  const ropeSwayDeg = Math.sin(timeSec * 0.95) * 2.2 + Math.sin(timeSec * 0.42 + 0.8) * 0.9;

  return (
    <svg
      viewBox="0 0 1920 1080"
      width="1920"
      height="1080"
      style={{ display: "block", pointerEvents: "none" }}
    >
      {/* Heavy dark foreground timber post on far left (overscanned to prevent parallax edge gap) */}
      <rect x="-180" y="-80" width="295" height="1240" fill="#130D09" />
      <rect x="108" y="-80" width="8" height="1240" fill="#63452A" opacity="0.4" />

      {/* Gently swaying foreground rope & forged iron hook on upper right */}
      <g transform={`translate(1780, -10) rotate(${ropeSwayDeg.toFixed(2)})`}>
        <rect x="-5" y="0" width="10" height="265" fill="#1C140E" />
        <path
          d="M 0 262 C 18 266, 22 292, 4 304 C -14 314, -22 296, -12 284"
          fill="none"
          stroke="#19130F"
          strokeWidth="12"
          strokeLinecap="round"
        />
      </g>

      {/* Dark foreground log silhouettes along bottom-left corner */}
      <g fill="#120C08">
        <circle cx="95" cy="1055" r="84" />
        <circle cx="220" cy="1075" r="76" />
        <circle cx="155" cy="975" r="68" />
      </g>
    </svg>
  );
};
