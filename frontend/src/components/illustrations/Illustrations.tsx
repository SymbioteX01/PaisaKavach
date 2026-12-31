import { motion } from 'motion/react';
import { useReducedMotionSafe } from '../../hooks/useReducedMotionSafe';

export type MascotMood = 'happy' | 'curious' | 'alert' | 'verified';

export function CoinSticker({ size = 48, className = '' }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 56 56"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <circle cx="28" cy="28" r="24" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
      <text
        x="28"
        y="36"
        textAnchor="middle"
        fill="#17245C"
        fontSize="26"
        fontWeight="800"
        fontFamily="Baloo 2, Nunito, sans-serif"
      >
        ₹
      </text>
    </svg>
  );
}

function PlusSparkle({ x, y, size = 18 }: { x: number; y: number; size?: number }) {
  const half = size / 2;
  return (
    <g transform={`translate(${x}, ${y})`}>
      <line x1={-half} y1="0" x2={half} y2="0" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
      <line x1="0" y1={-half} x2="0" y2={half} stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
    </g>
  );
}

export function ShieldMascot({
  mood = 'happy',
  className = '',
}: {
  mood?: MascotMood;
  className?: string;
}) {
  const reduced = useReducedMotionSafe();

  const mouthPath =
    mood === 'alert'
      ? 'M 98 118 Q 120 104 142 118'
      : mood === 'curious'
        ? 'M 103 114 Q 120 116 137 110'
        : mood === 'verified'
          ? 'M 94 108 Q 120 132 146 108'
          : 'M 95 109 Q 120 128 145 109';

  const shieldColor = mood === 'alert' ? '#FFC531' : '#25CE88';

  return (
    <motion.svg
      viewBox="0 0 260 190"
      className={className}
      role="img"
      aria-label="PaisaKavach friendly shield mascot protecting rupee coins"
      animate={reduced ? undefined : { y: mood === 'curious' ? -4 : 0, scale: mood === 'verified' ? 1.03 : 1 }}
      transition={{ type: 'spring', stiffness: 280, damping: 20 }}
    >
      <motion.g
        animate={reduced ? undefined : { y: [0, -5, 0] }}
        transition={{ repeat: Infinity, duration: 3.4, ease: 'easeInOut' }}
      >
        <circle cx="42" cy="60" r="24" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
        <text
          x="42"
          y="69"
          textAnchor="middle"
          fill="#17245C"
          fontSize="26"
          fontWeight="800"
          fontFamily="Baloo 2, Nunito, sans-serif"
        >
          ₹
        </text>
      </motion.g>

      <motion.g
        animate={reduced ? undefined : { y: [0, 5, 0] }}
        transition={{ repeat: Infinity, duration: 3.8, ease: 'easeInOut', delay: 0.3 }}
      >
        <circle cx="218" cy="118" r="28" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
        <text
          x="218"
          y="128"
          textAnchor="middle"
          fill="#17245C"
          fontSize="30"
          fontWeight="800"
          fontFamily="Baloo 2, Nunito, sans-serif"
        >
          ₹
        </text>
      </motion.g>

      <PlusSparkle x={208} y={38} size={18} />
      <PlusSparkle x={44} y={134} size={18} />

      <g transform="translate(10, 0)">
        <path
          d="M 120 18 L 180 42 C 180 112 162 152 120 174 C 78 152 60 112 60 42 Z"
          fill={shieldColor}
          stroke="#17245C"
          strokeWidth="5"
          strokeLinejoin="round"
        />
        <path
          d="M 120 30 L 166 49 C 166 105 153 139 120 158"
          fill="none"
          stroke="rgba(255,255,255,0.28)"
          strokeWidth="6"
          strokeLinecap="round"
        />
        <circle cx="101" cy="84" r="7.5" fill="#17245C" />
        <circle cx="139" cy="84" r="7.5" fill="#17245C" />
        {mood !== 'alert' && (
          <>
            <circle cx="99" cy="81.5" r="2.2" fill="#FFFFFF" />
            <circle cx="137" cy="81.5" r="2.2" fill="#FFFFFF" />
          </>
        )}
        <path d={mouthPath} fill="none" stroke="#17245C" strokeWidth="4.8" strokeLinecap="round" />
        {mood === 'verified' && (
          <g transform="translate(154, 122)">
            <circle cx="16" cy="16" r="16" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
            <path d="M9 16.5 L14 21.5 L23 11.5" stroke="#17245C" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" fill="none" />
          </g>
        )}
      </g>
    </motion.svg>
  );
}

export function MagnifierIllustration({ className = 'w-12 h-12' }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" fill="none" className={className} aria-hidden="true">
      <circle cx="27" cy="27" r="16" fill="#FFFFFF" stroke="#17245C" strokeWidth="3.5" />
      <circle cx="27" cy="27" r="9.5" fill="#FFC531" stroke="#17245C" strokeWidth="2.5" />
      <text x="27" y="31.5" textAnchor="middle" fill="#17245C" fontSize="12" fontWeight="800">₹</text>
      <path d="M39 39 L54 54" stroke="#17245C" strokeWidth="6" strokeLinecap="round" />
      <path d="M39 39 L54 54" stroke="#FFE6E3" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function FlowIllustration({ className = 'w-12 h-12' }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" fill="none" className={className} aria-hidden="true">
      <path d="M16 18 C 36 10, 48 24, 32 34 C 18 42, 30 52, 48 46" stroke="#17245C" strokeWidth="3.5" strokeDasharray="5 4" strokeLinecap="round" />
      <circle cx="15" cy="18" r="8" fill="#FFFFFF" stroke="#17245C" strokeWidth="3" />
      <circle cx="32" cy="34" r="9" fill="#FF6B5E" stroke="#17245C" strokeWidth="3" />
      <circle cx="49" cy="46" r="8" fill="#16B978" stroke="#17245C" strokeWidth="3" />
      <text x="32" y="38.5" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="800">₹</text>
    </svg>
  );
}

export function ShieldCoinIllustration({ className = 'w-12 h-12' }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" fill="none" className={className} aria-hidden="true">
      <path
        d="M32 8 L52 16 C52 36 45 49 32 56 C19 49 12 36 12 16 Z"
        fill="#FFFFFF"
        stroke="#17245C"
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <circle cx="32" cy="31" r="11" fill="#FFC531" stroke="#17245C" strokeWidth="3" />
      <text x="32" y="36" textAnchor="middle" fill="#17245C" fontSize="14" fontWeight="800">₹</text>
    </svg>
  );
}

export function ClipboardSealIllustration({
  isValid = true,
  className = '',
}: {
  isValid?: boolean | null;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 260 176"
      className={className}
      role="img"
      aria-label="Case record clipboard with verification seal"
    >
      <circle cx="44" cy="96" r="22" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
      <text x="44" y="104" textAnchor="middle" fill="#17245C" fontSize="24" fontWeight="800" fontFamily="Baloo 2, Nunito, sans-serif">₹</text>

      <circle cx="218" cy="60" r="19" fill="#FFC531" stroke="#17245C" strokeWidth="3.5" />
      <text x="218" y="67" textAnchor="middle" fill="#17245C" fontSize="20" fontWeight="800" fontFamily="Baloo 2, Nunito, sans-serif">₹</text>

      <PlusSparkle x={210} y={132} size={16} />

      <rect x="82" y="28" width="96" height="128" rx="16" fill="#FFFFFF" stroke="#17245C" strokeWidth="4" />
      <rect x="107" y="16" width="46" height="22" rx="8" fill="#FF6B5E" stroke="#17245C" strokeWidth="3.5" />

      <path d="M100 66 L108 74 L121 59" stroke="#17245C" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <line x1="130" y1="67" x2="162" y2="67" stroke="#17245C" strokeWidth="4" strokeLinecap="round" />

      <path d="M100 100 L108 108 L121 93" stroke="#17245C" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <line x1="130" y1="101" x2="162" y2="101" stroke="#17245C" strokeWidth="4" strokeLinecap="round" />

      <line x1="102" y1="130" x2="148" y2="130" stroke="#CBD5E1" strokeWidth="4" strokeLinecap="round" />

      <circle
        cx="172"
        cy="132"
        r="20"
        fill={isValid === false ? '#FF6B5E' : '#16B978'}
        stroke="#17245C"
        strokeWidth="3.5"
      />
      {isValid === false ? (
        <path d="M165 125 L179 139 M179 125 L165 139" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
      ) : (
        <path d="M163 132 L169.5 138.5 L181 126" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      )}
    </svg>
  );
}
