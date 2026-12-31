import { AnimatePresence, motion } from 'motion/react';
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-react';
import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';

type ToastTone = 'success' | 'error' | 'info';

interface ToastItem {
  id: number;
  message: string;
  tone: ToastTone;
}

interface ToastContextValue {
  notify: (message: string, tone?: ToastTone) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const notify = useCallback(
    (message: string, tone: ToastTone = 'info') => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setItems((prev) => [...prev.slice(-2), { id, message, tone }]);
      window.setTimeout(() => dismiss(id), 4200);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed left-1/2 top-[116px] z-[60] flex w-[calc(100%-24px)] max-w-sm -translate-x-1/2 flex-col gap-2 sm:left-auto sm:right-5 sm:top-[116px] sm:translate-x-0"
      >
        <AnimatePresence>
          {items.map((item) => {
            const bg =
              item.tone === 'success'
                ? 'bg-[#DCFCE7] border-[#17245C] text-[#0E6D47]'
                : item.tone === 'error'
                  ? 'bg-[#FFE6E3] border-[#17245C] text-[#9E1C13]'
                  : 'bg-white border-[#17245C] text-[#17245C]';
            const Icon =
              item.tone === 'success' ? CheckCircle2 : item.tone === 'error' ? AlertTriangle : Info;
            return (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, x: 24, scale: 0.95 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                exit={{ opacity: 0, x: 24, scale: 0.95 }}
                className={`pointer-events-auto flex items-start gap-2.5 rounded-2xl border-[3px] px-4 py-3 shadow-[0_4px_0_#17245C] ${bg}`}
              >
                <Icon className="mt-0.5 h-5 w-5 shrink-0" />
                <p className="flex-1 text-sm font-bold leading-snug">{item.message}</p>
                <button
                  type="button"
                  onClick={() => dismiss(item.id)}
                  aria-label="Dismiss notification"
                  className="rounded p-0.5 opacity-70 hover:opacity-100"
                >
                  <X className="h-4 w-4" />
                </button>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
}
