import React from "react";

interface CinemaGradeProps {
  frame: number;
  recreationLabel: string;
  /** Warm 1865 amber/sepia palette vs cool-amber 1990s R&D lab palette */
  paletteMode?: "mill_1865" | "lab_1990s";
  /** Optional subtle lower-third title card */
  eraBadge?: {
    year: string;
    subtitle: string;
    opacity: number;
  };
  /** Smooth cut-in / cut-out opacity */
  fadeOpacity?: number;
}

/**
 * Shared SVG painterly filter & tactile surface texture definitions.
 * Transforms clean vector geometry into hand-painted graphic-novel artwork
 * with organic brush edges, woodgrain, stone, wool weave, and atmospheric bloom.
 */
export const PainterlySvgDefs: React.FC<{ prefix: string }> = ({ prefix }) => (
  <defs>
    {/* Subtle organic hand-inked edge wobble (eliminates sterile digital vector lines) */}
    <filter id={`${prefix}_inkEdge`} x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence
        type="fractalNoise"
        baseFrequency="0.032"
        numOctaves="2"
        seed="7"
        result="noise"
      />
      <feDisplacementMap
        in="SourceGraphic"
        in2="noise"
        scale="2.1"
        xChannelSelector="R"
        yChannelSelector="G"
      />
    </filter>

    {/* Painterly gouache surface brush texture */}
    <filter id={`${prefix}_gouache`} x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence
        type="fractalNoise"
        baseFrequency="0.065 0.025"
        numOctaves="3"
        seed="19"
        result="brush"
      />
      <feColorMatrix
        type="matrix"
        values="0 0 0 0 0.95  0 0 0 0 0.88  0 0 0 0 0.76  0 0 0 0.14 0"
        in="brush"
        result="tintedBrush"
      />
      <feComposite in="tintedBrush" in2="SourceGraphic" operator="atop" result="textured" />
      <feBlend in="SourceGraphic" in2="textured" mode="overlay" />
    </filter>

    {/* Warm cinematic light bloom for sunbeams, lanterns, and rim highlights */}
    <filter id={`${prefix}_warmBloom`} x="-35%" y="-35%" width="170%" height="170%">
      <feGaussianBlur stdDeviation="10" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>

    {/* Soft shallow depth-of-field bokeh */}
    <filter id={`${prefix}_softBokeh`} x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="5.5" />
    </filter>

    {/* Subtle cross-hatch ink shadow pattern for graphic-novel depth */}
    <pattern
      id={`${prefix}_hatchShadow`}
      width="10"
      height="10"
      patternUnits="userSpaceOnUse"
      patternTransform="rotate(32)"
    >
      <line x1="0" y1="0" x2="0" y2="10" stroke="#140D09" strokeWidth="1.2" opacity="0.22" />
      <line x1="5" y1="0" x2="5" y2="10" stroke="#140D09" strokeWidth="0.7" opacity="0.14" />
    </pattern>

    {/* Tactile wool / tweed fabric weave pattern */}
    <pattern id={`${prefix}_woolWeave`} width="8" height="8" patternUnits="userSpaceOnUse">
      <rect width="8" height="8" fill="transparent" />
      <path d="M 0 4 L 4 0 L 8 4 L 4 8 Z" fill="none" stroke="#1A130E" strokeWidth="0.8" opacity="0.18" />
      <circle cx="4" cy="4" r="0.8" fill="#E8D2AF" opacity="0.12" />
    </pattern>

    {/* Woodgrain texture pattern for beams, workbenches, and timber */}
    <pattern id={`${prefix}_woodGrain`} width="140" height="28" patternUnits="userSpaceOnUse">
      <path
        d="M 0 6 Q 38 2 74 7 T 140 5 M 0 15 Q 44 19 88 13 T 140 16 M 0 24 Q 32 21 76 25 T 140 23"
        fill="none"
        stroke="#1C110A"
        strokeWidth="1.2"
        opacity="0.26"
      />
      <path
        d="M 0 11 Q 50 8 96 12 T 140 10"
        fill="none"
        stroke="#C79963"
        strokeWidth="0.7"
        opacity="0.11"
      />
    </pattern>
  </defs>
);

/**
 * Full-frame cinematic finishing layer:
 * - Organic paper/gouache surface texture
 * - Subtle animated 35mm documentary film grain (changes softly every 2 frames)
 * - Chiaroscuro color grade & lens vignette
 * - Anamorphic framing bars + persistent non-deceptive "Illustrative recreation" badge
 */
export const CinemaFinishingOverlay: React.FC<CinemaGradeProps> = ({
  frame,
  recreationLabel,
  paletteMode = "mill_1865",
  eraBadge,
  fadeOpacity = 1,
}) => {
  // Subtle 15fps film-grain seed cadence so grain feels alive like 35mm documentary stock
  const grainSeed = (Math.floor(frame / 2) % 24) + 1;
  const vignetteTint =
    paletteMode === "mill_1865"
      ? "radial-gradient(ellipse at 48% 44%, rgba(255,214,148,0.05) 0%, rgba(22,14,9,0.22) 58%, rgba(7,4,2,0.78) 100%)"
      : "radial-gradient(ellipse at 50% 46%, rgba(160,210,245,0.04) 0%, rgba(10,16,24,0.26) 58%, rgba(4,7,12,0.82) 100%)";

  const accentColor = paletteMode === "mill_1865" ? "#E5B463" : "#7AC4E6";

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        zIndex: 20,
        pointerEvents: "none",
      }}
    >
      {/* Tactile paper + animated subtle film grain overlay */}
      <svg
        width="1920"
        height="1080"
        viewBox="0 0 1920 1080"
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0.11,
          mixBlendMode: "overlay",
        }}
      >
        <defs>
          <filter id={`filmGrain_${grainSeed}`}>
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.72"
              numOctaves="2"
              seed={grainSeed}
            />
            <feColorMatrix type="saturate" values="0" />
          </filter>
        </defs>
        <rect width="1920" height="1080" filter={`url(#filmGrain_${grainSeed})`} />
      </svg>

      {/* Painterly paper canvas micro-tooth (static across shot so camera feels painted on archival stock) */}
      <svg
        width="1920"
        height="1080"
        viewBox="0 0 1920 1080"
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0.08,
          mixBlendMode: "soft-light",
        }}
      >
        <defs>
          <filter id="paperCanvasTooth">
            <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="4" seed="42" />
            <feColorMatrix type="saturate" values="0.15" />
          </filter>
        </defs>
        <rect width="1920" height="1080" filter="url(#paperCanvasTooth)" />
      </svg>

      {/* Cinematic lens vignette & color grade */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: vignetteTint,
        }}
      />

      {/* Cinematic 2.08:1 documentary letterbox bars */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 52,
          backgroundColor: "#080605",
        }}
      />
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 52,
          backgroundColor: "#080605",
        }}
      />

      {/* Persistent non-deceptive "Illustrative recreation" badge */}
      <div
        style={{
          position: "absolute",
          top: 70,
          right: 58,
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: "8px 16px",
          borderRadius: 4,
          backgroundColor: "rgba(12, 9, 7, 0.72)",
          border: `1px solid ${paletteMode === "mill_1865" ? "rgba(232,192,126,0.34)" : "rgba(130,192,226,0.34)"}`,
        }}
      >
        <span
          style={{
            width: 7,
            height: 7,
            borderRadius: "50%",
            backgroundColor: accentColor,
            display: "inline-block",
          }}
        />
        <span
          style={{
            color: "#F0E5D2",
            fontSize: 16,
            fontWeight: 500,
            letterSpacing: "0.1em",
            textTransform: "uppercase",
            fontFamily: "'Segoe UI', Georgia, serif",
          }}
        >
          {recreationLabel}
        </span>
      </div>

      {/* Optional understated documentary period lower-third */}
      {eraBadge && eraBadge.opacity > 0.01 && (
        <div
          style={{
            position: "absolute",
            left: 68,
            bottom: 78,
            opacity: eraBadge.opacity,
            transform: `translateY(${((1 - eraBadge.opacity) * 12).toFixed(1)}px)`,
          }}
        >
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              gap: 18,
              padding: "12px 26px 12px 22px",
              borderLeft: `4px solid ${accentColor}`,
              background:
                "linear-gradient(90deg, rgba(11,8,6,0.85) 0%, rgba(11,8,6,0.48) 72%, rgba(11,8,6,0) 100%)",
            }}
          >
            <span
              style={{
                color: accentColor,
                fontSize: 42,
                fontWeight: 700,
                letterSpacing: "0.04em",
                fontFamily: "Georgia, 'Times New Roman', serif",
              }}
            >
              {eraBadge.year}
            </span>
            <span
              style={{
                color: "#EFE6D8",
                fontSize: 22,
                fontWeight: 400,
                letterSpacing: "0.06em",
                fontFamily: "'Segoe UI', sans-serif",
              }}
            >
              {eraBadge.subtitle}
            </span>
          </div>
        </div>
      )}

      {/* Scene fade-to-black curtain */}
      {fadeOpacity < 0.999 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundColor: "#070504",
            opacity: 1 - fadeOpacity,
          }}
        />
      )}
    </div>
  );
};
