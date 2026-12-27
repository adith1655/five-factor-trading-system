const DISPLAY = "'Unbounded', sans-serif";
const ACCENT = 'var(--color-data-categorical-green)';
const INK = 'var(--color-text-primary)';

export const corner = (index, radius, cx, cy) => {
  const angle = ((index * 72 - 90) * Math.PI) / 180;
  return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
};

export const pentagon = (radius, cx, cy) =>
  [0, 1, 2, 3, 4].map(index => corner(index, radius, cx, cy).join(',')).join(' ');

function Mark({size}) {
  return (
    <>
      <polygon points={pentagon(size, size, size)} fill={ACCENT} stroke={ACCENT} strokeWidth={size * 0.12}
        strokeLinejoin="round" />
      <polyline points={`${size * 0.55},${size * 1.3} ${size * 0.9},${size} ${size * 1.12},${size * 1.14} ${size * 1.48},${size * 0.68}`}
        fill="none" stroke="var(--color-background-card)" strokeWidth={size * 0.17} strokeLinecap="round"
        strokeLinejoin="round" />
    </>
  );
}

export function Logo({height = 28}) {
  return (
    <svg height={height} viewBox="0 0 232 32" role="img" aria-label="PENTALGO" style={{display: 'block'}}>
      <Mark size={16} />
      <text x="42" y="23.5" fontFamily={DISPLAY} fontWeight="800" fontSize="21" textLength="188"
        lengthAdjust="spacingAndGlyphs" fill={INK}>
        PENT<tspan fill={ACCENT}>ALGO</tspan>
      </text>
    </svg>
  );
}

export function Wordmark() {
  return (
    <svg width="100%" viewBox="0 0 560 84" role="img" aria-label="PENTALGO" style={{display: 'block', maxWidth: 560}}>
      <text x="0" y="68" fontFamily={DISPLAY} fontWeight="800" fontSize="66" textLength="556"
        lengthAdjust="spacingAndGlyphs" fill={INK}>
        PENT<tspan fill={ACCENT}>ALGO</tspan>
      </text>
    </svg>
  );
}
