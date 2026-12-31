import { ArrowRight, CheckCircle2, FileText, Info, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCaseContext } from '../app/CaseContext';
import { api, ApiError } from '../lib/api';
import { formatINR, formatTimestampIST } from '../lib/money';
import type { AccountRiskItem, AttributionPolicy, ComplaintDraft, TraceResult } from '../types/api';
import { AccountDetailsPanel } from '../features/chase/AccountDetailsPanel';
import { ComplaintDraftModal } from '../features/chase/ComplaintDraftModal';
import { MoneyFlowGraph } from '../features/chase/MoneyFlowGraph';
import { Badge } from '../components/ui/Badge';
import { ErrorBanner, Skeleton } from '../components/ui/Feedback';
import { StickerButton } from '../components/ui/StickerButton';
import { InfoTooltip } from '../components/ui/Tooltip';

export function ChasePage() {
  const navigate = useNavigate();
  const { cases, activeCaseId, setActiveCaseId, markStageComplete } = useCaseContext();

  const [policy, setPolicy] = useState<AttributionPolicy>('fifo');
  const [trace, setTrace] = useState<TraceResult | null>(null);
  const [risks, setRisks] = useState<Record<string, AccountRiskItem>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedAccountId, setSelectedAccountId] = useState<string | null>(null);

  const [draftOpen, setDraftOpen] = useState(false);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draft, setDraft] = useState<ComplaintDraft | null>(null);

  const loadTrace = async (caseId: string, pol: AttributionPolicy) => {
    setLoading(true);
    setError(null);
    try {
      const [traceRes, riskRes] = await Promise.all([
        api.getTrail(caseId, pol),
        api.getAccountRisk(caseId).catch(() => ({ accounts: [] as AccountRiskItem[] })),
      ]);
      setTrace(traceRes);
      const map: Record<string, AccountRiskItem> = {};
      for (const item of riskRes.accounts) map[item.account_id] = item;
      setRisks(map);
      markStageComplete('chase');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load trace.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!activeCaseId) return;
    setSelectedAccountId(null);
    void loadTrace(activeCaseId, policy);
  }, [activeCaseId, policy]);

  const handleOpenDraft = async () => {
    setDraftOpen(true);
    setDraftLoading(true);
    try {
      const data = await api.getComplaintDraft(activeCaseId);
      setDraft(data);
    } catch {
      setDraft(null);
    } finally {
      setDraftLoading(false);
    }
  };

  const selectedNode = trace?.nodes.find((n) => n.account_id === selectedAccountId) ?? null;

  return (
    <div className="space-y-6">
      {/* Header Controls Card */}
      <section className="sticker-hero bg-[#5E42F3] px-6 py-5 text-white sm:px-8 sm:py-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Badge tone="yellow" className="mb-2">
              Zero double-counting • Exact integer paise
            </Badge>
            <h1 className="font-display text-3xl font-extrabold leading-tight sm:text-4xl lg:text-5xl">
              Follow the money
            </h1>
            <p className="mt-1 text-base font-bold text-white/95 sm:text-lg">
              {trace
                ? `${formatINR(trace.disputed_amount_paise)} on the run across ${trace.max_hop} hop${trace.max_hop === 1 ? '' : 's'}`
                : 'Loading disputed trail…'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div>
              <label htmlFor="case-select" className="block text-[11px] font-extrabold uppercase tracking-wider text-white/85">
                Active case
              </label>
              <select
                id="case-select"
                value={activeCaseId}
                onChange={(e) => setActiveCaseId(e.target.value)}
                className="mt-1 rounded-full border-2 border-[#17245C] bg-white px-3.5 py-2 text-xs font-extrabold text-[#17245C] shadow-[0_3px_0_#17245C]"
              >
                {cases.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <span className="flex items-center gap-1 text-[11px] font-extrabold uppercase tracking-wider text-white/85">
                Policy
                <InfoTooltip
                  label="About attribution policy"
                  text="FIFO treats earliest incoming funds as leaving first; Pro-rata splits proportionally. Neither policy is universally legally binding."
                />
              </span>
              <div className="mt-1 flex rounded-full border-2 border-[#17245C] bg-white p-0.5 shadow-[0_3px_0_#17245C]">
                {(['fifo', 'pro_rata'] as const).map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setPolicy(p)}
                    className={`rounded-full px-3 py-1 text-xs font-extrabold transition ${
                      policy === p ? 'bg-[#FFC531] text-[#17245C]' : 'text-[#465384]'
                    }`}
                  >
                    {p === 'fifo' ? 'FIFO' : 'Pro-rata'}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {error ? (
        <ErrorBanner message={error} onRetry={() => void loadTrace(activeCaseId, policy)} />
      ) : loading || !trace ? (
        <div className="space-y-4">
          <Skeleton className="h-[400px] w-full rounded-[26px]" />
          <Skeleton className="h-24 w-full rounded-[20px]" />
        </div>
      ) : (
        <>
          {/* Dual layout: stacked on mobile/tablet, docked side-by-side Graph + Inspector on desktop (xl:) */}
          <div className="grid gap-6 xl:grid-cols-[1.55fr_1fr] xl:items-start">
            <div className="space-y-5">
              <MoneyFlowGraph
                trace={trace}
                selectedAccountId={selectedAccountId}
                onSelectAccount={(id) => setSelectedAccountId(id)}
              />

              {/* Transaction Timeline sits cleanly underneath graph on desktop */}
              <section className="sticker-surface p-5">
                <h2 className="font-display text-xl font-extrabold text-[#17245C]">
                  Transaction timeline ({trace.edges.length})
                </h2>
                <div className="mt-3 grid gap-2.5 md:grid-cols-2">
                  {trace.edges.map((edge, idx) => (
                    <div
                      key={edge.tx_id}
                      className="flex items-start justify-between gap-3 rounded-2xl border-2 border-[#17245C] bg-[#F3F9FF] px-3.5 py-2.5"
                    >
                      <div className="flex items-start gap-2.5">
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 border-[#17245C] bg-[#FFC531] text-xs font-extrabold">
                          {idx + 1}
                        </span>
                        <div>
                          <p className="text-sm font-extrabold text-[#17245C]">
                            {edge.from_account_id} → {edge.to_account_id}
                          </p>
                          <p className="font-mono text-[11px] font-semibold text-[#465384]">
                            {edge.transaction_reference} • {formatTimestampIST(edge.occurred_at)}
                          </p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-display text-base font-extrabold">
                          {formatINR(edge.amount_paise)}
                        </p>
                        <p className="text-[11px] font-bold text-[#16B978]">
                          Hop {edge.hop || '—'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>

                {trace.warnings.length > 0 && (
                  <div className="mt-4 space-y-1.5 rounded-2xl border-2 border-[#17245C] bg-[#FFF7D6] p-3.5">
                    <p className="flex items-center gap-1.5 text-xs font-extrabold text-[#7A4B00]">
                      <Info className="h-4 w-4" />
                      <span>Trace diagnostics & uncertainty</span>
                    </p>
                    {trace.warnings.map((w, i) => (
                      <p key={i} className="text-xs font-semibold text-[#7A4B00]">
                        • {w}
                      </p>
                    ))}
                  </div>
                )}

                <p className="mt-3 text-[11px] font-semibold text-[#465384]">
                  {trace.policy_description}
                </p>
              </section>
            </div>

            {/* Right Docked Panel on Desktop: Account Details when clicked + Allocation Breakdown */}
            <aside className="space-y-4">
              {selectedNode && (
                <AccountDetailsPanel
                  node={selectedNode}
                  edges={trace.edges}
                  riskItem={risks[selectedNode.account_id]}
                  onClose={() => setSelectedAccountId(null)}
                />
              )}

              <section className="space-y-3" aria-label="Allocation breakdown">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-display text-2xl font-extrabold text-[#17245C]">
                    Where every rupee is
                  </h2>
                  <Badge tone="green">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>
                      Total: {formatINR(trace.total_accounted_paise)} /{' '}
                      {formatINR(trace.disputed_amount_paise)}
                    </span>
                  </Badge>
                </div>

                {trace.nodes
                  .filter((n) => n.attributed_retained_paise > 0)
                  .map((node) => {
                    const isCash = node.category === 'withdrawn';
                    const isUnknown = node.category === 'unresolved';
                    const circleBg = isCash
                      ? 'bg-white'
                      : isUnknown
                        ? 'bg-[#FFF7D6]'
                        : node.account_type === 'recipient'
                          ? 'bg-[#26CE88]'
                          : 'bg-[#FF6B5E]';
                    const label = isCash
                      ? 'Gone as cash (cannot hold)'
                      : isUnknown
                        ? 'Unresolved / missing record'
                        : 'Can be proposed for review';

                    return (
                      <button
                        key={node.account_id}
                        type="button"
                        onClick={() => setSelectedAccountId(node.account_id)}
                        className={`sticker-row flex w-full items-center justify-between gap-3 px-4 py-3.5 text-left transition hover:bg-[#FFFDF5] ${
                          selectedAccountId === node.account_id ? 'bg-[#FFF3BF]' : ''
                        }`}
                      >
                        <div className="flex items-center gap-3.5">
                          <span
                            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-full border-[3px] border-[#17245C] font-display text-lg font-extrabold text-[#17245C] ${circleBg}`}
                          >
                            {isCash ? (
                              <X className="h-5 w-5" strokeWidth={3} />
                            ) : (
                              node.account_label.charAt(0).toUpperCase()
                            )}
                          </span>
                          <div>
                            <p className="font-display text-lg font-extrabold leading-tight">
                              {node.account_label} — {label}
                            </p>
                            <p className="text-xs font-semibold text-[#465384]">
                              Total balance: {formatINR(node.closing_balance_paise)}
                              {node.unrelated_balance_paise > 0
                                ? ` (${formatINR(node.unrelated_balance_paise)} not attributed)`
                                : ''}
                            </p>
                          </div>
                        </div>
                        <span className="font-display shrink-0 text-xl font-extrabold text-[#17245C]">
                          {formatINR(node.attributed_retained_paise)}
                        </span>
                      </button>
                    );
                  })}

                {trace.untraced_at_source_paise > 0 && (
                  <div className="sticker-row flex items-center justify-between bg-[#FFF7D6] px-4 py-3.5">
                    <span className="text-sm font-extrabold">Still at source / untraced</span>
                    <span className="font-display text-xl font-extrabold">
                      {formatINR(trace.untraced_at_source_paise)}
                    </span>
                  </div>
                )}

                <div className="flex flex-wrap gap-3 pt-2">
                  <StickerButton
                    variant="yellow"
                    className="flex-1"
                    onClick={() => void handleOpenDraft()}
                  >
                    <FileText className="h-5 w-5" />
                    <span>Draft my complaint</span>
                  </StickerButton>
                  <StickerButton variant="green" onClick={() => navigate('/clear')}>
                    <span>Review hold</span>
                    <ArrowRight className="h-4 w-4" />
                  </StickerButton>
                </div>
              </section>
            </aside>
          </div>
        </>
      )}

      <ComplaintDraftModal
        open={draftOpen}
        onClose={() => setDraftOpen(false)}
        draft={draft}
        loading={draftLoading}
      />
    </div>
  );
}
