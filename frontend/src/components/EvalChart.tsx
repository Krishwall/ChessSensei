import type { MoveAnalysis } from '../types/game';

interface EvalChartProps {
  moves: MoveAnalysis[];
  selectedMoveIndex: number;
  onSelectMove: (index: number) => void;
}

function clampEval(move: MoveAnalysis): number {
  if (move.mate !== null && move.mate !== undefined) {
    return move.mate > 0 ? 8 : -8;
  }
  const ev = move.evaluation ?? 0;
  return Math.max(-8, Math.min(8, ev));
}

export default function EvalChart({
  moves,
  selectedMoveIndex,
  onSelectMove,
}: EvalChartProps) {
  if (moves.length === 0) return null;

  const width = 600;
  const height = 84;
  const midY = height / 2;

  const points = moves.map((m, idx) => {
    const x = moves.length === 1 ? width / 2 : (idx / (moves.length - 1)) * width;
    const clamped = clampEval(m);
    const y = midY - (clamped / 8) * (midY - 8);
    return { x, y, move: m, idx };
  });

  const linePath = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`)
    .join(' ');

  const areaPath = `${linePath} L ${points[points.length - 1].x.toFixed(1)} ${midY} L ${points[0].x.toFixed(1)} ${midY} Z`;

  const selectedPoint =
    selectedMoveIndex >= 0 && selectedMoveIndex < points.length
      ? points[selectedMoveIndex]
      : null;

  return (
    <div
      className="glass-panel"
      style={{
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: '6px',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '11.5px',
          color: 'var(--text-muted)',
        }}
      >
        <span style={{ fontWeight: 600 }}>Evaluation Flow</span>
        <span>Click any point to jump to move</span>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', height: '72px', cursor: 'pointer', display: 'block' }}
        onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
          const targetIdx = Math.round(ratio * (moves.length - 1));
          onSelectMove(targetIdx);
        }}
      >
        <line
          x1="0"
          y1={midY}
          x2={width}
          y2={midY}
          stroke="rgba(148, 163, 184, 0.25)"
          strokeDasharray="4 4"
        />

        <path d={areaPath} fill="rgba(16, 185, 129, 0.16)" />
        <path d={linePath} fill="none" stroke="#34d399" strokeWidth="2" />

        {points.map((p) => {
          const cls = p.move.classification.toLowerCase();
          if (
            cls !== 'blunder' &&
            cls !== 'mistake' &&
            cls !== 'missed_win' &&
            cls !== 'brilliant' &&
            cls !== 'great'
          ) {
            return null;
          }
          const color =
            cls === 'brilliant'
              ? '#00e676'
              : cls === 'great'
              ? '#3b82f6'
              : cls === 'blunder' || cls === 'missed_win'
              ? '#f43f5e'
              : '#fb923c';
          return (
            <circle
              key={p.move.ply}
              cx={p.x}
              cy={p.y}
              r="3.6"
              fill={color}
              stroke="#0b0e14"
              strokeWidth="1"
            />
          );
        })}

        {selectedPoint && (
          <g>
            <line
              x1={selectedPoint.x}
              y1="0"
              x2={selectedPoint.x}
              y2={height}
              stroke="rgba(251, 191, 36, 0.55)"
              strokeWidth="1.5"
            />
            <circle
              cx={selectedPoint.x}
              cy={selectedPoint.y}
              r="5"
              fill="#fbbf24"
              stroke="#0b0e14"
              strokeWidth="1.5"
            />
          </g>
        )}
      </svg>
    </div>
  );
}
