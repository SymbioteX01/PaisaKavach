export function Skeleton({ className = 'h-6 w-full' }: { className?: string }) {
  return (
    <div
      className={`animate-pulse rounded-xl border-2 border-[#17245C]/15 bg-[#E8F2FF] ${className}`}
      aria-hidden="true"
    />
  );
}

export function ErrorBanner({
  title = 'Could not load data',
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-2xl border-[3px] border-[#17245C] bg-[#FFE6E3] p-5 text-[#17245C] shadow-[0_4px_0_#17245C]"
    >
      <p className="font-display text-lg font-extrabold text-[#9E1C13]">{title}</p>
      <p className="mt-1 text-sm font-semibold text-[#17245C]/90">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 rounded-full border-2 border-[#17245C] bg-white px-4 py-1.5 text-sm font-extrabold hover:bg-[#FFF7D6]"
        >
          Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="sticker-surface flex flex-col items-center justify-center px-6 py-10 text-center">
      <h3 className="font-display text-xl font-extrabold text-[#17245C]">{title}</h3>
      <p className="mt-1 max-w-md text-sm font-semibold text-[#465384]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
