import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Calendar,
  Search,
  Sparkles,
  Trash2,
  Trophy,
  Swords,
  Loader2,
} from 'lucide-react';
import {
  deleteGameById,
  getBackendHealth,
  getMyGames,
} from '../services/gameService';
import type { Game } from '../types/game';
import ImportGameForm from '../components/ImportGameForm';
import Navbar from '../components/Navbar';
import PlayerInsightsPanel from '../components/PlayerInsightsPanel';

function ResultBadge({ result }: { result: string | null }) {
  const label = result || '*';
  const isDraw = label === '1/2-1/2';
  const isWhiteWin = label === '1-0';

  return (
    <span
      style={{
        padding: '4px 10px',
        borderRadius: '999px',
        fontSize: '12px',
        fontWeight: 700,
        fontFamily: 'var(--font-mono)',
        background: isDraw
          ? 'rgba(148, 163, 184, 0.16)'
          : isWhiteWin
          ? 'rgba(248, 250, 252, 0.14)'
          : 'rgba(16, 185, 129, 0.14)',
        color: isDraw
          ? '#cbd5e1'
          : isWhiteWin
          ? '#f8fafc'
          : '#34d399',
        border: '1px solid var(--border-subtle)',
      }}
    >
      {label}
    </span>
  );
}

export default function Dashboard() {
  const [games, setGames] = useState<Game[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [geminiConfigured, setGeminiConfigured] = useState<boolean | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const loadDashboard = async () => {
    try {
      const [gamesData, health] = await Promise.all([
        getMyGames(),
        getBackendHealth().catch(() => null),
      ]);
      setGames(gamesData);
      if (health && typeof health.gemini_configured === 'boolean') {
        setGeminiConfigured(health.gemini_configured);
      }
      setError('');
    } catch (err) {
      console.error(err);
      setError('Unable to load your games. Please make sure the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    async function init() {
      try {
        const [gamesData, health] = await Promise.all([
          getMyGames(),
          getBackendHealth().catch(() => null),
        ]);
        if (cancelled) return;
        setGames(gamesData);
        if (health && typeof health.gemini_configured === 'boolean') {
          setGeminiConfigured(health.gemini_configured);
        }
        setError('');
      } catch (err) {
        if (cancelled) return;
        console.error(err);
        setError('Unable to load your games. Please make sure the backend is running.');
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    void init();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleDelete(gameId: string) {
    setDeletingId(gameId);
    try {
      await deleteGameById(gameId);
      setGames((prev) => prev.filter((g) => g.id !== gameId));
    } catch (err) {
      console.error(err);
      setError('Failed to delete game.');
    } finally {
      setDeletingId(null);
    }
  }

  const filteredGames = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return games;
    return games.filter(
      (g) =>
        g.white_player.toLowerCase().includes(q) ||
        g.black_player.toLowerCase().includes(q) ||
        (g.opening ?? '').toLowerCase().includes(q) ||
        (g.eco ?? '').toLowerCase().includes(q)
    );
  }, [games, searchQuery]);

  const suggestedUsernames = useMemo(() => {
    const counts = new Map<string, number>();
    games
      .filter((g) => g.platform === 'chess.com')
      .forEach((g) => {
        counts.set(g.white_player, (counts.get(g.white_player) ?? 0) + 1);
        counts.set(g.black_player, (counts.get(g.black_player) ?? 0) + 1);
      });
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .map(([name]) => name);
  }, [games]);

  const totalMovesReviewed = useMemo(
    () => games.reduce((sum, g) => sum + (g.total_moves || 0), 0),
    [games]
  );

  return (
    <div style={{ minHeight: '100svh', display: 'flex', flexDirection: 'column' }}>
      <Navbar geminiConfigured={geminiConfigured} />

      <main
        style={{
          width: '100%',
          maxWidth: '1320px',
          margin: '0 auto',
          padding: '28px 24px 64px',
          display: 'flex',
          flexDirection: 'column',
          gap: '24px',
        }}
      >
        {/* Hero Overview Strip */}
        <section
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
            gap: '16px',
          }}
        >
          <div
            className="glass-panel"
            style={{
              padding: '20px 22px',
              background:
                'linear-gradient(135deg, rgba(16, 185, 129, 0.12), rgba(20, 26, 39, 0.85))',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '12.5px', fontWeight: 600, color: '#34d399' }}>
                CHESS STUDIO
              </span>
              <Sparkles size={16} color="#34d399" />
            </div>
            <h1 style={{ fontSize: '26px', marginTop: '6px' }}>Your Coaching Hub</h1>
            <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px', marginTop: '4px' }}>
              Every move evaluated by Stockfish with bite-sized Coach review.
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '20px 22px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '12.5px', color: 'var(--text-muted)', fontWeight: 600 }}>
                GAMES IN LIBRARY
              </span>
              <Trophy size={16} color="#fbbf24" />
            </div>
            <div style={{ fontSize: '30px', fontWeight: 700, marginTop: '6px' }}>
              {games.length}
            </div>
            <span style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
              Imported & Stockfish-analyzed
            </span>
          </div>

          <div className="glass-panel" style={{ padding: '20px 22px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '12.5px', color: 'var(--text-muted)', fontWeight: 600 }}>
                TOTAL PLIES REVIEWED
              </span>
              <Swords size={16} color="#38bdf8" />
            </div>
            <div style={{ fontSize: '30px', fontWeight: 700, marginTop: '6px' }}>
              {totalMovesReviewed}
            </div>
            <span style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
              Ready to ask Coach for review
            </span>
          </div>
        </section>

        {/* Import Studio */}
        <ImportGameForm onImported={loadDashboard} />

        {/* Player Performance Insights */}
        <PlayerInsightsPanel suggestedUsernames={suggestedUsernames} />

        {/* Game Library */}
        <section style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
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
              <h2 style={{ fontSize: '22px' }}>Your Chess Library</h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px' }}>
                Select any game to step through moves and ask Coach for review.
              </p>
            </div>

            <div style={{ position: 'relative', minWidth: '240px' }}>
              <Search
                size={15}
                style={{
                  position: 'absolute',
                  left: '12px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  color: 'var(--text-muted)',
                }}
              />
              <input
                className="input-field"
                style={{ paddingLeft: '36px', paddingBlock: '9px' }}
                placeholder="Filter by player or opening..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          {loading && (
            <div
              className="glass-panel"
              style={{
                padding: '36px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '10px',
                color: 'var(--text-secondary)',
              }}
            >
              <Loader2 size={18} className="animate-spin" color="#10b981" />
              Loading your games...
            </div>
          )}

          {error && (
            <div
              role="alert"
              style={{
                padding: '14px 16px',
                borderRadius: '12px',
                background: 'rgba(244, 63, 94, 0.14)',
                border: '1px solid rgba(244, 63, 94, 0.35)',
                color: '#fda4af',
              }}
            >
              {error}
            </div>
          )}

          {!loading && !error && games.length === 0 && (
            <div
              className="glass-panel"
              style={{
                padding: '44px 24px',
                textAlign: 'center',
                color: 'var(--text-secondary)',
              }}
            >
              <Swords size={32} color="#10b981" style={{ marginBottom: '12px' }} />
              <h3>No games analyzed yet</h3>
              <p style={{ fontSize: '14px', marginTop: '6px' }}>
                Paste a Chess.com game URL or PGN above to get started!
              </p>
            </div>
          )}

          {!loading && !error && filteredGames.length > 0 && (
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
                gap: '16px',
              }}
            >
              {filteredGames.map((game) => {
                const whiteCpl = game.statistics?.white?.average_centipawn_loss;
                const blackCpl = game.statistics?.black?.average_centipawn_loss;

                return (
                  <article
                    key={game.id}
                    className="glass-panel"
                    style={{
                      padding: '20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '14px',
                      transition: 'transform 0.16s ease, border-color 0.16s ease',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        justifyContent: 'space-between',
                        gap: '10px',
                      }}
                    >
                      <div>
                        <div
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '8px',
                            fontSize: '15.5px',
                            fontWeight: 700,
                            fontFamily: 'var(--font-display)',
                          }}
                        >
                          <span>{game.white_player}</span>
                          <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>vs</span>
                          <span>{game.black_player}</span>
                        </div>
                        <div
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            marginTop: '6px',
                            fontSize: '12.5px',
                            color: 'var(--text-secondary)',
                          }}
                        >
                          <BookOpen size={13} color="#fbbf24" />
                          <span>{game.opening ?? 'Unknown Opening'}</span>
                          {game.eco && (
                            <span
                              style={{
                                fontFamily: 'var(--font-mono)',
                                fontSize: '11px',
                                padding: '1px 6px',
                                borderRadius: '6px',
                                background: 'rgba(255,255,255,0.06)',
                              }}
                            >
                              {game.eco}
                            </span>
                          )}
                        </div>
                      </div>

                      <ResultBadge result={game.result} />
                    </div>

                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '8px',
                        padding: '10px 12px',
                        borderRadius: '10px',
                        background: 'rgba(11, 14, 20, 0.55)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '12px',
                        color: 'var(--text-secondary)',
                      }}
                    >
                      <span>{game.total_moves} plies</span>
                      {whiteCpl !== undefined && whiteCpl !== null && (
                        <span style={{ fontFamily: 'var(--font-mono)' }}>
                          W {whiteCpl} / B {blackCpl ?? '—'} CPL
                        </span>
                      )}
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                        <Calendar size={12} />
                        {new Date(game.created_at).toLocaleDateString()}
                      </span>
                    </div>

                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '10px',
                        marginTop: 'auto',
                      }}
                    >
                      <button
                        type="button"
                        onClick={() => handleDelete(game.id)}
                        disabled={deletingId === game.id}
                        className="btn-secondary"
                        style={{
                          padding: '8px 10px',
                          color: '#fda4af',
                          borderColor: 'rgba(244, 63, 94, 0.25)',
                        }}
                        title="Delete game"
                      >
                        {deletingId === game.id ? (
                          <Loader2 size={14} className="animate-spin" />
                        ) : (
                          <Trash2 size={14} />
                        )}
                      </button>

                      <Link
                        to={`/games/${game.id}`}
                        className="btn-primary"
                        style={{ flex: 1, padding: '9px 14px', fontSize: '13.5px' }}
                      >
                        Ask Coach for Review
                        <ArrowRight size={15} />
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
