import confetti from 'canvas-confetti';
import { AlertTriangle, CheckCircle2, FlaskConical, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useCaseContext } from '../app/CaseContext';
import { useReducedMotionSafe } from '../hooks/useReducedMotionSafe';
import { api, ApiError } from '../lib/api';
import { formatINR, formatTimestampIST, shortenHash } from '../lib/money';
import type { LedgerEntryItem, TamperDemoResult, VerifyResult } from '../types/api';
import { ClipboardSealIllustration } from '../components/illustrations/Illustrations';
import { Badge } from '../components/ui/Badge';
import { ErrorBanner, Skeleton } from '../components/ui/Feedback';
import { StickerButton } from '../components/ui/StickerButton';
import { useToast } from '../components/ui/Toast';

const STEP_COLORS = ['bg-[#FF6B5E]', 'bg-[#FFC531]', 'bg-[#26CE88]', 'bg-[#2F6BFF] text-white'];

function formatActionTitle(action: string): { title: string; badge: string } {
  switch (action) {
    case 'message_checked':
      return { title: 'Message checked', badge: 'Flagged' };
    case 'case_opened':
      return { title: 'Case opened', badge: 'Logged' };
    case 'money_traced':
      return { title: 'Money traced', badge: 'FIFO exact' };
    case 'hold_proposed':
      return { title: 'Hold proposed', badge: 'Review' };
    case 'hold_approved_demo':
      return { title: 'Hold approved (demo)', badge: 'Simulated' };
    case 'hold_pending_review':
      return { title: 'Sent to human review', badge: 'Pending' };
    case 'hold_rejected':
      return { title: 'Proposal rejected', badge: 'Recorded' };
    default:
      return { title: action.replaceAll('_', ' '), badge: 'Sealed' };
  }
}

export function VerifyPage() {
  const reduced = useReducedMotionSafe();
  const { activeCaseId, activeCase, markStageComplete } = useCaseContext();
  const { notify } = useToast();

  const [entries, setEntries] = useState<LedgerEntryItem[]>([]);
  const [verify, setVerify] = useState<VerifyResult | null>(null);
  const [tamperResult, setTamperResult] = useState<TamperDemoResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [tampering, setTampering] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLedger = async (caseId: string) => {
    setLoading(true);
    setError(null);
    setTamperResult(null);
    try {
      const [ledRes, verRes] = await Promise.all([api.getLedger(caseId), api.verifyCase(caseId)]);
      setEntries(ledRes.entries);
      setVerify(verRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load audit log.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!activeCaseId) return;
    void loadLedger(activeCaseId);
  }, [activeCaseId]);

  const handleVerify = async () => {
    setVerifying(true);
    try {
      const res = await api.verifyCase(activeCaseId);
      setVerify(res);
      markStageComplete('verify');
      if (res.is_valid) {
        notify('All fingerprints match for checked entries.', 'success');
        if (!reduced) void confetti({ particleCount: 40, spread: 55, origin: { y: 0.72 } });
      } else {
        notify('Integrity mismatch detected in the audit chain!', 'error');
      }
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Verification failed.', 'error');
    } finally {
      setVerifying(false);
    }
  };

  const handleTamperDemo = async () => {
    setTampering(true);
    try {
      const demo = await api.runTamperDemo(activeCaseId);
      setTamperResult(demo);
      notify('Disposable copy altered in memory — detector caught the mismatch!', 'info');
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Tamper demo unavailable.', 'error');
    } finally {
      setTampering(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Marigold Hero Banner (echoes PDF Page 5!) */}
      <section className="sticker-hero bg-[#FFC531] px-6 py-7 text-[#17245C] sm:px-10 sm:py-8">
        <div className="grid items-center gap-6 md:grid-cols-[1.1fr_0.9fr]">
          <div>
            <Badge tone="neutral" className="mb-3 bg-white">
              SHA-256 hash-chained audit log • NOT a blockchain
            </Badge>
            <h1 className="font-display text-4xl font-extrabold leading-tight sm:text-5xl">
              Case record
            </h1>
            <p className="mt-1.5 text-lg font-extrabold text-[#17245C]/90">
              Every step is sealed with a digital fingerprint
            </p>
            <p className="mt-2 max-w-lg text-sm font-bold text-[#17245C]/85">
              Case: {activeCase?.title ?? activeCaseId} • Each entry locks in the previous entry’s
              SHA-256 hash so silent edits stand out immediately.
            </p>
          </div>
          <div className="flex justify-center">
            <ClipboardSealIllustration
              isValid={verify?.is_valid ?? null}
              className="w-full max-w-[260px]"
            />
          </div>
        </div>
      </section>

      {error ? (
        <ErrorBanner message={error} onRetry={() => void loadLedger(activeCaseId)} />
      ) : loading ? (
        <div className="space-y-3">
          <Skeleton className="h-20 w-full rounded-[20px]" />
          <Skeleton className="h-20 w-full rounded-[20px]" />
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          {/* Left: Numbered Audit Timeline Rows (echoes PDF Page 5!) */}
          <section className="space-y-3" aria-label="Audit trail timeline">
            {entries.map((entry, idx) => {
              const meta = formatActionTitle(entry.action);
              const status = verify?.entry_statuses[entry.id] ?? 'unchecked';
              const badgeVal =
                typeof entry.payload.disputed_amount_paise === 'number'
                  ? formatINR(entry.payload.disputed_amount_paise)
                  : typeof entry.payload.proposed_amount_paise === 'number'
                    ? formatINR(entry.payload.proposed_amount_paise)
                    : typeof entry.payload.score === 'number'
                      ? `${entry.payload.score}/100`
                      : meta.badge;

              return (
                <details
                  key={entry.id}
                  className="sticker-row group px-4 py-3.5 open:bg-[#FFFDF5]"
                >
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-3">
                    <div className="flex items-center gap-3.5">
                      <span
                        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-[3px] border-[#17245C] font-display text-lg font-extrabold ${STEP_COLORS[idx % 4]}`}
                      >
                        {entry.sequence_number}
                      </span>
                      <div>
                        <p className="font-display text-lg font-extrabold leading-tight text-[#17245C]">
                          {meta.title}
                        </p>
                        <p className="text-xs font-semibold text-[#465384]">
                          {entry.actor_label} • {formatTimestampIST(entry.created_at)}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 text-right">
                      <span className="font-display text-base font-extrabold text-[#17245C]">
                        {badgeVal}
                      </span>
                      <Badge
                        tone={
                          status === 'verified'
                            ? 'green'
                            : status === 'tampered' || status === 'broken_link'
                              ? 'coral'
                              : 'neutral'
                        }
                      >
                        {status === 'verified' ? 'Match' : status}
                      </Badge>
                    </div>
                  </summary>

                  <div className="mt-3 space-y-2 border-t-2 border-dashed border-[#17245C]/15 pt-3 text-xs">
                    <div className="grid gap-1 font-mono text-[11px] text-[#465384]">
                      <p>
                        <strong className="text-[#17245C]">prev:</strong> {shortenHash(entry.previous_hash, 12)}
                      </p>
                      <p>
                        <strong className="text-[#17245C]">hash:</strong> {shortenHash(entry.current_hash, 12)}
                      </p>
                    </div>
                    <pre className="overflow-x-auto rounded-xl border border-[#17245C]/25 bg-[#F3F9FF] p-2.5 font-mono text-[11px] text-[#17245C]">
                      {entry.canonical_payload}
                    </pre>
                  </div>
                </details>
              );
            })}
          </section>

          {/* Right: Verification Panel + Safe Disposable Tamper Demo */}
          <section className="space-y-4">
            {verify && (
              <div
                className={`sticker-surface p-5 ${
                  verify.is_valid ? 'bg-[#16B978] text-[#17245C]' : 'bg-[#FF6B5E] text-[#17245C]'
                }`}
              >
                <div className="flex items-start gap-3">
                  {verify.is_valid ? (
                    <CheckCircle2 className="mt-0.5 h-8 w-8 shrink-0" />
                  ) : (
                    <AlertTriangle className="mt-0.5 h-8 w-8 shrink-0" />
                  )}
                  <div>
                    <h2 className="font-display text-2xl font-extrabold leading-tight">
                      {verify.is_valid ? 'Record unchanged' : 'Integrity mismatch'}
                    </h2>
                    <p className="mt-1 text-sm font-bold">{verify.headline}</p>
                    <p className="mt-1 text-xs font-semibold opacity-90">{verify.explanation}</p>
                  </div>
                </div>
              </div>
            )}

            <div className="flex flex-col gap-3">
              <StickerButton
                variant="blue"
                className="w-full py-3.5 text-lg"
                disabled={verifying}
                onClick={() => void handleVerify()}
              >
                <ShieldCheck className="h-5 w-5" />
                <span>{verifying ? 'Verifying hashes…' : 'Verify record'}</span>
              </StickerButton>

              <StickerButton
                variant="white"
                className="w-full"
                disabled={tampering || entries.length === 0}
                onClick={() => void handleTamperDemo()}
              >
                <FlaskConical className="h-4 w-4 text-[#FF6B5E]" />
                <span>{tampering ? 'Testing copy…' : 'Test tamper detection (disposable copy)'}</span>
              </StickerButton>
            </div>

            {tamperResult && (
              <div className="sticker-surface border-[#17245C] bg-[#FFE6E3] p-5">
                <Badge tone="coral" className="mb-2">
                  In-memory disposable copy altered — DB untouched!
                </Badge>
                <p className="font-display text-lg font-extrabold text-[#9E1C13]">
                  Caught edited entry #{tamperResult.tampered_sequence} ({tamperResult.tampered_action})
                </p>
                <p className="mt-1 text-xs font-bold text-[#17245C]">
                  Field <code className="rounded bg-white px-1">{tamperResult.tampered_field}</code>{' '}
                  changed from{' '}
                  <code className="rounded bg-white px-1">{String(tamperResult.original_value)}</code>{' '}
                  to{' '}
                  <code className="rounded bg-white px-1">{String(tamperResult.tampered_value)}</code>
                  . Real database chain valid:{' '}
                  <strong>{tamperResult.original_chain_valid ? 'YES' : 'NO'}</strong>. Tampered copy
                  valid: <strong>{tamperResult.tampered_chain_valid ? 'YES' : 'NO'}</strong>.
                </p>
                <p className="mt-2 text-xs font-semibold text-[#9E1C13]">
                  {tamperResult.explanation}
                </p>
              </div>
            )}

            <div className="sticker-surface bg-[#FFF7D6] p-4 text-xs font-semibold text-[#7A4B00]">
              <p className="font-extrabold text-[#17245C]">Important honest limitations</p>
              <p className="mt-1">{verify?.limitations_note}</p>
              <p className="mt-2 font-mono text-[11px] text-[#465384]">
                Spec: {verify?.serialization_spec}
              </p>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
