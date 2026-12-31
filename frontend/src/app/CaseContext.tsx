import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { api, ApiError } from '../lib/api';
import type { CaseSummary, CheckResult, HealthResponse } from '../types/api';

interface CaseContextValue {
  health: HealthResponse | null;
  cases: CaseSummary[];
  activeCaseId: string;
  activeCase: CaseSummary | null;
  loadingCases: boolean;
  apiError: string | null;
  lastCheck: CheckResult | null;
  completedStages: {
    check: boolean;
    chase: boolean;
    clear: boolean;
    verify: boolean;
  };
  setActiveCaseId: (caseId: string) => void;
  setLastCheck: (res: CheckResult | null) => void;
  markStageComplete: (stage: 'check' | 'chase' | 'clear' | 'verify') => void;
  refreshCases: (preferredCaseId?: string) => Promise<void>;
  resetDemo: () => Promise<void>;
  resettingDemo: boolean;
}

const CaseContext = createContext<CaseContextValue | null>(null);

export function CaseProvider({ children }: { children: ReactNode }) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [activeCaseId, setActiveCaseId] = useState<string>('case_asha_001');
  const [loadingCases, setLoadingCases] = useState<boolean>(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [lastCheck, setLastCheck] = useState<CheckResult | null>(null);
  const [resettingDemo, setResettingDemo] = useState<boolean>(false);
  const [completedStages, setCompletedStages] = useState({
    check: false,
    chase: false,
    clear: false,
    verify: false,
  });

  const refreshCases = useCallback(async (preferredCaseId?: string) => {
    setLoadingCases(true);
    setApiError(null);
    try {
      const [h, c] = await Promise.all([api.health(), api.listCases()]);
      setHealth(h);
      setCases(c.cases);
      if (preferredCaseId && c.cases.some((item) => item.id === preferredCaseId)) {
        setActiveCaseId(preferredCaseId);
      } else {
        setActiveCaseId((current) => {
          if (c.cases.some((item) => item.id === current)) return current;
          return c.default_case_id || c.cases[0]?.id || 'case_asha_001';
        });
      }
    } catch (err) {
      setApiError(err instanceof ApiError ? err.message : 'Unable to connect to backend API.');
    } finally {
      setLoadingCases(false);
    }
  }, []);

  useEffect(() => {
    void refreshCases();
  }, [refreshCases]);

  const markStageComplete = useCallback((stage: 'check' | 'chase' | 'clear' | 'verify') => {
    setCompletedStages((prev) => (prev[stage] ? prev : { ...prev, [stage]: true }));
  }, []);

  const resetDemo = useCallback(async () => {
    setResettingDemo(true);
    try {
      const res = await api.resetDemo();
      setLastCheck(null);
      setCompletedStages({ check: false, chase: false, clear: false, verify: false });
      await refreshCases(res.default_case_id || 'case_asha_001');
    } finally {
      setResettingDemo(false);
    }
  }, [refreshCases]);

  const activeCase = cases.find((item) => item.id === activeCaseId) ?? cases[0] ?? null;

  return (
    <CaseContext.Provider
      value={{
        health,
        cases,
        activeCaseId,
        activeCase,
        loadingCases,
        apiError,
        lastCheck,
        completedStages,
        setActiveCaseId,
        setLastCheck,
        markStageComplete,
        refreshCases,
        resetDemo,
        resettingDemo,
      }}
    >
      {children}
    </CaseContext.Provider>
  );
}

export function useCaseContext() {
  const ctx = useContext(CaseContext);
  if (!ctx) throw new Error('useCaseContext must be used inside CaseProvider');
  return ctx;
}
