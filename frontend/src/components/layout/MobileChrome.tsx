import { Home, RotateCcw, Scale, SearchCheck, ShieldCheck, Waypoints } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

const MOBILE_STEPS = [
  { key: 'home', label: 'Home', path: '/', icon: Home },
  { key: 'check', label: 'Check', path: '/check', icon: SearchCheck },
  { key: 'chase', label: 'Chase', path: '/chase', icon: Waypoints },
  { key: 'clear', label: 'Clear', path: '/clear', icon: Scale },
  { key: 'verify', label: 'Verify', path: '/verify', icon: ShieldCheck },
] as const;

export function MobileChrome({ onRequestReset }: { onRequestReset: () => void }) {
  const { pathname } = useLocation();

  return (
    <>
      {/* Mobile / Tablet Honesty Strip */}
      <div className="border-b-2 border-[#17245C] bg-[#FFF7D6] px-3 py-1.5 text-center text-[11px] font-extrabold text-[#17245C] lg:hidden">
        <span className="mr-1.5 rounded-full border border-[#17245C] bg-[#FFC531] px-2 py-0.5 text-[10px] uppercase">
          Demo data
        </span>
        No real bank connection. No real funds frozen.
      </div>

      {/* Mobile Compact Header */}
      <header className="sticky top-0 z-30 border-b-[3px] border-[#17245C] bg-[#F3F9FF]/95 px-4 py-2.5 backdrop-blur-sm lg:hidden">
        <div className="flex items-center justify-between gap-2">
          <Link to="/" className="flex items-center gap-2" aria-label="PaisaKavach Home">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border-[3px] border-[#17245C] bg-[#16B978] shadow-[0_2px_0_#17245C]">
              <svg viewBox="0 0 28 28" className="h-5 w-5" aria-hidden="true">
                <path
                  d="M14 3 L23 7 C23 16 20 22 14 25 C8 22 5 16 5 7 Z"
                  fill="#16B978"
                  stroke="#17245C"
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
                <text x="14" y="18" textAnchor="middle" fill="#FFFFFF" fontSize="12" fontWeight="900">
                  ₹
                </text>
              </svg>
            </span>
            <span className="font-display text-xl font-extrabold leading-none text-[#17245C]">
              PaisaKavach
            </span>
          </Link>

          <button
            type="button"
            onClick={onRequestReset}
            className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#17245C] bg-white px-3 py-1 text-xs font-extrabold text-[#17245C] shadow-[0_2px_0_#17245C]"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Reset</span>
          </button>
        </div>
      </header>

      {/* Mobile Floating Bottom Pill Nav (mirrors PDF mockup cleanly at 375px) */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-3 left-1/2 z-40 w-[calc(100%-20px)] max-w-[440px] -translate-x-1/2 rounded-full border-[3px] border-[#17245C] bg-white p-1.5 shadow-[0_5px_0_#17245C] lg:hidden"
      >
        <div className="grid grid-cols-5 gap-1">
          {MOBILE_STEPS.map((step) => {
            const Icon = step.icon;
            const isActive = pathname === step.path;
            return (
              <Link
                key={step.key}
                to={step.path}
                aria-current={isActive ? 'page' : undefined}
                className={`flex flex-col items-center justify-center rounded-full py-1.5 text-[11px] font-extrabold leading-tight ${
                  isActive ? 'bg-[#FFC531] text-[#17245C]' : 'text-[#17245C]'
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{step.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </>
  );
}
