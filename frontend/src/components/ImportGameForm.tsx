
import { useState, type FormEvent } from 'react';
import {
  importChessComGame,
  type GameImportResponse,
} from '../services/gameService';

interface Props {
  onImported: () => void;
}

export default function ImportGameForm({ onImported }: Props) {
  const [gameUrl, setGameUrl] = useState('');
  const [username, setUsername] = useState('');
  const [depth, setDepth] = useState(12);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<GameImportResponse | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const data = await importChessComGame({
        game_url: gameUrl,
        username,
        depth,
      });

      setResult(data);
      onImported();
      setGameUrl('');
    } catch (err: unknown) {
      if (
        typeof err === 'object' &&
        err !== null &&
        'response' in err
      ) {
        const response = (
          err as {
            response?: {
              data?: { detail?: string };
            };
          }
        ).response;

        setError(
          response?.data?.detail ?? 'Game import failed.'
        );
      } else {
        setError('Unable to reach the ChessSensei backend.');
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <h2>Import Chess.com Game</h2>

      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="game-url">Game URL</label>
          <input
            id="game-url"
            type="url"
            value={gameUrl}
            onChange={(e) => setGameUrl(e.target.value)}
            placeholder="https://www.chess.com/game/live/..."
            required
            disabled={loading}
          />
        </div>

        <div>
          <label htmlFor="username">Chess.com Username</label>
          <input
            id="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Enter your Chess.com username"
            required
            disabled={loading}
          />
        </div>

        <div>
          <label htmlFor="depth">Stockfish Analysis Depth</label>
          <select
            id="depth"
            value={depth}
            onChange={(e) => setDepth(Number(e.target.value))}
            disabled={loading}
          >
            <option value={10}>10 (Fast)</option>
            <option value={12}>12 (Balanced)</option>
            <option value={15}>15 (Detailed)</option>
            <option value={18}>18 (Slow)</option>
          </select>
        </div>

        {error && <p role="alert">{error}</p>}

        {result && (
          <div>
            <p>
              {result.status === 'already_imported'
                ? 'This game was already imported.'
                : 'Game analyzed and saved successfully!'}
            </p>
            <p>Game ID: {result.game_id}</p>
            <p>Database ID: {result.database_game_id}</p>
            <p>
              Status: {result.persistence_status ?? result.status ?? 'Completed'}
            </p>
          </div>
        )}

        <button type="submit" disabled={loading}>
          {loading ? 'Analyzing game...' : 'Import and Analyze'}
        </button>
      </form>
    </section>
  );
}
