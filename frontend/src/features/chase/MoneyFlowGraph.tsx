import {
  Controls,
  MarkerType,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type EdgeTypes,
  type NodeTypes,
} from '@xyflow/react';
import { Maximize2, RotateCcw } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import type { TraceResult } from '../../types/api';
import { AccountNode, type AccountFlowNode } from './AccountNode';
import { CoinEdge, type CoinFlowEdge } from './CoinEdge';

const nodeTypes: NodeTypes = { accountNode: AccountNode };
const edgeTypes: EdgeTypes = { coinEdge: CoinEdge };

function GraphInner({
  trace,
  selectedAccountId,
  onSelectAccount,
}: {
  trace: TraceResult;
  selectedAccountId: string | null;
  onSelectAccount: (accountId: string) => void;
}) {
  const { fitView } = useReactFlow();
  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const [isMobile, setIsMobile] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth < 640 : false
  );

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 639px)');
    const update = () => setIsMobile(mq.matches);
    update();
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, []);

  const { nodes, edges } = useMemo(() => {
    const byHop = new Map<number, typeof trace.nodes>();
    for (const node of trace.nodes) {
      const col = node.category === 'source' ? 0 : Math.max(1, node.hop || 1);
      const list = byHop.get(col) ?? [];
      list.push(node);
      byHop.set(col, list);
    }

    const laidOutNodes: AccountFlowNode[] = [];
    const sortedCols = [...byHop.keys()].sort((a, b) => a - b);
    for (const col of sortedCols) {
      const group = byHop.get(col) ?? [];
      if (isMobile) {
        // Vertical layout mirroring PDF Page 3 on narrow screens (< 640px)
        const y = 30 + col * 175;
        const totalWidth = (group.length - 1) * 165;
        group.forEach((node, idx) => {
          const x = 135 - totalWidth / 2 + idx * 165;
          laidOutNodes.push({
            id: node.account_id,
            type: 'accountNode',
            sourcePosition: Position.Bottom,
            targetPosition: Position.Top,
            position: { x, y },
            data: {
              node,
              isSelected: selectedAccountId === node.account_id,
              onSelect: onSelectAccount,
            },
          });
        });
      } else {
        // Horizontal flow layout for tablet / laptop / 16:9 projector
        const x = 60 + col * 220;
        const totalHeight = (group.length - 1) * 185;
        group.forEach((node, idx) => {
          const y = 140 - totalHeight / 2 + idx * 185;
          laidOutNodes.push({
            id: node.account_id,
            type: 'accountNode',
            sourcePosition: Position.Right,
            targetPosition: Position.Left,
            position: { x, y },
            data: {
              node,
              isSelected: selectedAccountId === node.account_id,
              onSelect: onSelectAccount,
            },
          });
        });
      }
    }

    const laidOutEdges: CoinFlowEdge[] = trace.edges.map((edge) => ({
      id: edge.tx_id,
      source: edge.from_account_id,
      target: edge.to_account_id,
      sourceHandle: isMobile ? 'bottom' : undefined,
      targetHandle: isMobile ? 'top' : undefined,
      type: 'coinEdge',
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: edge.is_traced ? '#FFFFFF' : 'rgba(255,255,255,0.5)',
        width: 18,
        height: 18,
      },
      data: {
        amountPaise: edge.amount_paise,
        tracedAmountPaise: edge.traced_amount_paise,
        isTraced: edge.is_traced,
        isCashExit: edge.destination_type === 'cash_withdrawal' || edge.destination_type === 'external_exit',
        refCode: edge.transaction_reference,
      },
    }));

    return { nodes: laidOutNodes, edges: laidOutEdges };
  }, [trace, selectedAccountId, onSelectAccount, isMobile]);

  // Refit cleanly whenever layout orientation or container dimensions change
  useEffect(() => {
    const raf = requestAnimationFrame(() => {
      void fitView({ padding: isMobile ? 0.16 : 0.28, duration: 200 });
    });
    const el = wrapperRef.current;
    if (!el || typeof ResizeObserver === 'undefined') {
      return () => cancelAnimationFrame(raf);
    }
    const observer = new ResizeObserver(() => {
      void fitView({ padding: isMobile ? 0.16 : 0.28, duration: 0 });
    });
    observer.observe(el);
    return () => {
      cancelAnimationFrame(raf);
      observer.disconnect();
    };
  }, [fitView, isMobile, nodes.length]);

  return (
    <div className="overflow-hidden rounded-[26px] border-[3px] border-[#17245C] bg-[#5E42F3] shadow-[0_6px_0_#17245C]">
      {/* Separate top toolbar row so badge and buttons can NEVER overlap on mobile */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b-[3px] border-[#17245C] bg-[#4B31D9] px-3 py-2">
        <div className="flex items-center gap-2 rounded-full border-2 border-[#17245C] bg-white px-3 py-1 text-xs font-extrabold text-[#17245C]">
          <span className="h-2.5 w-2.5 shrink-0 rounded-full bg-[#FFC531]" />
          <span className="sm:hidden">Tap a circle to inspect</span>
          <span className="hidden sm:inline">Click any account circle to inspect</span>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            onClick={() => void fitView({ padding: isMobile ? 0.16 : 0.26, duration: 250 })}
            className="inline-flex items-center gap-1 rounded-full border-2 border-[#17245C] bg-white px-2.5 py-1 text-xs font-extrabold text-[#17245C] hover:bg-[#FFF7D6]"
            aria-label="Fit graph to view"
          >
            <Maximize2 className="h-3.5 w-3.5" />
            <span>Fit</span>
          </button>
          <button
            type="button"
            onClick={() => void fitView({ padding: isMobile ? 0.16 : 0.26, duration: 250 })}
            className="inline-flex items-center gap-1 rounded-full border-2 border-[#17245C] bg-white px-2.5 py-1 text-xs font-extrabold text-[#17245C] hover:bg-[#FFF7D6]"
            aria-label="Reset graph zoom"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Reset</span>
          </button>
        </div>
      </div>

      {/* Explicit sized canvas wrapper */}
      <div ref={wrapperRef} className="relative h-[430px] w-full sm:h-[400px]">
        <ReactFlow
          key={isMobile ? 'vertical' : 'horizontal'}
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          fitView
          fitViewOptions={{ padding: isMobile ? 0.16 : 0.28 }}
          minZoom={0.25}
          maxZoom={1.8}
          proOptions={{ hideAttribution: true }}
          nodesDraggable={true}
        >
          <Controls position="bottom-left" showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  );
}

export function MoneyFlowGraph(props: {
  trace: TraceResult;
  selectedAccountId: string | null;
  onSelectAccount: (accountId: string) => void;
}) {
  return (
    <ReactFlowProvider>
      <GraphInner {...props} />
    </ReactFlowProvider>
  );
}
