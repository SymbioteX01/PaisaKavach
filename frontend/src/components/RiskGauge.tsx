import type { VerdictLevel } from '../types/api';
import { useReducedMotionSafe } from '../hooks/useReducedMotionSafe';

export function RiskGauge({
  score,
  verdict,
}: {
  score: number;
  verdict: VerdictLevel;
}) {
  const reduced = useReducedMotionSafe();
  const clamped = Math.max(0, Math.min(100, score));
  // Needle rotates from -90 deg (left, score 0) to +90 deg (right, score 100)
  const targetAngle = -90 + (clamped / 100) * 180;
  const rad = (targetAngle * Math.PI) / 180;
  const tipX = 140 + 84 * Math.sin(rad);
  const tipY = 140 - 84 * Math.cos(rad);

  const badgeLabel =
    verdict === 'red' ? `DANGER ${clamped} / 100` : verdict === 'amber' ? `CAUTION ${clamped} / 100` : `LOW SIGNS ${clamped} / 100`;

  return (
    <div className="flex flex-col items-center">
      <svg
        viewBox="0 0 280 165"
        className="w-full max-w-[300px]"
        role="img"
        aria-label={`Risk warning gauge showing ${clamped} out of 100`}
      >
        {/* Left Green wedge (0-33) */}
        <path
          d="M 32 140 A 108 108 0 0 1 86 46 L 140 140 Z"
          fill="#26CE88"
          stroke="#17245C"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        {/* Middle Marigold wedge (33-66) */}
        <path
          d="M 86 46 A 108 108 0 0 1 194 46 L 140 140 Z"
          fill="#FFC531"
          stroke="#17245C"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        {/* Right Red wedge (66-100) */}
        <path
          d="M 194 46 A 108 108 0 0 1 248 140 L 140 140 Z"
          fill="#DF2617"
          stroke="#17245C"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        {/* Exact SVG coordinate needle — mathematically pinned at center pivot (140, 140) */}
        <line
          x1="140"
          y1="140"
          x2={tipX}
          y2={tipY}
          stroke="#17245C"
          strokeWidth="9"
          strokeLinecap="round"
          style={reduced ? undefined : { transition: 'all 0.55s cubic-bezier(0.34, 1.4, 0.64, 1)' }}
        />
        <circle cx="140" cy="140" r="15" fill="#17245C" />
      </svg>
      <p className="font-display -mt-1 text-2xl font-extrabold tracking-tight text-[#17245C] sm:text-3xl">
        {badgeLabel}
      </p>
    </div>
  );
}
