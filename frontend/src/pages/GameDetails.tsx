import EvaluationBar from '../components/EvaluationBar';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  getGameById,
  type GameDetails as GameDetailsType,
} from '../services/gameService';
import ChessBoard from '../components/ChessBoard';

function getClassificationColor(classification: string) {
  const value = classification.toLowerCase();

  if (value.includes('brilliant')) return '#0d9488';
  if (value.includes('great')) return '#2563eb';
  if (value.includes('best')) return '#16a34a';
  if (value.includes('excellent')) return '#16a34a';
  if (value.includes('good')) return '#65a30d';
  if (value.includes('inaccuracy')) return '#ca8a04';
  if (value.includes('mistake')) return '#ea580c';
  if (value.includes('blunder')) return '#dc2626';

  return '#64748b';
}
export default function GameDetails() {
  const { gameId } = useParams<{ gameId: string }>();

  const [game, setGame] = useState<GameDetailsType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedMove, setSelectedMove] = useState(-1);
  useEffect(() => {
    if (!gameId) {
      setError('Invalid game ID.');
      setLoading(false);
      return;
    }

    async function loadGame() {
      try {
        const data = await getGameById(gameId!);
        setGame(data);
      } catch (err) {
        console.error(err);
        setError('Unable to load this game analysis.');
      } finally {
        setLoading(false);
      }
    }

    loadGame();
  }, [gameId]);

  if (loading) return <p>Loading game analysis...</p>;
  if (error) return <p role="alert">{error}</p>;
  if (!game) return <p>Game not found.</p>;

  const currentFen =
  selectedMove === -1
    ? game.move_analyses[0]?.fen_before
    : game.move_analyses[selectedMove]?.fen_after;
  const currentEvaluation =
  selectedMove === -1
    ? null
    : game.move_analyses[selectedMove]?.evaluation ?? null;
  return (
    <main>
      <Link to="/dashboard">← Back to library</Link>

      <h1>
        {game.white_player} vs {game.black_player}
      </h1>

      <p>Result: {game.result}</p>
      <section>
        <h2>Board Analysis</h2>
        <EvaluationBar evaluation={currentEvaluation} />
        {currentFen ? (
          <ChessBoard fen={currentFen} />
        ) : (
          <p>No board position available.</p>
        )}
        

        <p>
          {selectedMove === -1
            ? 'Starting Position'
            : `After ply ${selectedMove + 1}`}
        </p>
      </section>
      <div>
        <button
          onClick={() =>
            setSelectedMove((current) => Math.max(-1, current - 1))
          }
          disabled={selectedMove === -1}
        >
          ← Previous
        </button>

        <button
          onClick={() =>
            setSelectedMove((current) =>
              Math.min(game.move_analyses.length - 1, current + 1)
            )
          }
          disabled={selectedMove >= game.move_analyses.length - 1}
        >
          Next →
        </button>
      </div>


      <section>
        <h2>Move Explorer</h2>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '70px 1fr 1fr',
            gap: '8px',
            fontWeight: 'bold',
            padding: '10px',
            borderBottom: '2px solid #888',
          }}
        >
          <span>#</span>
          <span>White</span>
          <span>Black</span>
        </div>

        {Array.from(
          { length: Math.ceil(game.move_analyses.length / 2) },
          (_, index) => {
            const whiteMove = game.move_analyses[index * 2];
            const blackMove = game.move_analyses[index * 2 + 1];

            return (
              <div
                key={whiteMove.id}
                style={{
                  display: 'grid',
                  gridTemplateColumns: '70px 1fr 1fr',
                  gap: '8px',
                  padding: '10px',
                  alignItems: 'center',
                  background: index % 2 === 0
                    ? '#88888812'
                    : 'transparent',
                }}
              >
                <span>{index + 1}.</span>

                {[whiteMove, blackMove].map((move, column) => (
                  <button
                    key={move?.id ?? column}
                    disabled={!move}
                    onClick={() => {
                      if (move) {
                        setSelectedMove(
                          game.move_analyses.indexOf(move)
                        );
                      }
                    }}
                    style={{
                      padding: '8px',
                      borderRadius: '6px',
                      border: selectedMove === game.move_analyses.indexOf(move)
                        ? '2px solid #2563eb'
                        : '1px solid #ccc',
                      background: selectedMove === game.move_analyses.indexOf(move)
                        ? '#dbeafe'
                        : 'transparent',
                      textAlign: 'left',
                      cursor: 'pointer',
                    }}
                  >
                    {move && (
                      <>
                        <strong>{move.played_move}</strong>
                        <div
                          style={{
                            color: getClassificationColor(move.classification),
                            fontSize: '12px',
                            marginTop: '4px',
                          }}
                        >
                          {move.classification}
                        </div>
                      </>
                    )}
                  </button>
                ))}
              </div>
            );
          }
        )}
      </section>

      <p>Opening: {game.opening ?? 'Unknown'}</p>
      <p>Opening ECO: {game.eco ?? 'Unknown'}</p>
      <p>Platform: {game.platform}</p>
      <p>Total plies: {game.total_moves}</p>

      <hr />

      <h2>Move-by-Move Analysis</h2>

      {game.move_analyses.length === 0 ? (
        <p>No move analysis records found.</p>
      ) : (
        <div>
          {game.move_analyses.map((move) => (
            <article key={move.id}>
              <h3>
                Move {move.move_number}
                {move.color === 'white' ? ' White' : ' Black'}
              </h3>

              <p>Played: {move.played_move}</p>
              <p>Best move: {move.best_move ?? 'Unavailable'}</p>
              <p>Classification: {move.classification}</p>
              <p>Centipawn loss: {move.cpl ?? 'N/A'}</p>
              <p>Phase: {move.phase ?? 'Unknown'}</p>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
