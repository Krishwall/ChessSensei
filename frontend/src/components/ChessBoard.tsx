
interface ChessBoardProps {
  fen: string;
}

const pieces: Record<string, string> = {
  K: '♔', Q: '♕', R: '♖', B: '♗', N: '♘', P: '♙',
  k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟',
};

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

export default function ChessBoard({ fen }: ChessBoardProps) {
  const board = parseFen(fen);

  if (
    board.length !== 8 ||
    board.some((row) => row.length !== 8)
  ) {
    return <p>Invalid chess position.</p>;
  }

  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(8, 1fr)',
        width: '100%',
        maxWidth: '560px',
        aspectRatio: '1',
        border: '2px solid #333',
      }}
    >
      {board.flatMap((row, rowIndex) =>
        row.map((piece, colIndex) => {
          const isLight = (rowIndex + colIndex) % 2 === 0;

          return (
            <div
              key={`${rowIndex}-${colIndex}`}
              style={{
                backgroundColor: isLight ? '#f0d9b5' : '#b58863',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 'clamp(22px, 6vw, 48px)',
                aspectRatio: '1',
                color: piece === piece.toUpperCase()
                  ? '#fffdf4'
                  : '#171717',
                textShadow: piece === piece.toUpperCase()
                  ? '1px 1px 2px #333'
                  : 'none',
              }}
            >
              {pieces[piece] ?? ''}
            </div>
          );
        })
      )}
    </div>
  );
}
