import type { ReactNode } from 'react';

type BadgeTone = 'neutral' | 'blue' | 'green' | 'yellow' | 'coral';

const toneClasses: Record<BadgeTone, string> = {
  neutral: 'bg-[#E8F2FF] text-[#17245C] border-[#17245C]',
  blue: 'bg-[#E6EEFF] text-[#1D4ED8] border-[#17245C]',
  green: 'bg-[#DCFCE7] text-[#0E6D47] border-[#17245C]',
  yellow: 'bg-[#FFF3BF] text-[#7A4B00] border-[#17245C]',
  coral: 'bg-[#FFE6E3] text-[#9E1C13] border-[#17245C]',
};

export function Badge({
  tone = 'neutral',
  children,
  className = '',
}: {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border-2 px-3 py-1 text-xs font-extrabold tracking-wide ${toneClasses[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
