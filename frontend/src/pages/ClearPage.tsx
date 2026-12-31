import confetti from 'canvas-confetti';
import { AlertCircle, ArrowRight, Check, CheckCircle2, Info, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCaseContext } from '../app/CaseContext';
import { useReducedMotionSafe } from '../hooks/useReducedMotionSafe';
import { api, ApiError } from '../lib/api';
import { formatINR } from '../lib/money';
import { holdDecisionSchema } from '../lib/validation';
import type { HoldAction, HoldItem, TraceResult } from '../types/api';
import { BalanceJar } from '../components/BalanceJar';
import { Badge } from '../components/ui/Badge';
import { EmptyState, ErrorBanner, Skeleton } from '../components/ui/Feedback';
import { Modal } from '../components/ui/Modal';
import { StickerButton } from '../components/ui/StickerButton';
import { useToast } from '../components/ui/Toast';

const STATUS_BADGE: Record<string, { label: string; tone: 'neutral' | 'green' | 'yellow' | 'coral' | 'blue' }> = {
  proposed: { label: 'Proposed', tone: 'blue' },
  approved_demo: { label: 'Approved in demo', tone: 'green' },
  pending_review: { label: 'Pending human review', tone: 'yellow' },
  rejected: { label: 'Rejected', tone: 'coral' },
  superseded: { label: 'Superseded', tone: 'neutral' },
};

export function ClearPage() {
  const navigate = useNavigate();
  const reduced = useReducedMotionSafe();
  const { activeCaseId, markStageComplete } = useCaseContext();
  const { notify } = useToast();

  const [holds, setHolds] = useState<HoldItem[]>([]);
  const [trace, setTrace] = useState<TraceResult | null>(null);
  const [selectedHoldId, setSelectedHoldId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [confirmAction, setConfirmAction] = useState<HoldAction | null>(null);
  const [reviewerLabel, setReviewerLabel] = useState('Demo Reviewer');
  const [decisionNote, setDecisionNote] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async (caseId: string) => {
    setLoading(true);
    setError(null);
    try {
      const [hRes, tRes] = await Promise.all([api.getHolds(caseId), api.getTrail(caseId)]);
      setHolds(hRes.holds);
      setTrace(tRes);
      setSelectedHoldId((prev) =>
        prev && hRes.holds.some((h) => h.id === prev) ? prev : (hRes.holds[0]?.id ?? null)
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load hold recommendations.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!activeCaseId) return;
    void loadData(activeCaseId);
  }, [activeCaseId]);

  const activeHold = holds.find((h) => h.id === selectedHoldId) ?? holds[0] ?? null;

  const submitDecision = async () => {
    if (!activeHold || !confirmAction) return;
    const parsed = holdDecisionSchema.safeParse({
      reviewer_label: reviewerLabel,
      note: decisionNote,
    });
    if (!parsed.success) {
      notify(parsed.error.issues[0]?.message ?? 'Enter a reviewer label.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const idempotencyKey = `${activeHold.id}-${confirmAction}-${Date.now()}`;
      const res = await api.decideHold(activeHold.id, {
        action: confirmAction,
        reviewer_label: parsed.data.reviewer_label,
        note: parsed.data.note,
        idempotency_key: idempotencyKey,
      });
      setHolds((prev) => prev.map((item) => (item.id === res.hold.id ? res.hold : item)));
      setConfirmAction(null);
      setDecisionNote('');
      markStageComplete('clear');
      notify(res.message, 'success');
      if (confirmAction === 'approve_demo' && !reduced) {
        void confetti({ particleCount: 45, spread: 58, origin: { y: 0.7 } });
      }
    } catch (err) {
      notify(
        err instanceof ApiError ? err.message : 'Could not record decision.',
        'error'
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (error) return <ErrorBanner message={error} onRetry={() => void loadData(activeCaseId)} />;

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-[260px] w-full rounded-[34px]" />
        <Skeleton className="h-24 w-full rounded-[20px]" />
      </div>
    );
  }

  if (!activeHold) {
    return (
      <EmptyState
        title="No eligible hold proposals"
        description="This case has no attributed balance left inside a hold-eligible recipient account."
        action={
          <StickerButton variant="blue" onClick={() => navigate('/chase')}>
            Back to Chase
          </StickerButton>
        }
      />
    );
  }

  const badgeMeta = STATUS_BADGE[activeHold.status] ?? STATUS_BADGE.proposed;
  const alreadyFinal = activeHold.status === 'approved_demo' || activeHold.status === 'rejected' || activeHold.status === 'superseded';

  return (
    <div className="space-y-6">
      {/* Emerald Hero Banner with BalanceJar (echoes PDF Page 4!) */}
      <section className="sticker-hero bg-[#16B978] px-6 py-7 text-[#17245C] sm:px-10 sm:py-8">
        <div className="grid items-center gap-6 md:grid-cols-[1fr_1fr]">
          <div>
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <Badge tone={badgeMeta.tone}>{badgeMeta.label}</Badge>
              <Badge tone="neutral" className="bg-white">
                Illustrative demo balance
              </Badge>
            </div>
            <h1 className="font-display text-4xl font-extrabold leading-tight sm:text-5xl">
              {activeHold.account_label} stays open!
            </h1>
            <p className="mt-2 text-lg font-extrabold text-[#17245C]/90">
              Only {formatINR(activeHold.proposed_amount_paise)} of{' '}
              {formatINR(activeHold.account_total_balance_paise)} is proposed for review
            </p>
            <p className="mt-3 text-sm font-bold text-[#17245C]/85">
              This is a proportionate review proposal — NOT an automatic bank freeze. Nothing
              happens without human approval.
            </p>

            {/* Switch between eligible holds (e.g., Ravi ₹2,000 vs Account A ₹1,000) */}
            {holds.length > 1 && (
              <div className="mt-5 flex flex-wrap gap-2">
                {holds.map((hold) => (
                  <button
                    key={hold.id}
                    type="button"
                    onClick={() => setSelectedHoldId(hold.id)}
                    className={`rounded-full border-2 border-[#17245C] px-4 py-1.5 text-xs font-extrabold transition ${
                      hold.id === activeHold.id ? 'bg-[#17245C] text-white' : 'bg-white text-[#17245C]'
                    }`}
                  >
                    {hold.account_label}: {formatINR(hold.proposed_amount_paise)}
                  </button>
                ))}
              </div>
            )}
          </div>

          <BalanceJar
            totalBalancePaise={activeHold.account_total_balance_paise}
            proposedHoldPaise={activeHold.proposed_amount_paise}
            unattributedPaise={activeHold.unattributed_balance_paise}
            withdrawnPaise={trace?.withdrawn_cash_paise ?? 0}
          />
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
        {/* Left: Core balance rows + decision CTAs (echoes PDF Page 4!) */}
        <section className="space-y-3">
          <div className="sticker-row flex items-center justify-between gap-3 px-5 py-4">
            <div className="flex items-center gap-3.5">
              <span className="flex h-11 w-11 items-center justify-center rounded-full border-[3px] border-[#17245C] bg-[#26CE88]">
                <Check className="h-6 w-6 text-[#17245C]" strokeWidth={3} />
              </span>
              <div>
                <p className="font-display text-lg font-extrabold">Free to use</p>
                <p className="text-xs font-semibold text-[#465384]">Not attributed to this case</p>
              </div>
            </div>
            <span className="font-display text-2xl font-extrabold">
              {formatINR(activeHold.unattributed_balance_paise)}
            </span>
          </div>

          <div className="sticker-row flex items-center justify-between gap-3 px-5 py-4">
            <div className="flex items-center gap-3.5">
              <span className="flex h-11 w-11 items-center justify-center rounded-full border-[3px] border-[#17245C] bg-[#FFC531]">
                <AlertCircle className="h-6 w-6 text-[#17245C]" strokeWidth={2.6} />
              </span>
              <div>
                <p className="font-display text-lg font-extrabold">Proposed for review</p>
                <p className="text-xs font-semibold text-[#465384]">Linked to case under FIFO demo policy</p>
              </div>
            </div>
            <span className="font-display text-2xl font-extrabold">
              {formatINR(activeHold.proposed_amount_paise)}
            </span>
          </div>

          <div className="sticker-row px-5 py-4">
            <p className="text-sm font-bold leading-relaxed text-[#17245C]">
              {activeHold.account_label === 'Ravi'
                ? 'In this synthetic example, Ravi sold goods honestly. Only the ₹2,000 linked to Asha’s case waits for human review — Ravi’s other ₹48,000 stays untouched.'
                : activeHold.reasons[0]}
            </p>
            {activeHold.reviewed_by && (
              <p className="mt-2 rounded-xl bg-[#DCFCE7] px-3 py-1.5 text-xs font-extrabold text-[#0E6D47]">
                Recorded status: {badgeMeta.label} by {activeHold.reviewed_by}
                {activeHold.decision_note ? ` — “${activeHold.decision_note}”` : ''}
              </p>
            )}
          </div>

          {/* Two Explicit Human Actions */}
          <div className="space-y-3 pt-1">
            <StickerButton
              variant="blue"
              className="w-full py-3.5 text-lg"
              disabled={alreadyFinal}
              onClick={() => setConfirmAction('approve_demo')}
            >
              <CheckCircle2 className="h-5 w-5" />
              <span>
                {activeHold.status === 'approved_demo'
                  ? 'Approved in demo (simulated)'
                  : `Approve ${formatINR(activeHold.proposed_amount_paise)} hold (demo)`}
              </span>
            </StickerButton>
            <StickerButton
              variant="white"
              className="w-full py-3.5 text-base"
              disabled={alreadyFinal || activeHold.status === 'pending_review'}
              onClick={() => setConfirmAction('send_to_review')}
            >
              <span>
                {activeHold.status === 'pending_review'
                  ? 'Pending human review'
                  : 'Send to human review'}
              </span>
            </StickerButton>
            <StickerButton
              variant="yellow"
              className="w-full"
              onClick={() => navigate('/verify')}
            >
              <ShieldCheck className="h-5 w-5" />
              <span>Check sealed audit record</span>
              <ArrowRight className="h-4 w-4" />
            </StickerButton>
          </div>
        </section>

        {/* Right: Known Facts vs Uncertainties (honesty + explainability!) */}
        <section className="space-y-4">
          <div className="sticker-surface p-5">
            <h2 className="font-display text-xl font-extrabold text-[#17245C]">
              Why this amount? (Known demo facts)
            </h2>
            <ul className="mt-2.5 space-y-1.5 text-sm font-semibold text-[#17245C]">
              {activeHold.known_facts.map((fact, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#16B978]" strokeWidth={3} />
                  <span>{fact}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs font-semibold text-[#465384]">
              Supporting tx IDs: {activeHold.supporting_tx_ids.join(', ')}
            </p>
          </div>

          <div className="sticker-surface bg-[#FFF7D6] p-5">
            <h2 className="font-display flex items-center gap-2 text-xl font-extrabold text-[#7A4B00]">
              <Info className="h-5 w-5" />
              <span>What is uncertain?</span>
            </h2>
            <ul className="mt-2.5 space-y-1.5 text-sm font-semibold text-[#7A4B00]">
              {activeHold.uncertainties.map((item, idx) => (
                <li key={idx}>• {item}</li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      {/* Explicit Confirmation Dialog */}
      <Modal
        open={confirmAction !== null}
        onClose={() => setConfirmAction(null)}
        title={
          confirmAction === 'approve_demo'
            ? `Confirm simulated hold (${formatINR(activeHold.proposed_amount_paise)})`
            : 'Send proposal to human review'
        }
      >
        <div className="mb-3 rounded-xl border-2 border-[#17245C] bg-[#FFF7D6] p-3 text-xs font-bold text-[#7A4B00]">
          DEMO SIMULATION ONLY: This saves your decision in the local audit log. No real bank is
          contacted and no real money is frozen.
        </div>
        <div className="space-y-3">
          <div>
            <label htmlFor="reviewer-label" className="text-xs font-extrabold text-[#17245C]">
              Reviewer name (demo)
            </label>
            <input
              id="reviewer-label"
              value={reviewerLabel}
              onChange={(e) => setReviewerLabel(e.target.value)}
              className="mt-1 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 font-bold"
            />
          </div>
          <div>
            <label htmlFor="decision-note" className="text-xs font-extrabold text-[#17245C]">
              Short note (optional)
            </label>
            <textarea
              id="decision-note"
              rows={2}
              maxLength={400}
              value={decisionNote}
              onChange={(e) => setDecisionNote(e.target.value)}
              placeholder="e.g., Only ₹2,000 linked to Asha's case; unattributed funds remain open."
              className="mt-1 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 text-sm font-semibold"
            />
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2.5">
          <StickerButton variant="white" onClick={() => setConfirmAction(null)}>
            Cancel
          </StickerButton>
          <StickerButton
            variant={confirmAction === 'approve_demo' ? 'blue' : 'yellow'}
            disabled={submitting}
            onClick={() => void submitDecision()}
          >
            {submitting
              ? 'Recording…'
              : confirmAction === 'approve_demo'
                ? 'Record demo approval'
                : 'Queue for review'}
          </StickerButton>
        </div>
      </Modal>
    </div>
  );
}
