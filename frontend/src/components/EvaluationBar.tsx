

interface EvaluationBarProps {
  evaluation: number | null;
}

export default function EvaluationBar({
  evaluation,
}: EvaluationBarProps) {
  if (evaluation === null) {
    return (
      <p>Stockfish evaluation unavailable for this position.</p>
    );
  }

  // Convert pawn evaluation into centipawns for visualization.
  const centipawns = evaluation * 100;

  const whitePercentage =
    100 / (1 + Math.exp(-centipawns / 200));

  const blackPercentage = 100 - whitePercentage;

  return (
    <div style={{ width: '100%', maxWidth: '560px' }}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          marginBottom: '8px',
          fontWeight: 'bold',
        }}
      >
        <span>
          White: {evaluation > 0 ? '+' : ''}
          {evaluation.toFixed(2)}
        </span>

        <span>
          Black: {(-evaluation).toFixed(2)}
        </span>
      </div>

      <div
        style={{
          height: '22px',
          display: 'flex',
          overflow: 'hidden',
          borderRadius: '5px',
          border: '1px solid #777',
        }}
      >
        <div
          style={{
            width: `${whitePercentage}%`,
            background: '#f5f5f5',
            transition: 'width 250ms ease',
          }}
        />

        <div
          style={{
            width: `${blackPercentage}%`,
            background: '#333',
            transition: 'width 250ms ease',
          }}
        />
      </div>
    </div>
  );
}
