interface EvaluationBarProps {
  evaluation: number | null;
  mate?: number | null;
  flipped?: boolean;
}

export default function EvaluationBar({
  evaluation,
  mate = null,
  flipped = false,
}: EvaluationBarProps) {
  let whitePct = 50;
  let label = '0.0';

  if (mate !== null && mate !== undefined) {
    whitePct = mate > 0 ? 98 : 2;
    label = `M${Math.abs(mate)}`;
  } else if (evaluation !== null && evaluation !== undefined) {
    const centipawns = evaluation * 100;
    whitePct = Math.min(96, Math.max(4, 100 / (1 + Math.exp(-centipawns / 220))));
    label = `${evaluation > 0 ? '+' : ''}${evaluation.toFixed(1)}`;
  }

  const whiteOnBottom = !flipped;
  const whiteHeight = `${whitePct}%`;
  const blackHeight = `${100 - whitePct}%`;

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '6px',
        height: '100%',
        minHeight: '280px',
      }}
      title={`Evaluation: ${label}`}
    >
      <div
        style={{
          width: '28px',
          flex: 1,
          borderRadius: '8px',
          overflow: 'hidden',
          border: '1px solid var(--border-strong)',
          display: 'flex',
          flexDirection: whiteOnBottom ? 'column' : 'column-reverse',
          background: '#1e2433',
          position: 'relative',
        }}
      >
        <div
          style={{
            height: blackHeight,
            width: '100%',
            background: '#1e2433',
            transition: 'height 260ms ease',
          }}
        />
        <div
          style={{
            height: whiteHeight,
            width: '100%',
            background: '#f8fafc',
            transition: 'height 260ms ease',
          }}
        />
        <span
          style={{
            position: 'absolute',
            left: '50%',
            transform: 'translateX(-50%)',
            ...(whitePct >= 50
              ? { bottom: whiteOnBottom ? '6px' : undefined, top: whiteOnBottom ? undefined : '6px', color: '#0f172a' }
              : { top: whiteOnBottom ? '6px' : undefined, bottom: whiteOnBottom ? undefined : '6px', color: '#f8fafc' }),
            fontSize: '10px',
            fontWeight: 700,
            fontFamily: 'var(--font-mono)',
            userSelect: 'none',
          }}
        >
          {label}
        </span>
      </div>
    </div>
  );
}
