import type {
  AccountRiskItem,
  AttributionPolicy,
  CaseSummary,
  CheckResult,
  ComplaintDraft,
  HealthResponse,
  HoldAction,
  HoldDecisionResponse,
  HoldItem,
  InputKind,
  LedgerEntryItem,
  StoredCheck,
  TamperDemoResult,
  TraceResult,
  VerifyResult,
} from '../types/api';

function resolveBaseUrl(): string {
  const configured = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
  if (configured) return configured.replace(/\/+$/, '');
  // On deployed HTTPS origins (e.g. Vercel Services), talk to same-origin /api.
  if (typeof window !== 'undefined') {
    const host = window.location.hostname;
    if (host !== 'localhost' && host !== '127.0.0.1') {
      return '/api';
    }
  }
  return 'http://127.0.0.1:8000';
}

const BASE_URL = resolveBaseUrl();

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(
      `Could not reach the PaisaKavach API at ${BASE_URL}. Make sure the FastAPI backend is running.`,
      0
    );
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // Keep default detail message.
    }
    throw new ApiError(detail, response.status);
  }

  return (await response.json()) as T;
}

export const api = {
  getBaseUrl: () => BASE_URL,

  health: () => request<HealthResponse>('/health'),

  checkInput: (text: string, inputKind: InputKind, persist = true) =>
    request<CheckResult>('/check', {
      method: 'POST',
      body: JSON.stringify({ text, input_kind: inputKind, persist }),
    }),

  listChecks: () => request<{ checks: StoredCheck[]; retention_note: string }>('/checks'),

  deleteCheck: (checkId: string) =>
    request<{ deleted: boolean; id: string }>(`/checks/${encodeURIComponent(checkId)}`, {
      method: 'DELETE',
    }),

  listCases: () => request<{ cases: CaseSummary[]; default_case_id: string | null }>('/cases'),

  createCase: (payload: {
    title: string;
    summary?: string;
    victim_name: string;
    disputed_amount_paise: number;
    attribution_policy?: AttributionPolicy;
    related_check_id?: string | null;
    include_sample_hops?: boolean;
  }) =>
    request<CaseSummary>('/cases', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getCase: (caseId: string) => request<CaseSummary>(`/cases/${encodeURIComponent(caseId)}`),

  getTrail: (caseId: string, policy?: AttributionPolicy) =>
    request<TraceResult>(
      `/cases/${encodeURIComponent(caseId)}/trail${policy ? `?policy=${policy}` : ''}`
    ),

  getHolds: (caseId: string) =>
    request<{ case_id: string; holds: HoldItem[]; disclaimer: string }>(
      `/cases/${encodeURIComponent(caseId)}/holds`
    ),

  decideHold: (
    holdId: string,
    payload: { action: HoldAction; reviewer_label: string; note?: string; idempotency_key: string }
  ) =>
    request<HoldDecisionResponse>(`/holds/${encodeURIComponent(holdId)}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getComplaintDraft: (caseId: string) =>
    request<ComplaintDraft>(`/cases/${encodeURIComponent(caseId)}/complaint-draft`),

  getAccountRisk: (caseId: string) =>
    request<{ case_id: string; accounts: AccountRiskItem[]; separation_note: string }>(
      `/cases/${encodeURIComponent(caseId)}/account-risk`
    ),

  getLedger: (caseId: string) =>
    request<{
      case_id: string;
      entries: LedgerEntryItem[];
      chain_type: string;
      not_a_blockchain: boolean;
    }>(`/cases/${encodeURIComponent(caseId)}/ledger`),

  verifyCase: (caseId: string) =>
    request<VerifyResult>(`/cases/${encodeURIComponent(caseId)}/verify`),

  runTamperDemo: (caseId: string) =>
    request<TamperDemoResult>(`/cases/${encodeURIComponent(caseId)}/verify/tamper-demo`, {
      method: 'POST',
    }),

  resetDemo: () =>
    request<{ reset: boolean; message: string; default_case_id: string }>('/demo/reset', {
      method: 'POST',
    }),
};
