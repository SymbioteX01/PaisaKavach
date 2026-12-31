import type { ReactNode } from 'react';

export function StickerCard({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return <div className={`sticker-surface p-5 ${className}`}>{children}</div>;
}
