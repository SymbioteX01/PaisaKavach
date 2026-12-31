import { motion } from 'motion/react';
import { ArrowRight, AlertCircle, ShieldCheck, ArrowUpRight } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useCaseContext } from '../app/CaseContext';
import { formatINR } from '../lib/money';
import { cardEntrance } from '../lib/motion';
import {
  FlowIllustration,
  MagnifierIllustration,
  ShieldCoinIllustration,
  ShieldMascot,
  type MascotMood,
} from '../components/illustrations/Illustrations';
import { Badge } from '../components/ui/Badge';
import { ErrorBanner, Skeleton } from '../components/ui/Feedback';

export function HomePage() {
  const { activeCase, loadingCases, apiError, refreshCases, lastCheck } = useCaseContext();
  const [mood, setMood] = useState<MascotMood>('happy');

  return (
    <div className="space-y-6">
      {/* Hero Banner — echoes PDF Page 1 sticker-book identity */}
      <section className="sticker-hero bg-[#2F6BFF] px-6 py-7 text-white sm:px-10 sm:py-9">
        <div className="grid items-center gap-6 md:grid-cols-[1.15fr_0.85fr]">
          <div>
            <Badge tone="yellow" className="mb-3">
              Catch the money, not the innocent
            </Badge>
            <h1 className="font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-white sm:text-5xl lg:text-[54px]">
              Is your money safe?
            </h1>
            <p className="mt-3 max-w-xl text-base font-bold leading-relaxed text-white/95 sm:text-lg">
              Check a suspicious message. Trace where disputed money went. Review what may still be
              protected. Keep an evidence trail.
            </p>
            <p className="mt-3 text-sm font-bold text-[#FFF3BF]">
              Your money has a bodyguard — built so even a 12-year-old can follow every rupee.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link
                to="/check"
                onMouseEnter={() => setMood('curious')}
                onMouseLeave={() => setMood('happy')}
                className="sticker-btn inline-flex items-center gap-2 bg-[#FFC531] px-5 py-3 text-sm text-[#17245C] sm:text-base"
              >
                <span>Start with Check</span>
                <ArrowRight className="h-4 w-4" strokeWidth={3} />
              </Link>
              <Link
                to="/chase"
                onMouseEnter={() => setMood('happy')}
                className="sticker-btn inline-flex items-center gap-2 bg-white px-5 py-3 text-sm text-[#17245C] sm:text-base"
              >
                <span>Open Asha’s ₹10,000 case</span>
              </Link>
            </div>
          </div>

          <div className="flex justify-center">
            <ShieldMascot mood={mood} className="w-full max-w-[270px] drop-shadow-sm sm:max-w-[300px]" />
          </div>
        </div>
      </section>

      {/* Three Primary Action Cards — Check / Chase / Clear */}
      <section aria-label="Primary actions" className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <motion.div {...cardEntrance(0)}>
          <Link
            to="/check"
            onMouseEnter={() => setMood('alert')}
            onMouseLeave={() => setMood('happy')}
            onFocus={() => setMood('alert')}
            onBlur={() => setMood('happy')}
            className="sticker-tile flex h-full flex-col justify-between bg-[#FF6B5E] p-5 text-[#17245C]"
          >
            <div className="flex items-start justify-between gap-2">
              <h2 className="font-display text-3xl font-extrabold leading-none">Check</h2>
              <MagnifierIllustration className="h-12 w-12 shrink-0" />
            </div>
            <p className="mt-3 text-sm font-bold leading-snug text-[#17245C]/90">
              Spot warning signs before you pay.
            </p>
            <span className="mt-4 inline-flex items-center gap-1.5 text-sm font-extrabold">
              <span>Inspect message</span>
              <ArrowRight className="h-4 w-4" strokeWidth={3} />
            </span>
          </Link>
        </motion.div>

        <motion.div {...cardEntrance(1)}>
          <Link
            to="/chase"
            onMouseEnter={() => setMood('curious')}
            onMouseLeave={() => setMood('happy')}
            onFocus={() => setMood('curious')}
            onBlur={() => setMood('happy')}
            className="sticker-tile flex h-full flex-col justify-between bg-[#FFC531] p-5 text-[#17245C]"
          >
            <div className="flex items-start justify-between gap-2">
              <h2 className="font-display text-3xl font-extrabold leading-none">Chase</h2>
              <FlowIllustration className="h-12 w-12 shrink-0" />
            </div>
            <p className="mt-3 text-sm font-bold leading-snug text-[#17245C]/90">
              Follow the money, account by account.
            </p>
            <span className="mt-4 inline-flex items-center gap-1.5 text-sm font-extrabold">
              <span>Trace ₹10,000 flow</span>
              <ArrowRight className="h-4 w-4" strokeWidth={3} />
            </span>
          </Link>
        </motion.div>

        <motion.div {...cardEntrance(2)}>
          <Link
            to="/clear"
            onMouseEnter={() => setMood('verified')}
            onMouseLeave={() => setMood('happy')}
            onFocus={() => setMood('verified')}
            onBlur={() => setMood('happy')}
            className="sticker-tile flex h-full flex-col justify-between bg-[#16B978] p-5 text-[#17245C]"
          >
            <div className="flex items-start justify-between gap-2">
              <h2 className="font-display text-3xl font-extrabold leading-none">Clear</h2>
              <ShieldCoinIllustration className="h-12 w-12 shrink-0" />
            </div>
            <p className="mt-3 text-sm font-bold leading-snug text-[#17245C]/95">
              See what may be reviewed without unfairly blocking everything.
            </p>
            <span className="mt-4 inline-flex items-center gap-1.5 text-sm font-extrabold">
              <span>Review hold proposal</span>
              <ArrowRight className="h-4 w-4" strokeWidth={3} />
            </span>
          </Link>
        </motion.div>
      </section>

      {/* Active Case Snapshot Rows — echoes PDF Page 1 sticker rows */}
      {apiError ? (
        <ErrorBanner
          title="Backend API not connected"
          message={apiError}
          onRetry={() => void refreshCases()}
        />
      ) : loadingCases ? (
        <div className="space-y-3">
          <Skeleton className="h-20 w-full rounded-[20px]" />
          <Skeleton className="h-16 w-full rounded-[20px]" />
        </div>
      ) : (
        <section aria-label="Active synthetic case overview" className="grid gap-3 md:grid-cols-2">
          <Link
            to="/chase"
            className="sticker-row flex items-center justify-between gap-3 px-5 py-4 transition hover:bg-[#FFFDF5] md:col-span-2"
          >
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-display text-2xl font-extrabold text-[#17245C]">
                  Open case: {activeCase ? formatINR(activeCase.disputed_amount_paise) : '₹10,000'}
                </h3>
                <Badge tone="blue">Synthetic demo</Badge>
              </div>
              <p className="text-sm font-bold text-[#465384]">
                {activeCase?.title ?? 'Electricity message — Asha'} • We are tracing it step by step
              </p>
            </div>
            <ArrowUpRight className="h-6 w-6 shrink-0 text-[#17245C]" />
          </Link>

          <Link
            to="/check"
            className="sticker-row flex items-center justify-between gap-3 px-5 py-3.5 transition hover:bg-[#FFFDF5]"
          >
            <div className="flex items-center gap-3.5">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border-[3px] border-[#17245C] bg-[#FF6B5E] text-[#17245C]">
                <AlertCircle className="h-6 w-6" strokeWidth={2.5} />
              </span>
              <div>
                <p className="font-display text-lg font-extrabold leading-tight">
                  {lastCheck ? 'Latest message check' : 'Electricity message'}
                </p>
                <p className="text-xs font-bold text-[#465384]">
                  {lastCheck ? `Score ${lastCheck.score}/100` : 'Pre-loaded demo check'}
                </p>
              </div>
            </div>
            <Badge tone={lastCheck ? (lastCheck.verdict === 'red' ? 'coral' : lastCheck.verdict === 'amber' ? 'yellow' : 'green') : 'coral'}>
              {lastCheck ? lastCheck.verdict.toUpperCase() : 'Danger'}
            </Badge>
          </Link>

          <Link
            to="/verify"
            className="sticker-row flex items-center justify-between gap-3 px-5 py-3.5 transition hover:bg-[#FFFDF5]"
          >
            <div className="flex items-center gap-3.5">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border-[3px] border-[#17245C] bg-[#FFC531] text-[#17245C]">
                <ShieldCheck className="h-6 w-6" strokeWidth={2.5} />
              </span>
              <div>
                <p className="font-display text-lg font-extrabold leading-tight">Verify case record</p>
                <p className="text-xs font-bold text-[#465384]">SHA-256 hash-chained audit trail</p>
              </div>
            </div>
            <span className="font-display text-base font-extrabold text-[#16B978]">Sealed ›</span>
          </Link>
        </section>
      )}
    </div>
  );
}
