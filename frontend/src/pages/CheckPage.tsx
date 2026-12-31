import { motion } from 'motion/react';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Eraser,
  PlusCircle,
  SearchCheck,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCaseContext } from '../app/CaseContext';
import { api, ApiError } from '../lib/api';
import { checkFormSchema, customCaseSchema, MAX_CHECK_LENGTH } from '../lib/validation';
import type { CheckResult, InputKind, StoredCheck } from '../types/api';
import { RiskGauge } from '../components/RiskGauge';
import { Badge } from '../components/ui/Badge';
import { ErrorBanner } from '../components/ui/Feedback';
import { Modal } from '../components/ui/Modal';
import { StickerButton } from '../components/ui/StickerButton';
import { useToast } from '../components/ui/Toast';

const EXAMPLES: Array<{ label: string; kind: InputKind; text: string; tone: 'coral' | 'yellow' | 'green' }> = [
  {
    label: 'Electricity scam (₹10,000)',
    kind: 'message',
    tone: 'coral',
    text: 'Pay ₹10,000 now or your electricity is cut tonight!',
  },
  {
    label: 'Bank ₹2 fee scam',
    kind: 'message',
    tone: 'coral',
    text: 'Your bank account will be blocked today. Pay a ₹2 verification fee using this link immediately.',
  },
  {
    label: 'Safe-looking statement',
    kind: 'message',
    tone: 'green',
    text: "Your monthly statement is available. Open your bank's official app to review it.",
  },
  {
    label: 'UPI ID format check',
    kind: 'upi_id',
    tone: 'yellow',
    text: 'kyc-refund-helpdesk@unknownbank',
  },
];

const REASON_COLORS = ['bg-[#FF6B5E]', 'bg-[#FFC531]', 'bg-[#26CE88]'];

export function CheckPage() {
  const navigate = useNavigate();
  const { lastCheck, setLastCheck, markStageComplete, refreshCases, setActiveCaseId } = useCaseContext();
  const { notify } = useToast();

  const [inputKind, setInputKind] = useState<InputKind>('message');
  const [text, setText] = useState<string>(EXAMPLES[0].text);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CheckResult | null>(lastCheck);
  const [history, setHistory] = useState<StoredCheck[]>([]);

  const [caseModalOpen, setCaseModalOpen] = useState(false);
  const [caseTitle, setCaseTitle] = useState('Suspicious payment check');
  const [victimName, setVictimName] = useState('Demo User');
  const [disputedRupees, setDisputedRupees] = useState('10000');
  const [creatingCase, setCreatingCase] = useState(false);

  const loadHistory = async () => {
    try {
      const res = await api.listChecks();
      setHistory(res.checks);
    } catch {
      // Ignore history fetch errors; primary action surfaces errors explicitly.
    }
  };

  useEffect(() => {
    void loadHistory();
  }, []);

  const runCheck = async (overrideText?: string, overrideKind?: InputKind) => {
    const candidateText = overrideText ?? text;
    const candidateKind = overrideKind ?? inputKind;

    const parsed = checkFormSchema.safeParse({ text: candidateText, input_kind: candidateKind });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? 'Please enter valid text.');
      return;
    }

    setError(null);
    setLoading(true);
    try {
      const data = await api.checkInput(parsed.data.text, parsed.data.input_kind, true);
      setResult(data);
      setLastCheck(data);
      markStageComplete('check');
      void loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to run check right now.');
    } finally {
      setLoading(false);
    }
  };

  const handleLoadExample = (ex: (typeof EXAMPLES)[number]) => {
    setInputKind(ex.kind);
    setText(ex.text);
    setError(null);
  };

  const handleDeleteCheck = async (checkId: string) => {
    try {
      await api.deleteCheck(checkId);
      setHistory((prev) => prev.filter((item) => item.id !== checkId));
      notify('Minimized check record removed.', 'info');
    } catch {
      notify('Could not delete check record.', 'error');
    }
  };

  const handleCreateCustomCase = async () => {
    const parsed = customCaseSchema.safeParse({
      title: caseTitle,
      victim_name: victimName,
      disputed_rupees: disputedRupees,
    });
    if (!parsed.success) {
      notify(parsed.error.issues[0]?.message ?? 'Check case form inputs.', 'error');
      return;
    }
    setCreatingCase(true);
    try {
      const created = await api.createCase({
        title: parsed.data.title,
        victim_name: parsed.data.victim_name,
        disputed_amount_paise: Number(parsed.data.disputed_rupees) * 100,
        related_check_id: result?.id ?? null,
        include_sample_hops: true,
        attribution_policy: 'fifo',
      });
      await refreshCases(created.id);
      setActiveCaseId(created.id);
      setCaseModalOpen(false);
      notify(`Created synthetic demo case ${created.id}.`, 'success');
      navigate('/chase');
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Failed to create synthetic case.', 'error');
    } finally {
      setCreatingCase(false);
    }
  };

  const heroBg =
    !result
      ? 'bg-[#FF6B5E]'
      : result.verdict === 'red'
        ? 'bg-[#FF6B5E]'
        : result.verdict === 'amber'
          ? 'bg-[#FFC531]'
          : 'bg-[#16B978]';

  const heroTitle = !result
    ? 'Check before paying'
    : result.verdict === 'red'
      ? "Stop! Don't pay"
      : result.verdict === 'amber'
        ? 'Wait and double-check'
        : 'No warning signs found';

  const heroSubtitle = !result
    ? 'Paste a message, SMS, or UPI ID to spot common scam signals offline.'
    : result.verdict === 'red'
      ? 'This message looks like a scam'
      : result.verdict === 'amber'
        ? 'Some configured warning signs matched'
        : 'Still verify in the official app — not a guarantee of safety';

  return (
    <div className="space-y-6">
      {/* Dynamic Hero Banner with Animated Risk Gauge (matches PDF Page 2!) */}
      <section className={`sticker-hero ${heroBg} px-6 py-7 text-[#17245C] sm:px-10 sm:py-8`}>
        <div className="grid items-center gap-6 md:grid-cols-[1fr_auto]">
          <div>
            <Badge tone="neutral" className="mb-3 bg-white">
              {inputKind === 'upi_id' ? 'Format check only — no identity lookup' : 'Offline rules engine — zero LLM needed'}
            </Badge>
            <h1 className="font-display text-4xl font-extrabold leading-tight sm:text-5xl">
              {heroTitle}
            </h1>
            <p className="mt-2 max-w-lg text-base font-bold text-[#17245C]/90 sm:text-lg">
              {heroSubtitle}
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => {
                  setInputKind('message');
                  setError(null);
                }}
                className={`rounded-full border-2 border-[#17245C] px-4 py-1.5 text-sm font-extrabold transition ${
                  inputKind === 'message' ? 'bg-[#17245C] text-white' : 'bg-white text-[#17245C]'
                }`}
              >
                Message / SMS
              </button>
              <button
                type="button"
                onClick={() => {
                  setInputKind('upi_id');
                  setError(null);
                }}
                className={`rounded-full border-2 border-[#17245C] px-4 py-1.5 text-sm font-extrabold transition ${
                  inputKind === 'upi_id' ? 'bg-[#17245C] text-white' : 'bg-white text-[#17245C]'
                }`}
              >
                UPI ID (format only)
              </button>
            </div>
          </div>

          <div className="flex justify-center">
            <RiskGauge score={result?.score ?? 0} verdict={result?.verdict ?? 'green'} />
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
        {/* Left: Input Card + Example Loaders */}
        <section className="sticker-surface p-5 sm:p-6">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="check-input" className="font-display text-xl font-extrabold text-[#17245C]">
              {inputKind === 'upi_id' ? 'Paste a UPI ID' : 'Paste a message or payment request'}
            </label>
            <span className="font-mono text-xs font-bold text-[#465384]">
              {text.length} / {MAX_CHECK_LENGTH}
            </span>
          </div>

          <textarea
            id="check-input"
            rows={4}
            maxLength={MAX_CHECK_LENGTH}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={
              inputKind === 'upi_id'
                ? 'Example: name@okhdfcbank'
                : 'Paste SMS, WhatsApp text, or payment request… (treated strictly as plain text)'
            }
            className="mt-3 w-full rounded-2xl border-[3px] border-[#17245C] bg-[#F3F9FF] p-4 text-base font-bold text-[#17245C] placeholder:text-[#6472A0] focus:bg-white"
          />

          <p className="mt-2 text-xs font-semibold text-[#465384]">
            Safety note: Links and scripts inside pasted text are never opened or executed.
          </p>

          {error && (
            <div className="mt-3">
              <ErrorBanner title="Check input" message={error} />
            </div>
          )}

          <div className="mt-4 flex flex-wrap gap-3">
            <StickerButton
              variant="blue"
              disabled={loading}
              onClick={() => void runCheck()}
              className="flex-1 sm:flex-none"
            >
              <SearchCheck className="h-5 w-5" />
              <span>{loading ? 'Checking…' : inputKind === 'upi_id' ? 'Check format' : 'Check message'}</span>
            </StickerButton>
            <StickerButton
              variant="white"
              onClick={() => {
                setText('');
                setResult(null);
                setError(null);
              }}
            >
              <Eraser className="h-4 w-4" />
              <span>Clear</span>
            </StickerButton>
          </div>

          <div className="mt-5 border-t-2 border-dashed border-[#17245C]/20 pt-4">
            <p className="mb-2 text-xs font-extrabold uppercase tracking-wider text-[#465384]">
              One-click examples
            </p>
            <div className="flex flex-wrap gap-2">
              {EXAMPLES.map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => handleLoadExample(ex)}
                  className="rounded-full border-2 border-[#17245C] bg-[#FFFDF5] px-3 py-1.5 text-xs font-extrabold text-[#17245C] hover:bg-[#FFF7D6]"
                >
                  {ex.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* Right: Structured Verdict & Reasons (matches PDF Page 2 rows!) */}
        <section className="space-y-3" aria-live="polite">
          {!result ? (
            <div className="sticker-surface flex h-full flex-col items-center justify-center p-8 text-center">
              <ShieldAlert className="h-12 w-12 text-[#2F6BFF]" />
              <h2 className="font-display mt-3 text-2xl font-extrabold">Ready to scan</h2>
              <p className="mt-1 max-w-sm text-sm font-semibold text-[#465384]">
                Click <strong>Check message</strong> to see up to three clear warning signs and the
                safest next step.
              </p>
            </div>
          ) : (
            <motion.div
              key={`${result.input_sha256}-${result.input_kind}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-3"
            >
              <div className="sticker-row px-5 py-4">
                <p className="text-base font-bold italic text-[#17245C]">
                  “{result.input_preview}”
                </p>
                <p className="mt-1 font-mono text-[11px] font-semibold text-[#6472A0]">
                  Redacted preview saved • SHA-256: {result.input_sha256.slice(0, 14)}…
                </p>
              </div>

              {result.reasons.length === 0 ? (
                <div className="sticker-row flex items-start gap-3.5 bg-[#DCFCE7] px-5 py-4">
                  <CheckCircle2 className="mt-0.5 h-7 w-7 shrink-0 text-[#0E6D47]" />
                  <div>
                    <p className="font-display text-lg font-extrabold text-[#0E6D47]">
                      No configured warning signs found
                    </p>
                    <p className="text-sm font-semibold text-[#17245C]/90">
                      {result.safety_guarantee_note}
                    </p>
                  </div>
                </div>
              ) : (
                result.reasons.map((reason, idx) => (
                  <div
                    key={reason.rule_id}
                    className="sticker-row flex items-center justify-between gap-3 px-4 py-3.5"
                  >
                    <div className="flex items-center gap-3.5">
                      <span
                        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-[3px] border-[#17245C] font-display text-lg font-extrabold text-[#17245C] ${REASON_COLORS[idx % 3]}`}
                      >
                        {idx + 1}
                      </span>
                      <div>
                        <p className="font-display text-lg font-extrabold leading-tight text-[#17245C]">
                          {reason.title}
                        </p>
                        <p className="text-xs font-semibold text-[#465384]">{reason.explanation}</p>
                      </div>
                    </div>
                    <span className="shrink-0 text-sm font-extrabold text-[#465384]">
                      {reason.short_tag}
                    </span>
                  </div>
                ))
              )}

              {/* Recommended Next Action */}
              <div className="sticker-row bg-[#E6EEFF] px-5 py-4">
                <p className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-[#1D4ED8]">
                  <AlertTriangle className="h-4 w-4" />
                  <span>Recommended next action</span>
                </p>
                <p className="mt-1 text-sm font-bold text-[#17245C]">{result.next_action}</p>
              </div>

              <div className="flex flex-wrap gap-3 pt-1">
                <StickerButton
                  variant="blue"
                  className="flex-1"
                  onClick={() => navigate('/chase')}
                >
                  <span>Open Asha’s ₹10,000 trace</span>
                  <ArrowRight className="h-4 w-4" />
                </StickerButton>
                <StickerButton variant="yellow" onClick={() => setCaseModalOpen(true)}>
                  <PlusCircle className="h-4 w-4" />
                  <span>Create demo case</span>
                </StickerButton>
              </div>

              <p className="rounded-xl border border-[#17245C]/25 bg-white/80 px-3.5 py-2 text-[11px] font-semibold text-[#465384]">
                {result.score_note} {result.disclaimer}
              </p>
            </motion.div>
          )}
        </section>
      </div>

      {/* Recent Minimized Check Records (with delete control) */}
      {history.length > 0 && (
        <section className="sticker-surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-display text-xl font-extrabold">Recent checks (minimized)</h2>
            <span className="text-xs font-semibold text-[#465384]">
              Only redacted previews & hashes are retained.
            </span>
          </div>
          <div className="mt-3 divide-y-2 divide-[#17245C]/10">
            {history.slice(0, 5).map((item) => (
              <div key={item.id} className="flex items-center justify-between gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-bold text-[#17245C]">{item.input_preview}</p>
                  <p className="text-xs font-semibold text-[#465384]">
                    {item.input_kind === 'upi_id' ? 'UPI format' : 'Message'} • Score {item.score}/100
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge
                    tone={
                      item.verdict === 'red' ? 'coral' : item.verdict === 'amber' ? 'yellow' : 'green'
                    }
                  >
                    {item.verdict.toUpperCase()}
                  </Badge>
                  <button
                    type="button"
                    aria-label={`Delete check ${item.id}`}
                    onClick={() => void handleDeleteCheck(item.id)}
                    className="rounded-full border-2 border-[#17245C]/25 p-1.5 text-[#465384] hover:border-[#17245C] hover:bg-[#FFE6E3] hover:text-[#9E1C13]"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Create Custom Synthetic Case Modal */}
      <Modal
        open={caseModalOpen}
        onClose={() => setCaseModalOpen(false)}
        title="Create synthetic demo case"
      >
        <p className="mb-4 text-sm font-semibold text-[#465384]">
          This creates a completely synthetic demo case with sample multi-hop transfers so you can
          explore tracing and review.
        </p>
        <div className="space-y-3">
          <div>
            <label htmlFor="custom-case-title" className="text-xs font-extrabold text-[#17245C]">
              Case title
            </label>
            <input
              id="custom-case-title"
              value={caseTitle}
              onChange={(e) => setCaseTitle(e.target.value)}
              className="mt-1 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 font-bold"
            />
          </div>
          <div>
            <label htmlFor="custom-victim" className="text-xs font-extrabold text-[#17245C]">
              Demo reporter name
            </label>
            <input
              id="custom-victim"
              value={victimName}
              onChange={(e) => setVictimName(e.target.value)}
              className="mt-1 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 font-bold"
            />
          </div>
          <div>
            <label htmlFor="custom-amount" className="text-xs font-extrabold text-[#17245C]">
              Disputed amount (₹ whole rupees)
            </label>
            <input
              id="custom-amount"
              inputMode="numeric"
              value={disputedRupees}
              onChange={(e) => setDisputedRupees(e.target.value.replace(/[^\d]/g, ''))}
              className="mt-1 w-full rounded-xl border-2 border-[#17245C] bg-[#F3F9FF] px-3 py-2 font-mono font-bold"
            />
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2.5">
          <StickerButton variant="white" onClick={() => setCaseModalOpen(false)}>
            Cancel
          </StickerButton>
          <StickerButton
            variant="yellow"
            disabled={creatingCase}
            onClick={() => void handleCreateCustomCase()}
          >
            {creatingCase ? 'Creating…' : 'Create & trace'}
          </StickerButton>
        </div>
      </Modal>
    </div>
  );
}
