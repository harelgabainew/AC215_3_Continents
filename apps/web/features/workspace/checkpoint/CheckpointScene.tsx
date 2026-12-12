/**
 * Decorative SVG layers for the claim-screening scene. Both layers share the
 * 740 × 300 coordinate system that app/checkpoint.css uses to place the HTML
 * claim card between them: the back layer sits behind the card and the front
 * layer (scanner glass, housing and officer) covers it. Class names starting
 * with `cp-` are animation hooks; `cp-detail` marks decoration that is hidden
 * on narrow screens. Without animation every element shows its resting pose,
 * which is the reduced-motion scene.
 */

const VIEW_BOX = '0 0 740 300';
const ACCENT = 'var(--cp-accent)';
const INK = 'var(--foreground)';
const SKIN = '#ebc8a8';
const UNIFORM = 'var(--selection)';
const UNIFORM_DARK = 'var(--foreground)';

/** Rounded rectangle as a path, so the housing can cut out its window. */
function roundedRect(x: number, y: number, w: number, h: number, r: number) {
  return (
    `M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}` +
    `V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}H${x + r}` +
    `A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z`
  );
}

// Scanner window; the card rests inside it at x 280–512, y 134–244.
const WINDOW = { x: 268, y: 72, w: 256, h: 178 };
const WINDOW_PATH = roundedRect(WINDOW.x, WINDOW.y, WINDOW.w, WINDOW.h, 8);
const HOUSING_PATH = roundedRect(252, 40, 288, 230, 16) + WINDOW_PATH;
const ROLLERS = Array.from({ length: 24 }, (_, i) => 12 + i * 24);

const svgProps = {
  className: 'checkpoint-layer',
  viewBox: VIEW_BOX,
  'aria-hidden': true,
  focusable: false,
} as const;

/** Floor, sign, scanner interior and conveyor: everything behind the card. */
export function CheckpointBack() {
  return (
    <svg {...svgProps}>
      <defs>
        <linearGradient id="cp-interior" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="var(--surface-subtle)" />
          <stop offset="1" stopColor="var(--border)" />
        </linearGradient>
      </defs>
      <path d="M0 288.5H740" stroke="var(--border)" strokeWidth="1.5" />
      <g className="cp-detail">
        <path
          d="M54 0V19M166 0V19"
          stroke="var(--border-strong)"
          strokeWidth="1.5"
        />
        <rect
          x="26"
          y="19"
          width="168"
          height="26"
          rx="5"
          fill="var(--ink-soft)"
        />
        <text
          x="110"
          y="36"
          textAnchor="middle"
          fill="var(--surface)"
          fontSize="10.5"
          fontWeight="600"
          letterSpacing="1.7"
        >
          CLAIM SCREENING
        </text>
      </g>
      <rect
        x={WINDOW.x}
        y={WINDOW.y}
        width={WINDOW.w}
        height={WINDOW.h}
        rx="8"
        fill="url(#cp-interior)"
      />
      <path
        d="M32 258V288M560 258V288"
        stroke="var(--border-strong)"
        strokeWidth="6"
      />
      <rect
        x="0"
        y="244"
        width="590"
        height="14"
        rx="7"
        fill="var(--ink-soft)"
      />
      <g className="cp-detail" fill="var(--muted)">
        {ROLLERS.map((x) => (
          <circle key={x} cx={x} cy="251.5" r="3.3" />
        ))}
      </g>
      <path
        className="cp-belt-surface"
        d="M0 245.4H586"
        stroke="var(--meta)"
        strokeWidth="1.6"
        strokeDasharray="3 9"
      />
    </svg>
  );
}

/** Scanner glass, beam, X-ray objects, housing and officer: in front of the card. */
export function CheckpointFront() {
  return (
    <svg {...svgProps}>
      <defs>
        <clipPath id="cp-window">
          <path d={WINDOW_PATH} />
        </clipPath>
        <linearGradient id="cp-beam-glow" x1="0" x2="1">
          <stop offset="0" stopColor={ACCENT} stopOpacity="0" />
          <stop offset="0.5" stopColor={ACCENT} stopOpacity="0.32" />
          <stop offset="1" stopColor={ACCENT} stopOpacity="0" />
        </linearGradient>
        <pattern
          id="cp-list-rows"
          width="14"
          height="7"
          patternUnits="userSpaceOnUse"
        >
          <rect
            x="2"
            y="1.8"
            width="2.6"
            height="2.6"
            fill="none"
            stroke="var(--meta)"
            strokeWidth="0.7"
          />
          <path
            d="M6.5 3.1H12"
            stroke="var(--border-strong)"
            strokeWidth="0.9"
          />
        </pattern>
      </defs>

      <g clipPath="url(#cp-window)">
        <path d={WINDOW_PATH} fill={ACCENT} fillOpacity="0.06" />
        <path
          className="cp-detail"
          d="M318 72H352L300 250H266Z"
          fill="var(--surface)"
          fillOpacity="0.2"
        />
        <XrayObjects />
        <g className="cp-beam-wrap">
          <g className="cp-beam">
            <rect
              x="374"
              y="72"
              width="44"
              height="178"
              fill="url(#cp-beam-glow)"
            />
            <rect
              x="394.6"
              y="72"
              width="2.8"
              height="178"
              fill={ACCENT}
              fillOpacity="0.85"
            />
          </g>
        </g>
      </g>

      <g
        className="cp-curtain cp-detail"
        fill="var(--ink-soft)"
        fillOpacity="0.26"
      >
        {[269.5, 272.6, 275.7, 278.8].map((x) => (
          <rect key={x} x={x} y="72" width="2.3" height="160" rx="1" />
        ))}
      </g>

      <path
        d={HOUSING_PATH}
        fillRule="evenodd"
        fill="var(--parchment)"
        stroke="var(--border-strong)"
        strokeWidth="1.5"
      />
      <rect
        x="252.8"
        y="63"
        width="286.4"
        height="2.4"
        fill={ACCENT}
        fillOpacity="0.7"
      />
      <path
        className="cp-detail"
        d="M278 50H302M278 55H302"
        stroke="var(--border-strong)"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <circle className="cp-light" cx="519" cy="52" r="4.2" fill={ACCENT} />
      <rect
        x="268"
        y="270"
        width="22"
        height="18"
        rx="2"
        fill="var(--border-strong)"
      />
      <rect
        x="502"
        y="270"
        width="22"
        height="18"
        rx="2"
        fill="var(--border-strong)"
      />

      <Officer />
    </svg>
  );
}

/** Symbolic objects the scanner checks for, shown one at a time above the card. */
function XrayObjects() {
  const line = {
    stroke: ACCENT,
    strokeWidth: 1.8,
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
  } as const;
  const shape = { ...line, fill: ACCENT, fillOpacity: 0.14 } as const;
  const mark = (x: number, y: number) => (
    <text
      className="cp-q"
      x={x}
      y={y}
      fill={ACCENT}
      fontSize="15"
      fontWeight="600"
    >
      ?
    </text>
  );
  return (
    <>
      <g className="cp-xray cp-xray-cherry">
        <path
          d="M326 106C328 96 334 89 342 85M346 107C346 98 344 91 342 85"
          {...line}
          fill="none"
        />
        <path
          d="M342 85C347 79 355 80 359 84C353 88 347 88 342 85Z"
          {...shape}
        />
        <circle cx="325" cy="112" r="8.5" {...shape} />
        <circle cx="347" cy="114" r="8.5" {...shape} />
        <path
          d="M321 109A4 4 0 0 1 325 106.5"
          {...line}
          strokeWidth="1.2"
          fill="none"
        />
        {mark(364, 98)}
      </g>
      <g className="cp-xray cp-xray-percent">
        <g className="cp-percent-glyph">
          <circle cx="398" cy="93" r="5.2" {...shape} />
          <path d="M412 86L394 121" {...line} strokeWidth="2.4" />
          <circle cx="409" cy="114" r="5.2" {...shape} />
        </g>
        <rect
          x="424"
          y="98"
          width="21"
          height="22"
          rx="2.5"
          {...line}
          fill="none"
          strokeDasharray="3.5 3"
        />
        <text
          x="430.5"
          y="114.5"
          fill={ACCENT}
          fontSize="13"
          fontWeight="600"
          className="cp-q"
        >
          ?
        </text>
      </g>
      <g className="cp-xray cp-xray-chart">
        <path d="M466 84H508V122H478L466 110Z" {...shape} />
        <path
          d="M466 110H478V122Z"
          {...line}
          fill={ACCENT}
          fillOpacity="0.32"
        />
        <path d="M472 90V106" {...line} />
        <path
          d="M469.5 106.8L474.5 108.6L469.5 110.4"
          {...line}
          fill="none"
          strokeWidth="1.4"
        />
        <path d="M481 118H503" {...line} />
        <path d="M478 113L486 110L494 101L503 92" {...line} fill="none" />
        {mark(512, 96)}
      </g>
    </>
  );
}

/** Upright officer with oversized glasses and a very small clipboard. */
function Officer() {
  return (
    <g>
      <ellipse
        cx="640"
        cy="288"
        rx="34"
        ry="3.2"
        fill={INK}
        fillOpacity="0.08"
      />
      <rect x="626" y="236" width="10" height="47" fill={UNIFORM_DARK} />
      <rect x="644" y="236" width="10" height="47" fill={UNIFORM_DARK} />
      <rect
        x="620"
        y="280"
        width="17"
        height="7"
        rx="3.5"
        fill="var(--foreground)"
      />
      <rect
        x="642"
        y="280"
        width="17"
        height="7"
        rx="3.5"
        fill="var(--foreground)"
      />
      <rect x="634" y="148" width="12" height="14" fill="#ddb08f" />
      <path
        d="M614 170Q614 160 624 159H656Q666 160 666 170L662 242H618Z"
        fill={UNIFORM}
      />
      <path d="M630 159L640 171L650 159Z" fill="var(--background)" />
      <path
        d="M638 169H642L644.5 196L640 201L635.5 196Z"
        fill="var(--foreground)"
      />
      <g className="cp-detail" fill={UNIFORM_DARK}>
        <rect x="615" y="159.5" width="12" height="4" rx="2" />
        <rect x="653" y="159.5" width="12" height="4" rx="2" />
      </g>
      <path
        d="M651 177H659V182Q659 187 655 189Q651 187 651 182Z"
        fill="var(--warning-border)"
      />
      <rect x="618" y="229" width="44" height="7" fill="var(--foreground)" />
      <rect
        x="636"
        y="229.6"
        width="8"
        height="5.8"
        rx="1"
        fill="none"
        stroke="var(--warning-border)"
        strokeWidth="1.4"
      />

      {/* Clipboard arm, clipboard and the occasional very long checklist. */}
      <path
        d="M614 166L609 199"
        stroke="var(--selection)"
        strokeWidth="9"
        strokeLinecap="round"
      />
      <g className="cp-list">
        <g className="cp-list-drop">
          <rect
            x="597.5"
            y="206"
            width="15"
            height="77"
            fill="var(--surface)"
            stroke="var(--border-strong)"
            strokeWidth="0.8"
          />
          <rect
            x="597.5"
            y="206"
            width="15"
            height="77"
            fill="url(#cp-list-rows)"
          />
        </g>
        <g className="cp-list-floor">
          <rect
            x="530"
            y="281"
            width="68"
            height="6"
            fill="var(--surface)"
            stroke="var(--border-strong)"
            strokeWidth="0.8"
          />
          <rect
            x="530"
            y="280"
            width="68"
            height="7"
            fill="url(#cp-list-rows)"
          />
          <circle
            cx="530"
            cy="282.5"
            r="4.6"
            fill="var(--surface)"
            stroke="var(--border-strong)"
            strokeWidth="0.8"
          />
          <circle
            cx="530"
            cy="282.5"
            r="1.6"
            fill="none"
            stroke="var(--border-strong)"
            strokeWidth="0.8"
          />
        </g>
      </g>
      <rect
        x="592"
        y="180"
        width="25"
        height="32"
        rx="2.5"
        fill="var(--bronze)"
      />
      <rect
        x="595.5"
        y="185"
        width="18"
        height="24.5"
        rx="1"
        fill="var(--surface)"
      />
      <rect
        x="600"
        y="177.5"
        width="9"
        height="5.5"
        rx="1.5"
        fill="var(--meta)"
      />
      <path
        d="M598.5 190H610.5M598.5 194.5H610.5M598.5 199H606.5"
        stroke="var(--border-strong)"
        strokeWidth="1.3"
      />
      <path
        className="cp-note"
        d="M598.5 203.5H608.5"
        stroke="var(--muted)"
        strokeWidth="1.3"
      />
      <circle cx="608" cy="202" r="4.6" fill={SKIN} />

      <g className="cp-head">
        <ellipse cx="663" cy="133" rx="4" ry="6" fill="#ddb08f" />
        <circle cx="640" cy="130" r="24" fill={SKIN} />
        <path d="M616 112C616 90 664 90 664 112Z" fill="var(--selection)" />
        <rect
          x="615"
          y="109"
          width="50"
          height="8"
          rx="2"
          fill="var(--foreground)"
        />
        <path
          d="M617 116L595 121Q596 124.5 605 124L623 118.5Z"
          fill="var(--foreground)"
        />
        <circle cx="640" cy="102" r="3.6" fill="var(--warning-border)" />
        <g
          className="cp-brows"
          stroke="#3a2e27"
          strokeWidth="2.4"
          strokeLinecap="round"
        >
          <path d="M619 120.5L632 122" />
          <path d="M646 122L659 120.5" />
        </g>
        <path
          d="M636.5 139.5Q634 144.5 638.5 145"
          stroke="#c99a78"
          strokeWidth="1.6"
          fill="none"
          strokeLinecap="round"
        />
        <path
          d="M632 150.5L643 149.8"
          stroke="#8a5a44"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <g className="cp-glasses">
          <g className="cp-pupils-entry">
            <g className="cp-pupils-routine" fill={INK}>
              <circle cx="624" cy="135" r="2.3" />
              <circle cx="648" cy="135" r="2.3" />
            </g>
          </g>
          <g
            stroke={INK}
            strokeWidth="2.4"
            fill="var(--surface)"
            fillOpacity="0.35"
          >
            <circle cx="627" cy="134" r="10.5" />
            <circle cx="651" cy="134" r="10.5" />
          </g>
          <path
            d="M637.5 133Q639 131 640.5 133M661.5 133L665 131"
            stroke={INK}
            strokeWidth="2.2"
            fill="none"
          />
        </g>
      </g>

      {/* Writing arm: notes, glasses adjustment and the magnifying glass. */}
      <g className="cp-arm-routine">
        <g className="cp-arm-entry">
          <g className="cp-magnifier">
            <path
              d="M670 226L671.5 240"
              stroke="#6b4f36"
              strokeWidth="3.4"
              strokeLinecap="round"
            />
            <g className="cp-lens">
              <circle
                cx="672"
                cy="252"
                r="11"
                fill={ACCENT}
                fillOpacity="0.14"
                stroke="var(--muted)"
                strokeWidth="3"
              />
              <path
                d="M666 248A7 7 0 0 1 671 244.5"
                stroke="var(--surface)"
                strokeWidth="1.6"
                fill="none"
                strokeLinecap="round"
              />
            </g>
          </g>
          <path
            d="M666 166L669 219"
            stroke="var(--selection)"
            strokeWidth="9"
            strokeLinecap="round"
          />
          <path
            className="cp-pen"
            d="M667.5 224L663 237"
            stroke={UNIFORM_DARK}
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <circle cx="669" cy="222" r="4.6" fill={SKIN} />
        </g>
      </g>
    </g>
  );
}
