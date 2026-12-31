/**
 * Centralized Indian-rupee formatting helpers (integer paise only — zero float math).
 */

export function formatINR(amountPaise: number, options?: { compact?: boolean; forcePaise?: boolean }): string {
  const safe = Math.trunc(amountPaise);
  const sign = safe < 0 ? '-' : '';
  const abs = Math.abs(safe);
  const rupees = Math.floor(abs / 100);
  const paise = abs % 100;

  if (options?.compact && paise === 0) {
    if (rupees >= 1000 && rupees % 1000 === 0 && rupees < 100000) {
      return `${sign}₹${rupees / 1000}k`;
    }
  }

  const formattedRupees = formatIndianInteger(rupees);
  if (options?.forcePaise || paise > 0) {
    return `${sign}₹${formattedRupees}.${String(paise).padStart(2, '0')}`;
  }
  return `${sign}₹${formattedRupees}`;
}

function formatIndianInteger(num: number): string {
  const str = String(num);
  if (str.length <= 3) return str;
  const lastThree = str.slice(-3);
  let rest = str.slice(0, -3);
  const groups: string[] = [];
  while (rest.length > 2) {
    groups.unshift(rest.slice(-2));
    rest = rest.slice(0, -2);
  }
  if (rest.length > 0) groups.unshift(rest);
  return `${groups.join(',')},${lastThree}`;
}

export function formatTimestampIST(iso: string): string {
  try {
    const dt = new Date(iso);
    return new Intl.DateTimeFormat('en-IN', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    }).format(dt);
  } catch {
    return iso;
  }
}

export function shortenHash(hash: string, edge = 8): string {
  if (hash.length <= edge * 2 + 3) return hash;
  return `${hash.slice(0, edge)}…${hash.slice(-edge)}`;
}
