export type VerdictLevel = 'green' | 'amber' | 'red';
export type InputKind = 'message' | 'upi_id';
export type AttributionPolicy = 'fifo' | 'pro_rata';
export type HoldStatus = 'proposed' | 'approved_demo' | 'pending_review' | 'rejected' | 'superseded';
export type HoldAction = 'approve_demo' | 'send_to_review' | 'reject';

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  database_connected: boolean;
  database_mode: string;
  demo_mode: boolean;
  real_bank_connection: boolean;
  tamper_demo_enabled: boolean;
}

export interface CheckReason {
  rule_id: string;
  category: string;
  short_tag: string;
  title: string;
  explanation: string;
  weight: number;
  matched_excerpt: string;
}

export interface CheckResult {
  id: string | null;
  persisted: boolean;
  created_at: string;
  input_kind: InputKind;
  input_sha256: string;
  input_preview: string;
  input_length: number;
  score: number;
  verdict: VerdictLevel;
  verdict_label: string;
  reasons: CheckReason[];
  all_signals: CheckReason[];
  combo_bonus_applied?: boolean;
  next_action: string;
  score_note: string;
  safety_guarantee_note: string;
  disclaimer: string;
}

export interface StoredCheck {
  id: string;
  input_kind: InputKind;
  input_preview: string;
  input_length: number;
  score: number;
  verdict: VerdictLevel;
  verdict_label: string;
  reasons: CheckReason[];
  next_action: string;
  created_at: string | null;
}

export interface CaseSummary {
  id: string;
  title: string;
  summary: string;
  victim_account_id: string;
  victim_label: string;
  disputed_amount_paise: number;
  disputed_amount_formatted: string;
  status: string;
  attribution_policy: AttributionPolicy;
  related_check_id: string | null;
  transaction_count: number;
  hold_count: number;
  demo_status: string;
  created_at: string;
  updated_at: string;
}

export interface TraceNode {
  account_id: string;
  holder_name: string;
  account_label: string;
  account_type: string;
  category: 'source' | 'retained' | 'passed_through' | 'withdrawn' | 'unresolved';
  opening_balance_paise: number;
  closing_balance_paise: number;
  total_in_paise: number;
  total_out_paise: number;
  attributed_in_paise: number;
  attributed_out_paise: number;
  attributed_retained_paise: number;
  other_claims_retained_paise: number;
  unrelated_balance_paise: number;
  proposed_hold_paise: number;
  is_hold_eligible: boolean;
  hop: number;
  shortfall_paise: number;
  uncertainty_flags: string[];
  supporting_tx_ids: string[];
}

export interface TraceEdge {
  tx_id: string;
  transaction_reference: string;
  from_account_id: string;
  to_account_id: string;
  destination_type: string;
  amount_paise: number;
  traced_amount_paise: number;
  other_claims_amount_paise: number;
  unrelated_amount_paise: number;
  occurred_at: string;
  is_traced: boolean;
  hop: number;
}

export interface TraceResult {
  case_id: string;
  policy: AttributionPolicy;
  policy_description: string;
  status: string;
  disputed_amount_paise: number;
  retained_in_accounts_paise: number;
  hold_eligible_total_paise: number;
  withdrawn_cash_paise: number;
  unresolved_paise: number;
  untraced_at_source_paise: number;
  total_accounted_paise: number;
  max_hop: number;
  cycle_detected: boolean;
  cycles: string[][];
  nodes: TraceNode[];
  edges: TraceEdge[];
  warnings: string[];
  facts_note: string;
}

export interface HoldItem {
  id: string;
  case_id: string;
  account_id: string;
  account_label: string;
  holder_name: string;
  proposed_amount_paise: number;
  account_total_balance_paise: number;
  unattributed_balance_paise: number;
  reasons: string[];
  supporting_tx_ids: string[];
  known_facts: string[];
  uncertainties: string[];
  status: HoldStatus;
  reviewed_by: string | null;
  decision_note: string | null;
  created_at: string;
  updated_at: string;
}

export interface HoldDecisionResponse {
  idempotent_replay: boolean;
  hold: HoldItem;
  message: string;
  real_bank_action: boolean;
}

export interface LedgerEntryItem {
  id: string;
  case_id: string;
  sequence_number: number;
  action: string;
  actor_label: string;
  payload: Record<string, unknown>;
  canonical_payload: string;
  previous_hash: string;
  current_hash: string;
  created_at: string;
}

export interface VerifyResult {
  case_id: string;
  is_valid: boolean;
  checked_count: number;
  algorithm: string;
  serialization_spec: string;
  headline: string;
  explanation: string;
  limitations_note: string;
  first_invalid_entry_id: string | null;
  first_invalid_sequence: number | null;
  failure_reason: string | null;
  entry_statuses: Record<string, string>;
}

export interface TamperDemoResult {
  database_unchanged: boolean;
  original_chain_valid: boolean;
  tampered_entry_id: string;
  tampered_sequence: number;
  tampered_action: string;
  tampered_field: string;
  original_value: unknown;
  tampered_value: unknown;
  tampered_chain_valid: boolean;
  failure_reason: string | null;
  headline: string;
  explanation: string;
  limitations_note: string;
}

export interface ComplaintDraft {
  case_id: string;
  status: string;
  generated_at: string;
  headline: string;
  disclaimer: string;
  text: string;
}

export interface AccountRiskItem {
  account_id: string;
  account_label?: string;
  available: boolean;
  model_type?: string;
  pattern_score?: number;
  raw_probability_synthetic?: number;
  contributions?: Array<{
    feature: string;
    label: string;
    value: number;
    contribution: number;
    direction: string;
  }>;
  held_out_metrics?: {
    accuracy: number;
    precision: number;
    recall: number;
    f1: number;
  };
  disclaimer: string;
  limitations?: string;
  message?: string;
}
