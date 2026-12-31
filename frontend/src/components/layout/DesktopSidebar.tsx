import {
  Check,
  Home,
  RotateCcw,
  Scale,
  SearchCheck,
  ShieldCheck,
  Waypoints,
} from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import { useCaseContext } from '../../app/CaseContext';
import { formatINR } from '../../lib/money';
import { Badge } from '../ui/Badge';

const NAV_ITEMS = [
  { key: 'home', step: '', label: 'Overview', desc: 'Command center', path: '/', icon: Home, accent: 'bg-[#2F6BFF]' },
  { key: 'check', step: '1', label: 'Check', desc: 'Spot scam signs', path: '/check', icon: SearchCheck, accent: 'bg-[#FF6B5E]' },
  { key: 'chase', step: '2', label: 'Chase', desc: 'Trace money flow', path: '/chase', icon: Waypoints, accent: 'bg-[#5E42F3]' },
  { key: 'clear', step: '3', label: 'Clear', desc: 'Proportionate hold', path: '/clear', icon: Scale, accent: 'bg-[#16B978]' },
  { key: 'verify', step: '4', label: 'Verify', desc: 'Sealed audit log', path: '/verify', icon: ShieldCheck, accent: 'bg-[#FFC531]' },
] as const;

export function DesktopSidebar({ onRequestReset }: { onRequestReset: () => void }) {
  const { pathname } = useLocation();
  const { cases, activeCaseId, activeCase, setActiveCaseId, completedStages, health } =
    useCaseContext();

  return (
    <aside
      aria-label="Desktop sidebar navigation"
      className="sticky top-0 hidden h-screen w-[272px] shrink-0 flex-col border-r-[3px] border-[#17245C] bg-white lg:flex"
    >
      {/* Brand Header */}
      <div className="border-b-[3px] border-[#17245C] bg-[#2F6BFF] px-5 py-5 text-white">
        <Link to="/" className="flex items-center gap-3">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border-[3px] border-[#17245C] bg-[#26CE88] shadow-[0_3px_0_#17245C]">
            <svg viewBox="0 0 28 28" className="h-6 w-6" aria-hidden="true">
              <path
                d="M14 3 L23 7 C23 16 20 22 14 25 C8 22 5 16 5 7 Z"
                fill="#26CE88"
                stroke="#17245C"
                strokeWidth="2.5"
                strokeLinejoin="round"
              />
              <text x="14" y="18" textAnchor="middle" fill="#FFFFFF" fontSize="12" fontWeight="900">
                ₹
              </text>
            </svg>
          </span>
          <div>
            <p className="font-display text-2xl font-extrabold leading-none text-white">
              PaisaKavach
            </p>
            <p className="mt-1 text-[11px] font-bold text-[#FFF3BF]">Investigation Workbench</p>
          </div>
        </Link>
      </div>

      {/* Active Case Switcher */}
      <div className="border-b-2 border-[#17245C]/15 px-4 py-4">
        <label
          htmlFor="sidebar-case-select"
          className="text-[11px] font-extrabold uppercase tracking-wider text-[#465384]"
        >
          Active demo case
        </label>
        <select
          id="sidebar-case-select"
          value={activeCaseId}
          onChange={(e) => setActiveCaseId(e.target.value)}
          className="mt-1.5 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 text-xs font-extrabold text-[#17245C] focus:bg-white"
        >
          {cases.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
        {activeCase && (
          <div className="mt-2 flex items-center justify-between text-xs font-bold text-[#465384]">
            <span>Disputed amount</span>
            <span className="font-mono font-extrabold text-[#17245C]">
              {formatINR(activeCase.disputed_amount_paise)}
            </span>
          </div>
        )}
      </div>

      {/* Vertical Investigation Stepper */}
      <nav aria-label="Workflow steps" className="flex-1 space-y-1.5 overflow-y-auto px-3 py-4">
        <p className="px-2 pb-1 text-[11px] font-extrabold uppercase tracking-wider text-[#6472A0]">
          Workflow
        </p>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.path;
          const isDone =
            item.key !== 'home' ? completedStages[item.key] : false;

          return (
            <Link
              key={item.key}
              to={item.path}
              aria-current={isActive ? 'page' : undefined}
              className={`group flex items-center gap-3 rounded-2xl border-2 px-3 py-2.5 transition ${
                isActive
                  ? 'border-[#17245C] bg-[#FFF3BF] shadow-[0_3px_0_#17245C]'
                  : 'border-transparent hover:border-[#17245C]/25 hover:bg-[#F3F9FF]'
              }`}
            >
              <span
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 border-[#17245C] text-white ${
                  isDone && !isActive ? 'bg-[#16B978]' : item.accent
                } ${item.key === 'verify' ? '!text-[#17245C]' : ''}`}
              >
                {isDone && !isActive ? (
                  <Check className="h-4 w-4" strokeWidth={3} />
                ) : (
                  <Icon className="h-4 w-4" strokeWidth={2.4} />
                )}
              </span>
              <div className="min-w-0 flex-1">
                <p className="font-display text-base font-extrabold leading-tight text-[#17245C]">
                  {item.step ? `${item.step}. ${item.label}` : item.label}
                </p>
                <p className="truncate text-[11px] font-bold text-[#465384]">{item.desc}</p>
              </div>
              {isActive && (
                <span className="h-2.5 w-2.5 rounded-full border border-[#17245C] bg-[#FF6B5E]" />
              )}
            </Link>
          );
        })}
      </nav>

      {/* Bottom Environment Status + Reset */}
      <div className="space-y-2.5 border-t-[3px] border-[#17245C] bg-[#FFFDF2] p-4">
        <div className="rounded-xl border-2 border-[#17245C] bg-[#FFF7D6] p-2.5">
          <div className="flex items-center justify-between gap-2">
            <Badge tone="yellow" className="px-2 py-0.5 text-[10px] uppercase">
              Demo data
            </Badge>
            <span className="flex items-center gap-1 text-[10px] font-extrabold text-[#0E6D47]">
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.status === 'ok' ? 'bg-[#16B978]' : 'bg-[#FF6B5E]'
                }`}
              />
              {health?.status === 'ok'
                ? health.database_mode === 'sqlite_fallback'
                  ? 'SQLite'
                  : 'Postgres'
                : 'Offline'}
            </span>
          </div>
          <p className="mt-1.5 text-[11px] font-bold leading-snug text-[#7A4B00]">
            No real bank connection. No real funds are frozen.
          </p>
        </div>

        <button
          type="button"
          onClick={onRequestReset}
          className="flex w-full items-center justify-center gap-2 rounded-full border-2 border-[#17245C] bg-white px-4 py-2 text-xs font-extrabold text-[#17245C] shadow-[0_3px_0_#17245C] hover:bg-[#FFF7D6] active:translate-y-0.5"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Reset demo data</span>
        </button>
      </div>
    </aside>
  );
}
