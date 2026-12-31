import { motion } from 'motion/react';
import { formatINR } from '../lib/money';
import { useReducedMotionSafe } from '../hooks/useReducedMotionSafe';

export function BalanceJar({
  totalBalancePaise,
  proposedHoldPaise,
  unattributedPaise,
  withdrawnPaise = 0,
}: {
  totalBalancePaise: number;
  proposedHoldPaise: number;
  unattributedPaise: number;
  withdrawnPaise?: number;
}) {
  const reduced = useReducedMotionSafe();
  const safeTotal = Math.max(1, totalBalancePaise);
  const holdFraction = Math.min(1, Math.max(0, proposedHoldPaise / safeTotal));
  // Ensure even a tiny hold (like ₹2k of ₹50k = 4%) is clearly visible in the ring!
  const visibleFraction = proposedHoldPaise > 0 ? Math.max(holdFraction, 0.04) : 0;

  const radius = 84;
  const circumference = 2 * Math.PI * radius;
  const holdStroke = circumference * visibleFraction;

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative flex items-center justify-center">
        {/* Decorative floating rupee coins echoing the sticker-book layout */}
        <svg
          viewBox="0 0 320 220"
          className="w-full max-w-[330px]"
          role="img"
          aria-label={`Balance split showing ${formatINR(unattributedPaise)} unattributed and ${formatINR(proposedHoldPaise)} proposed for review out of ${formatINR(totalBalancePaise)}`}
        >
          {/* Floating left coin */}
          <circle cx="38" cy="64" r="21" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
          <text x="38" y="72" textAnchor="middle" fill="#17245C" fontSize="22" fontWeight="800" fontFamily="Baloo 2, Nunito, sans-serif">₹</text>

          {/* Floating right coin */}
          <circle cx="282" cy="156" r="22" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
          <text x="282" y="164" textAnchor="middle" fill="#17245C" fontSize="22" fontWeight="800" fontFamily="Baloo 2, Nunito, sans-serif">₹</text>

          {/* White sparkle */}
          <g transform="translate(274, 48)">
            <line x1="-8" y1="0" x2="8" y2="0" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
            <line x1="0" y1="-8" x2="0" y2="8" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
          </g>

          {/* Outer ink border of ring */}
          <circle cx="160" cy="110" r="102" fill="#FFFFFF" stroke="#17245C" strokeWidth="4" />
          {/* Background free-to-use ring track */}
          <circle cx="160" cy="110" r={radius} fill="none" stroke="#FFFFFF" strokeWidth="30" />

          {/* Proposed-for-review marigold slice */}
          <motion.circle
            cx="160"
            cy="110"
            r={radius}
            fill="none"
            stroke="#FFC531"
            strokeWidth="30"
            strokeLinecap="butt"
            transform="rotate(-90 160 110)"
            strokeDasharray={`${holdStroke} ${circumference}`}
            initial={{ strokeDashoffset: holdStroke }}
            animate={{ strokeDashoffset: 0 }}
            transition={reduced ? { duration: 0 } : { duration: 0.75, ease: 'easeOut' }}
          />

          {/* Inner ink border forming crisp donut jar */}
          <circle cx="160" cy="110" r="68" fill="#FFFFFF" stroke="#17245C" strokeWidth="4" />

          <text x="160" y="99" textAnchor="middle" fill="#17245C" fontSize="14" fontWeight="700" fontFamily="Nunito, sans-serif">
            Free to use
          </text>
          <text x="160" y="130" textAnchor="middle" fill="#17245C" fontSize="28" fontWeight="800" fontFamily="Baloo 2, Nunito, sans-serif">
            {formatINR(unattributedPaise)}
          </text>
        </svg>
      </div>

      {/* Compact proportion bar underneath for instant visual clarity */}
      <div className="w-full max-w-sm rounded-2xl border-[3px] border-[#17245C] bg-white p-3 shadow-[0_3px_0_#17245C]">
        <div className="mb-1.5 flex items-center justify-between text-xs font-extrabold text-[#17245C]">
          <span>Proposed hold: {Math.round(holdFraction * 1000) / 10}%</span>
          <span>Unattributed: {Math.round((1 - holdFraction) * 1000) / 10}%</span>
        </div>
        <div className="flex h-4 w-full overflow-hidden rounded-full border-2 border-[#17245C] bg-[#F3F9FF]">
          <motion.div
            className="h-full bg-[#FFC531]"
            initial={{ width: 0 }}
            animate={{ width: `${visibleFraction * 100}%` }}
            transition={reduced ? { duration: 0 } : { duration: 0.6 }}
          />
          <div className="h-full flex-1 bg-[#16B978]" />
        </div>
        {withdrawnPaise > 0 && (
          <p className="mt-2 text-center text-xs font-bold text-[#465384]">
            Note: {formatINR(withdrawnPaise)} left the network as cash and is shown separately (not in this balance).
          </p>
        )}
      </div>
    </div>
  );
}
