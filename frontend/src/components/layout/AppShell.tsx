import { ArrowRight, RotateCcw } from 'lucide-react';
import { type ReactNode, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useCaseContext } from '../../app/CaseContext';
import { formatINR } from '../../lib/money';
import { Modal } from '../ui/Modal';
import { StickerButton } from '../ui/StickerButton';
import { useToast } from '../ui/Toast';
import { DesktopSidebar } from './DesktopSidebar';
import { MobileChrome } from './MobileChrome';

const PAGE_META: Record<string, { title: string; subtitle: string; next?: { label: string; path: string } }> = {
  '/': {
    title: 'Overview',
    subtitle: 'Catch the money, not the innocent',
    next: { label: 'Start Check', path: '/check' },
  },
  '/check': {
    title: '1. Check',
    subtitle: 'Offline scam-warning & format analysis',
    next: { label: 'Next: Chase', path: '/chase' },
  },
  '/chase': {
    title: '2. Chase',
    subtitle: 'Exact-paise money-flow tracing',
    next: { label: 'Next: Clear', path: '/clear' },
  },
  '/clear': {
    title: '3. Clear',
    subtitle: 'Proportionate hold recommendation & human review',
    next: { label: 'Next: Verify', path: '/verify' },
  },
  '/verify': {
    title: '4. Verify',
    subtitle: 'Tamper-evident SHA-256 audit log',
  },
};

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const { activeCase, resetDemo, resettingDemo } = useCaseContext();
  const { notify } = useToast();
  const [confirmResetOpen, setConfirmResetOpen] = useState(false);

  const meta = PAGE_META[pathname] ?? PAGE_META['/'];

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
    <div className="canvas-dots min-h-screen bg-[#F3F9FF] text-[#17245C]">
      {/* Mobile / Tablet Pocket App Chrome (< 1024px) */}
      <MobileChrome onRequestReset={() => setConfirmResetOpen(true)} />

      {/* Dual-mode container: Sidebar Workbench on Laptop/Desktop (lg:flex), Stacked Pocket UI on Mobile */}
      <div className="flex min-h-screen w-full">
        <DesktopSidebar onRequestReset={() => setConfirmResetOpen(true)} />

        <div className="flex min-w-0 flex-1 flex-col">
          {/* Desktop Slim Context Top Bar (>= 1024px) */}
          <header className="sticky top-0 z-20 hidden h-16 items-center justify-between gap-4 border-b-[3px] border-[#17245C] bg-[#F3F9FF]/95 px-7 backdrop-blur-sm lg:flex">
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-[#6472A0]">
                <span>Workspace</span>
                <span>›</span>
                <span className="text-[#17245C]">{meta.title}</span>
              </div>
              <p className="truncate text-sm font-bold text-[#465384]">{meta.subtitle}</p>
            </div>

            <div className="flex shrink-0 items-center gap-2.5">
              {activeCase && (
                <Link
                  to="/chase"
                  className="inline-flex items-center gap-2 rounded-full border-2 border-[#17245C] bg-white px-3.5 py-1.5 text-xs font-extrabold text-[#17245C] hover:bg-[#E8F2FF]"
                >
                  <span className="h-2.5 w-2.5 rounded-full bg-[#FF6B5E]" />
                  <span>{activeCase.victim_label}</span>
                  <span className="font-mono text-[#2F6BFF]">
                    {formatINR(activeCase.disputed_amount_paise)}
                  </span>
                </Link>
              )}
              <button
                type="button"
                onClick={() => setConfirmResetOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#17245C] bg-white px-3 py-1.5 text-xs font-extrabold text-[#17245C] hover:bg-[#FFF7D6]"
                title="Reset demo dataset"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Reset</span>
              </button>
              {meta.next && (
                <Link
                  to={meta.next.path}
                  className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#17245C] bg-[#FFC531] px-4 py-1.5 text-xs font-extrabold text-[#17245C] shadow-[0_2px_0_#17245C] hover:bg-[#F5B718]"
                >
                  <span>{meta.next.label}</span>
                  <ArrowRight className="h-3.5 w-3.5" strokeWidth={3} />
                </Link>
              )}
            </div>
          </header>

          {/* Main responsive content area */}
          <main className="mx-auto w-full max-w-[1380px] flex-1 px-4 pb-28 pt-5 sm:px-6 lg:px-8 lg:pb-12 lg:pt-6">
            {children}
          </main>
        </div>
      </div>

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
