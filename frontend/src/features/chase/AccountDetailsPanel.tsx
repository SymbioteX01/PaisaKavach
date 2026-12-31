import { ArrowDownLeft, ArrowUpRight, Info, ShieldAlert, X } from 'lucide-react';
import { formatINR, formatTimestampIST } from '../../lib/money';
import type { AccountRiskItem, TraceEdge, TraceNode } from '../../types/api';
import { Badge } from '../../components/ui/Badge';

export function AccountDetailsPanel({
  node,
  edges,
  riskItem,
  onClose,
}: {
  node: TraceNode;
  edges: TraceEdge[];
  riskItem?: AccountRiskItem;
  onClose: () => void;
}) {
  const related = edges.filter(
    (e) => e.from_account_id === node.account_id || e.to_account_id === node.account_id
  );

  return (
    <div className="sticker-surface p-5">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-xs font-extrabold uppercase tracking-wider text-[#465384]">
            Account details (synthetic demo)
          </p>
          <h3 className="font-display text-2xl font-extrabold text-[#17245C]">{node.holder_name}</h3>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close account details"
          className="flex h-8 w-8 items-center justify-center rounded-full border-2 border-[#17245C] bg-white hover:bg-[#FFE6E3]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <div className="rounded-2xl border-2 border-[#17245C] bg-[#F3F9FF] p-3">
          <p className="text-[11px] font-bold text-[#465384]">Opening balance</p>
          <p className="font-display text-lg font-extrabold">{formatINR(node.opening_balance_paise)}</p>
        </div>
        <div className="rounded-2xl border-2 border-[#17245C] bg-[#DCFCE7] p-3">
          <p className="text-[11px] font-bold text-[#0E6D47]">Received</p>
          <p className="font-display text-lg font-extrabold">{formatINR(node.total_in_paise)}</p>
        </div>
        <div className="rounded-2xl border-2 border-[#17245C] bg-[#FFE6E3] p-3">
          <p className="text-[11px] font-bold text-[#9E1C13]">Sent out</p>
          <p className="font-display text-lg font-extrabold">{formatINR(node.total_out_paise)}</p>
        </div>
        <div className="rounded-2xl border-2 border-[#17245C] bg-[#FFF7D6] p-3">
          <p className="text-[11px] font-bold text-[#7A4B00]">Attributed left</p>
          <p className="font-display text-lg font-extrabold">{formatINR(node.attributed_retained_paise)}</p>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        <Badge tone={node.is_hold_eligible && node.proposed_hold_paise > 0 ? 'yellow' : 'neutral'}>
          {node.category === 'withdrawn'
            ? 'External cash exit — cannot be held'
            : node.category === 'unresolved'
              ? 'Missing account data'
              : node.proposed_hold_paise > 0
                ? `Proposed for review: ${formatINR(node.proposed_hold_paise)}`
                : 'No hold proposed'}
        </Badge>
        {node.unrelated_balance_paise > 0 && (
          <Badge tone="green">Unattributed balance: {formatINR(node.unrelated_balance_paise)}</Badge>
        )}
      </div>

      {node.uncertainty_flags.length > 0 && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border-2 border-[#17245C] bg-[#FFF7D6] p-3 text-xs font-bold text-[#7A4B00]">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            Uncertainty note: {node.uncertainty_flags.map((f) => f.replaceAll('_', ' ')).join(', ')}.
          </span>
        </div>
      )}

      <div className="mt-4">
        <h4 className="text-sm font-extrabold text-[#17245C]">Related transactions ({related.length})</h4>
        <div className="mt-2 space-y-2">
          {related.map((edge) => {
            const incoming = edge.to_account_id === node.account_id;
            return (
              <div
                key={edge.tx_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-[#17245C] bg-white px-3 py-2 text-sm"
              >
                <div className="flex items-center gap-2">
                  {incoming ? (
                    <ArrowDownLeft className="h-4 w-4 text-[#16B978]" />
                  ) : (
                    <ArrowUpRight className="h-4 w-4 text-[#FF6B5E]" />
                  )}
                  <div>
                    <p className="font-extrabold">
                      {incoming ? `From ${edge.from_account_id}` : `To ${edge.to_account_id}`}
                    </p>
                    <p className="font-mono text-[11px] text-[#465384]">
                      {edge.transaction_reference} • {formatTimestampIST(edge.occurred_at)}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="font-display text-base font-extrabold">{formatINR(edge.amount_paise)}</p>
                  <p className="text-[11px] font-bold text-[#465384]">
                    Traced: {formatINR(edge.traced_amount_paise)}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Optional synthetic ML pattern score (progressive disclosure!) */}
      {riskItem && (
        <details className="mt-4 rounded-xl border-2 border-[#17245C]/40 bg-[#F3F9FF] p-3">
          <summary className="flex cursor-pointer items-center gap-2 text-xs font-extrabold text-[#17245C]">
            <ShieldAlert className="h-4 w-4 text-[#2F6BFF]" />
            <span>Optional synthetic flow-pattern model (NOT proof of guilt)</span>
          </summary>
          {riskItem.available ? (
            <div className="mt-2.5 space-y-2 text-xs font-semibold text-[#465384]">
              <p className="text-[#17245C]">
                <strong>{riskItem.model_type}</strong> — Synthetic pattern index:{' '}
                <strong className="font-mono">{riskItem.pattern_score}/100</strong>
              </p>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {riskItem.contributions?.map((c) => (
                  <div key={c.feature} className="rounded-lg border border-[#17245C]/25 bg-white px-2.5 py-1.5">
                    <span className="font-bold text-[#17245C]">{c.label}:</span> {c.value}
                  </div>
                ))}
              </div>
              {riskItem.held_out_metrics && (
                <p className="font-mono text-[11px]">
                  Held-out synthetic split: acc {riskItem.held_out_metrics.accuracy}, prec{' '}
                  {riskItem.held_out_metrics.precision}, rec {riskItem.held_out_metrics.recall}, f1{' '}
                  {riskItem.held_out_metrics.f1}
                </p>
              )}
              <p className="text-[11px] text-[#9E1C13]">{riskItem.disclaimer}</p>
            </div>
          ) : (
            <p className="mt-2 text-xs font-semibold text-[#465384]">{riskItem.message}</p>
          )}
        </details>
      )}
    </div>
  );
}
