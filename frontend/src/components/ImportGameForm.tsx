import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Globe,
  FileText,
  Sparkles,
  Loader2,
  ArrowRight,
  CheckCircle2,
  Cpu,
} from 'lucide-react';
import {
  importChessComGame,
  importPgnGame,
  type GameImportResponse,
} from '../services/gameService';

interface Props {
  onImported: () => void;
}

export default function ImportGameForm({ onImported }: Props) {
  const [mode, setMode] = useState<'chesscom' | 'pgn'>('chesscom');
  const [gameUrl, setGameUrl] = useState('');
  const [username, setUsername] = useState('');
  const [pgnText, setPgnText] = useState('');
  const [depth, setDepth] = useState(12);
  const [includeAi, setIncludeAi] = useState(true);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<GameImportResponse | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const data =
        mode === 'chesscom'
          ? await importChessComGame({
              game_url: gameUrl,
              username,
              depth,
              include_ai_coaching: includeAi,
            })
          : await importPgnGame({
              pgn: pgnText,
              depth,
              include_ai_coaching: includeAi,
            });

      setResult(data);
      onImported();
      if (mode === 'chesscom') setGameUrl('');
      else setPgnText('');
    } catch (err: unknown) {
      if (typeof err === 'object' && err !== null && 'response' in err) {
        const response = (
          err as {
            response?: {
              data?: { detail?: string };
            };
          }
        ).response;

        setError(response?.data?.detail ?? 'Game import failed.');
      } else {
        setError('Unable to reach the ChessSensei backend.');
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <section
      className="glass-panel"
      style={{
        padding: '24px',
        display: 'flex',
        flexDirection: 'column',
        gap: '18px',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px',
          flexWrap: 'wrap',
        }}
      >
        <div>
          <h2 style={{ fontSize: '20px' }}>Analyze a New Game</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px', marginTop: '3px' }}>
            Run Stockfish move evaluation + concise Coach review on every move.
          </p>
        </div>

        {/* Mode Switcher */}
        <div
          style={{
            display: 'inline-flex',
            padding: '4px',
            borderRadius: '11px',
            background: 'rgba(11, 14, 20, 0.8)',
            border: '1px solid var(--border-subtle)',
            gap: '4px',
          }}
        >
          <button
            type="button"
            onClick={() => {
              setMode('chesscom');
              setError('');
            }}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '7px 12px',
              borderRadius: '8px',
              border: 'none',
              fontSize: '13px',
              fontWeight: 600,
              background:
                mode === 'chesscom' ? 'rgba(16, 185, 129, 0.16)' : 'transparent',
              color: mode === 'chesscom' ? '#34d399' : 'var(--text-secondary)',
            }}
          >
            <Globe size={14} />
            Chess.com URL
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('pgn');
              setError('');
            }}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '7px 12px',
              borderRadius: '8px',
              border: 'none',
              fontSize: '13px',
              fontWeight: 600,
              background:
                mode === 'pgn' ? 'rgba(16, 185, 129, 0.16)' : 'transparent',
              color: mode === 'pgn' ? '#34d399' : 'var(--text-secondary)',
            }}
          >
            <FileText size={14} />
            Paste PGN
          </button>
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}
      >
        {mode === 'chesscom' ? (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: '12px',
            }}
          >
            <div>
              <label
                htmlFor="game-url"
                style={{
                  display: 'block',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  color: 'var(--text-secondary)',
                  marginBottom: '6px',
                }}
              >
                Chess.com Game URL
              </label>
              <input
                id="game-url"
                className="input-field"
                type="url"
                value={gameUrl}
                onChange={(e) => setGameUrl(e.target.value)}
                placeholder="https://www.chess.com/game/live/123456789"
                required
                disabled={loading}
              />
            </div>

            <div>
              <label
                htmlFor="username"
                style={{
                  display: 'block',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  color: 'var(--text-secondary)',
                  marginBottom: '6px',
                }}
              >
                Chess.com Username
              </label>
              <input
                id="username"
                className="input-field"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. hikaru"
                required
                disabled={loading}
              />
            </div>
          </div>
        ) : (
          <div>
            <label
              htmlFor="pgn-input"
              style={{
                display: 'block',
                fontSize: '12.5px',
                fontWeight: 600,
                color: 'var(--text-secondary)',
                marginBottom: '6px',
              }}
            >
              PGN Moves & Headers
            </label>
            <textarea
              id="pgn-input"
              className="input-field"
              rows={4}
              value={pgnText}
              onChange={(e) => setPgnText(e.target.value)}
              placeholder={'[White "Player1"]\n[Black "Player2"]\n\n1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 ...'}
              required
              disabled={loading}
              style={{
                fontFamily: 'var(--font-mono)',
                fontSize: '12.5px',
                resize: 'vertical',
              }}
            />
          </div>
        )}

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '14px',
            flexWrap: 'wrap',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Cpu size={15} color="#9aa6bc" />
              <label
                htmlFor="depth"
                style={{ fontSize: '13px', color: 'var(--text-secondary)', fontWeight: 600 }}
              >
                Stockfish Depth
              </label>
              <select
                id="depth"
                className="input-field"
                value={depth}
                onChange={(e) => setDepth(Number(e.target.value))}
                disabled={loading}
                style={{ width: 'auto', padding: '7px 12px', fontSize: '13px' }}
              >
                <option value={10}>10 (Fast)</option>
                <option value={12}>12 (Balanced)</option>
                <option value={15}>15 (Detailed)</option>
                <option value={18}>18 (Deep)</option>
              </select>
            </div>

            <label
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '13px',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
                userSelect: 'none',
              }}
            >
              <input
                type="checkbox"
                checked={includeAi}
                onChange={(e) => setIncludeAi(e.target.checked)}
                disabled={loading}
                style={{ accentColor: '#10b981', width: '15px', height: '15px' }}
              />
              <Sparkles size={14} color="#34d399" />
              <span>Ask coach for review on every move</span>
            </label>
          </div>

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? (
              <>
                <Loader2 size={16} className="animate-spin" />
                Analyzing moves...
              </>
            ) : (
              <>
                Import & Analyze
                <ArrowRight size={15} />
              </>
            )}
          </button>
        </div>

        {error && (
          <div
            role="alert"
            style={{
              padding: '10px 14px',
              borderRadius: '10px',
              background: 'rgba(244, 63, 94, 0.14)',
              border: '1px solid rgba(244, 63, 94, 0.35)',
              color: '#fda4af',
              fontSize: '13px',
            }}
          >
            {error}
          </div>
        )}

        {result && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '12px',
              flexWrap: 'wrap',
              padding: '12px 14px',
              borderRadius: '12px',
              background: 'rgba(16, 185, 129, 0.12)',
              border: '1px solid rgba(16, 185, 129, 0.35)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <CheckCircle2 size={18} color="#34d399" />
              <div>
                <p style={{ fontSize: '13.5px', fontWeight: 600, color: '#6ee7b7' }}>
                  {result.status === 'already_imported'
                    ? 'Game already in your library!'
                    : 'Game analyzed & ready for review!'}
                </p>
                <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  Source: {result.source} • Status:{' '}
                  {result.persistence_status ?? result.status ?? 'completed'}
                </p>
              </div>
            </div>

            {result.database_game_id && (
              <Link
                to={`/games/${result.database_game_id}`}
                className="btn-primary"
                style={{ padding: '8px 14px', fontSize: '13px' }}
              >
                Open Review
                <ArrowRight size={14} />
              </Link>
            )}
          </div>
        )}
      </form>
    </section>
  );
}
