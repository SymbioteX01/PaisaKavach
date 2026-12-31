import { Check, Home, RotateCcw, Scale, SearchCheck, ShieldCheck, Waypoints } from 'lucide-react';
import { type ReactNode, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useCaseContext } from '../../app/CaseContext';
import { formatINR } from '../../lib/money';
import { Modal } from '../ui/Modal';
import { StickerButton } from '../ui/StickerButton';
import { useToast } from '../ui/Toast';

const STEPS = [
  { key: 'check', label: 'Check', path: '/check', icon: SearchCheck },
  { key: 'chase', label: 'Chase', path: '/chase', icon: Waypoints },
  { key: 'clear', label: 'Clear', path: '/clear', icon: Scale },
  { key: 'verify', label: 'Verify', path: '/verify', icon: ShieldCheck },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const { activeCase, completedStages, resetDemo, resettingDemo, health } = useCaseContext();
  const { notify } = useToast();
  const [confirmResetOpen, setConfirmResetOpen] = useState(false);

  const handleConfirmReset = async () => {
    try {
      await resetDemo();
      setConfirmResetOpen(false);
      notify('Demo reset complete. Asha’s ₹10,000 case is restored.', 'success');
    } catch {
      notify('Failed to reset demo. Check if the backend is running.', 'error');
    }
  };

  return (
    <div className="canvas-dots min-h-screen bg-[#F3F9FF] text-[#17245C] pb-28 md:pb-12">
      {/* Persistent Honesty + Demo Environment Strip */}
      <div className="border-b-2 border-[#17245C] bg-[#FFF7D6] px-4 py-1.5 text-center text-xs font-extrabold text-[#17245C]">
        <span className="inline-flex flex-wrap items-center justify-center gap-x-2 gap-y-0.5">
          <span className="rounded-full border border-[#17245C] bg-[#FFC531] px-2 py-0.5 text-[11px] uppercase tracking-wider">
            Demo data
          </span>
          <span>Synthetic environment. No real bank connection. No real funds are frozen.</span>
          {health && (
            <span className="hidden text-[#465384] sm:inline">
              • API {health.status === 'ok' ? 'connected' : 'degraded'} ({health.database_mode === 'sqlite_fallback' ? 'SQLite dev' : 'PostgreSQL'})
            </span>
          )}
        </span>
      </div>

      {/* Persistent Desktop/Tablet Top Navigation Bar */}
      <header className="sticky top-0 z-30 border-b-[3px] border-[#17245C] bg-[#F3F9FF]/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-[1180px] items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link
            to="/"
            className="flex shrink-0 items-center gap-2.5 rounded-full focus-visible:outline-offset-4"
            aria-label="PaisaKavach Home"
          >
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl border-[3px] border-[#17245C] bg-[#16B978] shadow-[0_3px_0_#17245C]">
              <svg viewBox="0 0 28 28" className="h-6 w-6" aria-hidden="true">
                <path d="M14 3 L23 7 C23 16 20 22 14 25 C8 22 5 16 5 7 Z" fill="#16B978" stroke="#17245C" strokeWidth="2.5" strokeLinejoin="round" />
                <text x="14" y="18" textAnchor="middle" fill="#FFFFFF" fontSize="12" fontWeight="900">₹</text>
              </svg>
            </span>
            <span className="font-display text-xl font-extrabold leading-none text-[#17245C] sm:text-2xl">
              PaisaKavach
            </span>
          </Link>

          {/* Desktop step bar: CHECK | CHASE | CLEAR | VERIFY */}
          <nav aria-label="Investigation workflow" className="hidden items-center gap-1.5 rounded-full border-[3px] border-[#17245C] bg-white p-1 shadow-[0_3px_0_#17245C] md:flex">
            <Link
              to="/"
              className={`flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm font-extrabold transition ${
                pathname === '/' ? 'bg-[#FFC531] text-[#17245C]' : 'text-[#465384] hover:bg-[#E8F2FF] hover:text-[#17245C]'
              }`}
            >
              <Home className="h-4 w-4" />
              <span>Home</span>
            </Link>
            {STEPS.map((step, index) => {
              const Icon = step.icon;
              const isActive = pathname === step.path;
              const isDone = completedStages[step.key];
              return (
                <div key={step.key} className="flex items-center">
                  {index > 0 && <span className="mx-0.5 text-xs font-black text-[#17245C]/30">›</span>}
                  <Link
                    to={step.path}
                    aria-current={isActive ? 'page' : undefined}
                    className={`flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm font-extrabold transition ${
                      isActive
                        ? 'bg-[#FFC531] text-[#17245C]'
                        : 'text-[#17245C] hover:bg-[#E8F2FF]'
                    }`}
                  >
                    {isDone && !isActive ? (
                      <Check className="h-4 w-4 text-[#16B978]" strokeWidth={3} />
                    ) : (
                      <Icon className="h-4 w-4" />
                    )}
                    <span>{step.label}</span>
                  </Link>
                </div>
              );
            })}
          </nav>

          {/* Active case context pill + Reset Demo button */}
          <div className="flex items-center gap-2">
            {activeCase && (
              <Link
                to="/chase"
                className="hidden items-center gap-1.5 rounded-full border-2 border-[#17245C] bg-white px-3 py-1 text-xs font-extrabold text-[#17245C] hover:bg-[#E8F2FF] lg:inline-flex"
                title={activeCase.title}
              >
                <span className="h-2.5 w-2.5 rounded-full bg-[#FF6B5E]" />
                <span className="max-w-[130px] truncate">{activeCase.victim_label}</span>
                <span className="font-mono">{formatINR(activeCase.disputed_amount_paise)}</span>
              </Link>
            )}
            <button
              type="button"
              onClick={() => setConfirmResetOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#17245C] bg-white px-3 py-1.5 text-xs font-extrabold text-[#17245C] shadow-[0_2px_0_#17245C] hover:bg-[#FFF7D6] active:translate-y-0.5"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Reset demo</span>
            </button>
          </div>
        </div>
      </header>

      {/* Page content */}
      <main className="mx-auto max-w-[1180px] px-4 pt-5 sm:px-6 sm:pt-7">{children}</main>

      {/* Persistent Mobile Bottom Pill Nav (mirrors PDF mockup with all 5 destinations fitting cleanly at 375px) */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-3 left-1/2 z-40 w-[calc(100%-20px)] max-w-[440px] -translate-x-1/2 rounded-full border-[3px] border-[#17245C] bg-white p-1.5 shadow-[0_5px_0_#17245C] md:hidden"
      >
        <div className="grid grid-cols-5 gap-1">
          <Link
            to="/"
            className={`flex flex-col items-center justify-center rounded-full py-1.5 text-[11px] font-extrabold leading-tight ${
              pathname === '/' ? 'bg-[#FFC531] text-[#17245C]' : 'text-[#17245C]'
            }`}
          >
            <Home className="h-4 w-4" />
            <span>Home</span>
          </Link>
          {STEPS.map((step) => {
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

      {/* Reset Demo Confirmation Modal */}
      <Modal
        open={confirmResetOpen}
        onClose={() => setConfirmResetOpen(false)}
        title="Reset synthetic demo?"
      >
        <p className="text-sm font-semibold text-[#465384]">
          This restores Asha’s exact ₹10,000 demo scenario, Meera’s secondary scenario, proposed
          holds, and the verified audit log back to their starting state. Custom demo cases added
          during this session will be removed.
        </p>
        <div className="mt-5 flex flex-wrap justify-end gap-3">
          <StickerButton variant="white" onClick={() => setConfirmResetOpen(false)}>
            Cancel
          </StickerButton>
          <StickerButton variant="yellow" disabled={resettingDemo} onClick={handleConfirmReset}>
            {resettingDemo ? 'Resetting…' : 'Restore demo data'}
          </StickerButton>
        </div>
      </Modal>
    </div>
  );
}
