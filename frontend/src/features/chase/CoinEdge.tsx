import { BaseEdge, EdgeLabelRenderer, getSmoothStepPath, type Edge, type EdgeProps } from '@xyflow/react';
import { formatINR } from '../../lib/money';
import { useReducedMotionSafe } from '../../hooks/useReducedMotionSafe';

export interface CoinEdgeData extends Record<string, unknown> {
  amountPaise: number;
  tracedAmountPaise: number;
  isTraced: boolean;
  isCashExit: boolean;
  refCode: string;
}

export type CoinFlowEdge = Edge<CoinEdgeData, 'coinEdge'>;

export function CoinEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  markerEnd,
}: EdgeProps<CoinFlowEdge>) {
  const reduced = useReducedMotionSafe();
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
    borderRadius: 36,
  });

  const isTraced = data?.isTraced ?? false;
  const amount = data?.amountPaise ?? 0;

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={markerEnd}
        style={{
          stroke: isTraced ? '#FFFFFF' : 'rgba(255,255,255,0.45)',
          strokeWidth: isTraced ? 5 : 3,
          strokeDasharray: isTraced ? '10 8' : '4 6',
        }}
        className={isTraced && !reduced ? 'edge-dash-animate' : undefined}
      />
      {/* Animated rupee dot gliding along traced route */}
      {isTraced && !reduced && (
        <circle r="7" fill="#FFC531" stroke="#17245C" strokeWidth="2.5">
          <animateMotion dur="2.6s" repeatCount="indefinite" path={edgePath} />
        </circle>
      )}
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            pointerEvents: 'none',
          }}
          className="flex items-center gap-1 rounded-full border-2 border-[#17245C] bg-[#FFC531] px-2.5 py-0.5 text-xs font-extrabold text-[#17245C] shadow-[0_2px_0_#17245C]"
        >
          <span>₹</span>
          <span>{formatINR(amount, { compact: true }).replace('₹', '')}</span>
        </div>
      </EdgeLabelRenderer>
    </>
  );
}
