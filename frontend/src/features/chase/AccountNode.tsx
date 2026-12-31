import { Handle, Position, type Node, type NodeProps } from '@xyflow/react';
import { Banknote, HelpCircle } from 'lucide-react';
import { useEffect, useRef } from 'react';
import rough from 'roughjs';
import { formatINR } from '../../lib/money';
import type { TraceNode } from '../../types/api';

export interface AccountNodeData extends Record<string, unknown> {
  node: TraceNode;
  isSelected: boolean;
  onSelect: (accountId: string) => void;
}

export type AccountFlowNode = Node<AccountNodeData, 'accountNode'>;

export function AccountNode({ data }: NodeProps<AccountFlowNode>) {
  const { node, isSelected, onSelect } = data;
  const roughRef = useRef<SVGSVGElement | null>(null);

  // Hand-drawn roughjs highlight ring sparingly used on the selected node.
  useEffect(() => {
    const svg = roughRef.current;
    if (!svg) return;
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    if (!isSelected) return;
    const rc = rough.svg(svg);
    svg.appendChild(
      rc.ellipse(68, 68, 128, 128, {
        stroke: '#FFC531',
        strokeWidth: 4,
        roughness: 1.6,
        bowing: 1.5,
      })
    );
  }, [isSelected]);

  let bg = 'bg-white';
  let textTone = 'text-[#17245C]';
  let displayAmount = formatINR(node.attributed_retained_paise, { compact: true });
  let subLabel = 'retained';

  if (node.category === 'source') {
    bg = 'bg-[#FFC531]';
    displayAmount = formatINR(node.total_out_paise || node.attributed_in_paise, { compact: true });
    subLabel = 'sent';
  } else if (node.category === 'withdrawn') {
    bg = 'bg-white';
    displayAmount = formatINR(node.attributed_retained_paise, { compact: true });
    subLabel = 'cash exit';
  } else if (node.category === 'unresolved') {
    bg = 'bg-[#FFF7D6]';
    displayAmount = formatINR(node.attributed_retained_paise, { compact: true });
    subLabel = 'unknown';
  } else if (node.account_type === 'recipient') {
    bg = 'bg-[#26CE88]';
    displayAmount = formatINR(node.attributed_retained_paise, { compact: true });
    subLabel = node.unrelated_balance_paise > 0 ? `+${formatINR(node.unrelated_balance_paise, { compact: true })} own` : 'received';
  } else if (node.account_type === 'intermediary') {
    bg = 'bg-[#FF6B5E]';
    textTone = 'text-[#17245C]';
    displayAmount = formatINR(node.attributed_in_paise, { compact: true });
    subLabel = node.attributed_retained_paise > 0 ? `${formatINR(node.attributed_retained_paise, { compact: true })} left` : 'passed on';
  }

  return (
    <div className="relative flex items-center justify-center">
      <svg
        ref={roughRef}
        width="136"
        height="136"
        viewBox="0 0 136 136"
        className="pointer-events-none absolute"
        aria-hidden="true"
      />
      <Handle type="target" position={Position.Left} className="!h-3 !w-3 !border-2 !border-[#17245C] !bg-white" />
      <Handle type="target" position={Position.Top} id="top" className="!h-3 !w-3 !border-2 !border-[#17245C] !bg-white" />
      <button
        type="button"
        onClick={() => onSelect(node.account_id)}
        aria-label={`${node.account_label}, ${displayAmount} ${subLabel}. Click for details.`}
        className={`relative flex h-[116px] w-[116px] flex-col items-center justify-center rounded-full border-[3.5px] border-[#17245C] px-2 text-center shadow-[0_5px_0_#17245C] transition hover:-translate-y-0.5 focus-visible:outline-offset-4 ${bg} ${textTone} ${
          isSelected ? 'ring-4 ring-[#FFC531]/80' : ''
        }`}
      >
        {node.category === 'withdrawn' && <Banknote className="mb-0.5 h-4 w-4 text-[#17245C]" />}
        {node.category === 'unresolved' && <HelpCircle className="mb-0.5 h-4 w-4 text-[#9E1C13]" />}
        <span className="font-display max-w-[96px] truncate text-base font-extrabold leading-tight">
          {node.account_label}
        </span>
        <span className="font-display text-lg font-extrabold leading-tight">{displayAmount}</span>
        <span className="mt-0.5 rounded-full bg-black/10 px-2 py-0.5 text-[10px] font-extrabold leading-none">
          {subLabel}
        </span>
      </button>
      <Handle type="source" position={Position.Right} className="!h-3 !w-3 !border-2 !border-[#17245C] !bg-white" />
      <Handle type="source" position={Position.Bottom} id="bottom" className="!h-3 !w-3 !border-2 !border-[#17245C] !bg-white" />
    </div>
  );
}
