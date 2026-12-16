import ChessPieceSvg from './ChessPieceSvg';

interface ChessBoardProps {
  fen: string;
  flipped?: boolean;
  lastMoveUci?: string | null;
  bestMoveUci?: string | null;
  showBestArrow?: boolean;
}

const FILES = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];

function parseFen(fen: string): string[][] {
  const placement = fen.split(' ')[0];
  const rows = placement.split('/');

  return rows.map((row) => {
    const squares: string[] = [];

    for (const char of row) {
      if (/[1-8]/.test(char)) {
        for (let i = 0; i < Number(char); i++) {
          squares.push('');
        }
      } else {
        squares.push(char);
      }
    }

    return squares;
  });
}

function uciSquareToCoords(
  square: string,
  flipped: boolean
): { x: number; y: number } | null {
  if (!square || square.length < 2) return null;
  const fileIdx = FILES.indexOf(square[0]);
  const rank = Number(square[1]);
  if (fileIdx === -1 || Number.isNaN(rank) || rank < 1 || rank > 8) return null;

  const row = 8 - rank;
  const col = fileIdx;

  const displayCol = flipped ? 7 - col : col;
  const displayRow = flipped ? 7 - row : row;

  return {
    x: displayCol * 100 + 50,
    y: displayRow * 100 + 50,
  };
}

function squareName(rowIndex: number, colIndex: number): string {
  return `${FILES[colIndex]}${8 - rowIndex}`;
}

export default function ChessBoard({
  fen,
  flipped = false,
  lastMoveUci = null,
  bestMoveUci = null,
  showBestArrow = true,
}: ChessBoardProps) {
  const board = parseFen(fen);

  if (board.length !== 8 || board.some((row) => row.length !== 8)) {
    return <p style={{ color: '#fda4af' }}>Invalid chess position.</p>;
  }

  const lastFrom = lastMoveUci ? lastMoveUci.slice(0, 2) : null;
  const lastTo = lastMoveUci ? lastMoveUci.slice(2, 4) : null;

  const bestFromCoords =
    showBestArrow && bestMoveUci && bestMoveUci !== lastMoveUci
      ? uciSquareToCoords(bestMoveUci.slice(0, 2), flipped)
      : null;
  const bestToCoords =
    showBestArrow && bestMoveUci && bestMoveUci !== lastMoveUci
      ? uciSquareToCoords(bestMoveUci.slice(2, 4), flipped)
      : null;

  const rowIndices = flipped ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];
  const colIndices = flipped ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        maxWidth: '540px',
        aspectRatio: '1',
        borderRadius: '14px',
        overflow: 'hidden',
        border: '2px solid rgba(148, 163, 184, 0.25)',
        boxShadow: '0 22px 48px -15px rgba(0, 0, 0, 0.75)',
      }}
    >
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(8, 1fr)',
          gridTemplateRows: 'repeat(8, 1fr)',
          width: '100%',
          height: '100%',
        }}
      >
        {rowIndices.flatMap((rowIdx, displayRowIdx) =>
          colIndices.map((colIdx, displayColIdx) => {
            const piece = board[rowIdx][colIdx];
            const isLight = (rowIdx + colIdx) % 2 === 0;
            const sq = squareName(rowIdx, colIdx);
            const isLastMoveSquare = sq === lastFrom || sq === lastTo;

            let bgColor = isLight ? '#ebdcc4' : '#769656';
            if (isLastMoveSquare) {
              bgColor = isLight ? '#f6f682' : '#baca2b';
            }

            const showRank = displayColIdx === 0;
            const showFile = displayRowIdx === 7;
            const labelColor = isLight ? '#556b3d' : '#ebdcc4';

            return (
              <div
                key={sq}
                style={{
                  position: 'relative',
                  backgroundColor: bgColor,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'background-color 0.16s ease',
                }}
              >
                {showRank && (
                  <span
                    style={{
                      position: 'absolute',
                      top: '3px',
                      left: '4px',
                      fontSize: '10px',
                      fontWeight: 700,
                      fontFamily: 'var(--font-mono)',
                      color: labelColor,
                      lineHeight: 1,
                      userSelect: 'none',
                    }}
                  >
                    {8 - rowIdx}
                  </span>
                )}

                {showFile && (
                  <span
                    style={{
                      position: 'absolute',
                      bottom: '3px',
                      right: '4px',
                      fontSize: '10px',
                      fontWeight: 700,
                      fontFamily: 'var(--font-mono)',
                      color: labelColor,
                      lineHeight: 1,
                      userSelect: 'none',
                    }}
                  >
                    {FILES[colIdx]}
                  </span>
                )}

                {piece && <ChessPieceSvg piece={piece} />}
              </div>
            );
          })
        )}
      </div>

      {/* Best Move Overlay Arrow */}
      {bestFromCoords && bestToCoords && (
        <svg
          viewBox="0 0 800 800"
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            pointerEvents: 'none',
          }}
        >
          <defs>
            <marker
              id="best-move-arrowhead"
              markerWidth="4.5"
              markerHeight="4.5"
              refX="2.5"
              refY="2.25"
              orient="auto"
            >
              <polygon points="0 0, 4.5 2.25, 0 4.5" fill="rgba(16, 185, 129, 0.9)" />
            </marker>
          </defs>
          <line
            x1={bestFromCoords.x}
            y1={bestFromCoords.y}
            x2={bestToCoords.x}
            y2={bestToCoords.y}
            stroke="rgba(16, 185, 129, 0.85)"
            strokeWidth="16"
            strokeLinecap="round"
            markerEnd="url(#best-move-arrowhead)"
          />
        </svg>
      )}
    </div>
  );
}
