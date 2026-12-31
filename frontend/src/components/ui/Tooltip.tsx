import { HelpCircle } from 'lucide-react';
import { useState } from 'react';

export function InfoTooltip({ text, label = 'More information' }: { text: string; label?: string }) {
  const [open, setOpen] = useState(false);

  return (
    <span className="relative inline-flex items-center">
      <button
        type="button"
        aria-label={label}
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onBlur={() => setOpen(false)}
        className="inline-flex h-5 w-5 items-center justify-center rounded-full text-[#465384] hover:text-[#17245C]"
      >
        <HelpCircle className="h-4 w-4" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 z-40 mb-2 w-60 -translate-x-1/2 rounded-xl border-2 border-[#17245C] bg-[#17245C] px-3 py-2 text-xs font-semibold leading-snug text-white shadow-lg"
        >
          {text}
        </span>
      )}
    </span>
  );
}
