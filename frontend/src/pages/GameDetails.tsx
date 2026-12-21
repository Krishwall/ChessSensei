import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowUpDown,
  BookOpen,
  ChevronFirst,
  ChevronLast,
  ChevronLeft,
  ChevronRight,
  Eye,
  Filter,
  Loader2,
  Pause,
  Play,
  RefreshCw,
  Sparkles,
  Target,
} from 'lucide-react';
import {
  coachAllGameMoves,
  explainMove,
  getGameById,
} from '../services/gameService';
import type { GameDetails as GameDetailsType, MoveAnalysis } from '../types/game';
import ChessBoard from '../components/ChessBoard';
import EvaluationBar from '../components/EvaluationBar';
import EvalChart from '../components/EvalChart';
import Navbar from '../components/Navbar';
import { detectOpeningAtPly } from '../utils/openingDetector';

const STARTING_FEN =
  'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

interface ClassificationTheme {
  label: string;
  color: string;
  bg: string;
  border: string;
  symbol: string;
}

function getClassificationTheme(classification: string): ClassificationTheme {
  const value = (classification || '').toLowerCase();

  if (value === 'book') {
    return {
      label: 'Book',
      color: '#fbbf24',
      bg: 'rgba(245, 158, 11, 0.16)',
      border: 'rgba(251, 191, 36, 0.4)',
      symbol: '📖',
    };
  }
  if (value.includes('brilliant')) {
    return {
      label: 'Brilliant',
      color: '#00e676',
      bg: 'rgba(0, 230, 118, 0.16)',
      border: 'rgba(0, 230, 118, 0.45)',
      symbol: '!!',
    };
  }
  if (value.includes('great')) {
    return {
      label: 'Great',
      color: '#3b82f6',
      bg: 'rgba(59, 130, 246, 0.18)',
      border: 'rgba(59, 130, 246, 0.45)',
      symbol: '!',
    };
  }
  if (value === 'best') {
    return {
      label: 'Best',
      color: '#34d399',
      bg: 'rgba(16, 185, 129, 0.16)',
      border: 'rgba(52, 211, 153, 0.35)',
      symbol: '★',
    };
  }
  if (value === 'excellent') {
    return {
      label: 'Excellent',
      color: '#4ade80',
      bg: 'rgba(34, 197, 94, 0.14)',
      border: 'rgba(74, 222, 128, 0.32)',
      symbol: '✓',
    };
  }
  if (value === 'good') {
    return {
      label: 'Good',
      color: '#a3e635',
      bg: 'rgba(132, 204, 22, 0.12)',
      border: 'rgba(163, 230, 53, 0.28)',
      symbol: '•',
    };
  }
  if (value === 'inaccuracy') {
    return {
      label: 'Inaccuracy',
      color: '#facc15',
      bg: 'rgba(234, 179, 8, 0.15)',
      border: 'rgba(250, 204, 21, 0.35)',
      symbol: '?!',
    };
  }
  if (value === 'mistake') {
    return {
      label: 'Mistake',
      color: '#fb923c',
      bg: 'rgba(249, 115, 22, 0.16)',
      border: 'rgba(251, 146, 60, 0.38)',
      symbol: '?',
    };
  }
  if (value === 'missed_win') {
    return {
      label: 'Missed Win',
      color: '#f472b6',
      bg: 'rgba(236, 72, 153, 0.16)',
      border: 'rgba(244, 114, 182, 0.38)',
      symbol: '??',
    };
  }
  if (value === 'blunder') {
    return {
      label: 'Blunder',
      color: '#fb7185',
      bg: 'rgba(244, 63, 94, 0.18)',
      border: 'rgba(251, 113, 133, 0.42)',
      symbol: '??',
    };
  }

  return {
    label: classification || 'Move',
    color: '#94a3b8',
    bg: 'rgba(148, 163, 184, 0.12)',
    border: 'rgba(148, 163, 184, 0.25)',
    symbol: '',
  };
}

function isErrorClassification(cls: string): boolean {
  const c = cls.toLowerCase();
  return c === 'inaccuracy' || c === 'mistake' || c === 'blunder' || c === 'missed_win';
}

export default function GameDetails() {
  const { gameId } = useParams<{ gameId: string }>();

  const [game, setGame] = useState<GameDetailsType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedMove, setSelectedMove] = useState(-1);
  const [flipped, setFlipped] = useState(false);
  const [showBestArrow, setShowBestArrow] = useState(true);
  const [previewBefore, setPreviewBefore] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [errorsOnly, setErrorsOnly] = useState(false);

  const [batchCoaching, setBatchCoaching] = useState(false);
  const [loadingMovePly, setLoadingMovePly] = useState<number | null>(null);
  const [aiConfigured, setAiConfigured] = useState<boolean>(true);

  const activeMoveBtnRef = useRef<HTMLButtonElement | null>(null);
  const batchStartedRef = useRef<string | null>(null);

  const selectMoveIndex = useCallback((nextIndex: number) => {
    setPreviewBefore(false);
    setSelectedMove(nextIndex);
  }, []);

  useEffect(() => {
    if (!gameId) {
      return;
    }

    let cancelled = false;
    batchStartedRef.current = null;

    async function loadGame() {
      try {
        const data = await getGameById(gameId!);
        if (cancelled) return;
        setGame(data);
        setSelectedMove(-1);
        setPreviewBefore(false);
        setLoading(false);
        if (typeof data.ai_configured === 'boolean') {
          setAiConfigured(data.ai_configured);
        }

        const hasUncoached = data.move_analyses.some((m) => !m.coach_feedback);
        if (hasUncoached && batchStartedRef.current !== data.id) {
          batchStartedRef.current = data.id;
          setBatchCoaching(true);
          try {
            const res = await coachAllGameMoves(data.id);
            if (cancelled) return;
            setAiConfigured(res.ai_configured);
            const feedbackMap = new Map(
              res.moves.map((m) => [m.ply, m.coach_feedback])
            );
            setGame((prev) => {
              if (!prev) return prev;
              return {
                ...prev,
                move_analyses: prev.move_analyses.map((move) => ({
                  ...move,
                  coach_feedback:
                    feedbackMap.get(move.ply) ?? move.coach_feedback,
                })),
              };
            });
          } catch (coachErr) {
            console.error('Batch coaching failed:', coachErr);
          } finally {
            if (!cancelled) setBatchCoaching(false);
          }
        }
      } catch (err) {
        console.error(err);
        if (!cancelled) {
          setError('Unable to load this game analysis.');
          setLoading(false);
        }
      }
    }

    void loadGame();
    return () => {
      cancelled = true;
    };
  }, [gameId]);

  const activeMove: MoveAnalysis | null =
    game && selectedMove >= 0 ? game.move_analyses[selectedMove] ?? null : null;

  // Fetch single-move coaching on demand if user jumps to an uncoached move before batch completes
  const requestMoveExplanation = useCallback(
    async (ply: number, force = false) => {
      if (!gameId) return;
      setLoadingMovePly(ply);
      try {
        const res = await explainMove(gameId, ply, force);
        setAiConfigured(res.ai_configured);
        setGame((prev) => {
          if (!prev) return prev;
          return {
            ...prev,
            move_analyses: prev.move_analyses.map((m) =>
              m.ply === ply ? { ...m, coach_feedback: res.coach_feedback } : m
            ),
          };
        });
      } catch (err) {
        console.error('Explain move failed:', err);
      } finally {
        setLoadingMovePly((curr) => (curr === ply ? null : curr));
      }
    },
    [gameId]
  );

  useEffect(() => {
    if (!activeMove || !gameId) return;
    if (
      !activeMove.coach_feedback &&
      !batchCoaching &&
      loadingMovePly !== activeMove.ply
    ) {
      let cancelled = false;
      void Promise.resolve().then(() => {
        if (!cancelled) {
          void requestMoveExplanation(activeMove.ply, false);
        }
      });
      return () => {
        cancelled = true;
      };
    }
  }, [activeMove, gameId, batchCoaching, loadingMovePly, requestMoveExplanation]);

  // Scroll active move into view
  useEffect(() => {
    activeMoveBtnRef.current?.scrollIntoView({
      block: 'nearest',
      behavior: 'smooth',
    });
  }, [selectedMove]);

  // Auto-play timer
  useEffect(() => {
    if (!isPlaying || !game) return;
    const timer = window.setInterval(() => {
      setPreviewBefore(false);
      setSelectedMove((curr) => {
        if (curr >= game.move_analyses.length - 1) {
          setIsPlaying(false);
          return curr;
        }
        return curr + 1;
      });
    }, 1400);

    return () => window.clearInterval(timer);
  }, [isPlaying, game]);

  // Keyboard navigation
  useEffect(() => {
    if (!game) return;

    function handleKeyDown(e: KeyboardEvent) {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT')
      ) {
        return;
      }

      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setIsPlaying(false);
        setPreviewBefore(false);
        setSelectedMove((c) => Math.max(-1, c - 1));
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setIsPlaying(false);
        setPreviewBefore(false);
        setSelectedMove((c) => Math.min(game!.move_analyses.length - 1, c + 1));
      } else if (e.key === 'Home') {
        e.preventDefault();
        setIsPlaying(false);
        selectMoveIndex(-1);
      } else if (e.key === 'End') {
        e.preventDefault();
        setIsPlaying(false);
        selectMoveIndex(game!.move_analyses.length - 1);
      } else if (e.key.toLowerCase() === 'f') {
        setFlipped((f) => !f);
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [game, selectMoveIndex]);

  const movePairs = useMemo(() => {
    if (!game) return [];
    const pairs: Array<{
      moveNumber: number;
      white?: { move: MoveAnalysis; idx: number };
      black?: { move: MoveAnalysis; idx: number };
    }> = [];

    for (let i = 0; i < game.move_analyses.length; i += 2) {
      const whiteMove = game.move_analyses[i];
      const blackMove = game.move_analyses[i + 1];

      if (errorsOnly) {
        const wErr = whiteMove && isErrorClassification(whiteMove.classification);
        const bErr = blackMove && isErrorClassification(blackMove.classification);
        if (!wErr && !bErr) continue;
      }

      pairs.push({
        moveNumber: whiteMove?.move_number ?? Math.floor(i / 2) + 1,
        white: whiteMove ? { move: whiteMove, idx: i } : undefined,
        black: blackMove ? { move: blackMove, idx: i + 1 } : undefined,
      });
    }
    return pairs;
  }, [game, errorsOnly]);

  const coachedCount = useMemo(() => {
    if (!game) return 0;
    return game.move_analyses.filter((m) => Boolean(m.coach_feedback)).length;
  }, [game]);

  const gameOpening = useMemo(() => {
    if (!game) return null;
    return detectOpeningAtPly(game.move_analyses.map((m) => m.played_move));
  }, [game]);

  const liveOpening = useMemo(() => {
    if (!game || selectedMove < 0) return null;
    const movesUpToPly = game.move_analyses
      .slice(0, selectedMove + 1)
      .map((m) => m.played_move);
    return detectOpeningAtPly(movesUpToPly);
  }, [game, selectedMove]);

  if (!gameId) {
    return (
      <div style={{ minHeight: '100svh', display: 'flex', flexDirection: 'column' }}>
        <Navbar />
        <main style={{ maxWidth: '800px', margin: '48px auto', padding: '0 24px' }}>
          <div className="glass-panel" style={{ padding: '28px', textAlign: 'center' }}>
            <p role="alert" style={{ color: '#fda4af', marginBottom: '16px' }}>
              Invalid game ID.
            </p>
            <Link to="/dashboard" className="btn-secondary">
              <ArrowLeft size={15} />
              Back to Library
            </Link>
          </div>
        </main>
      </div>
    );
  }

  if (loading) {
    return (
      <div style={{ minHeight: '100svh', display: 'flex', flexDirection: 'column' }}>
        <Navbar />
        <div
          style={{
            flex: 1,
            display: 'grid',
            placeItems: 'center',
            color: 'var(--text-secondary)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Loader2 size={20} className="animate-spin" color="#10b981" />
            <span>Loading Stockfish & Coach review...</span>
          </div>
        </div>
      </div>
    );
  }

  if (error || !game) {
    return (
      <div style={{ minHeight: '100svh', display: 'flex', flexDirection: 'column' }}>
        <Navbar />
        <main style={{ maxWidth: '800px', margin: '48px auto', padding: '0 24px' }}>
          <div className="glass-panel" style={{ padding: '28px', textAlign: 'center' }}>
            <p role="alert" style={{ color: '#fda4af', marginBottom: '16px' }}>
              {error || 'Game not found.'}
            </p>
            <Link to="/dashboard" className="btn-secondary">
              <ArrowLeft size={15} />
              Back to Library
            </Link>
          </div>
        </main>
      </div>
    );
  }

  const currentFen =
    selectedMove === -1
      ? game.move_analyses[0]?.fen_before ?? STARTING_FEN
      : previewBefore
      ? activeMove?.fen_before ?? STARTING_FEN
      : activeMove?.fen_after ?? STARTING_FEN;

  const currentEvaluation =
    selectedMove === -1 ? 0 : activeMove?.evaluation ?? null;
  const currentMate = selectedMove === -1 ? null : activeMove?.mate ?? null;

  const activeTheme = activeMove
    ? getClassificationTheme(activeMove.classification)
    : null;

  const whiteStats = game.statistics?.white;
  const blackStats = game.statistics?.black;

  const topPlayer = flipped ? game.white_player : game.black_player;
  const bottomPlayer = flipped ? game.black_player : game.white_player;

  const showBetterArrow =
    showBestArrow &&
    Boolean(activeMove?.best_move_uci) &&
    activeMove?.best_move_uci !== activeMove?.played_move_uci;

  return (
    <div style={{ minHeight: '100svh', display: 'flex', flexDirection: 'column' }}>
      <Navbar geminiConfigured={aiConfigured} />

      <main
        style={{
          width: '100%',
          maxWidth: '1360px',
          margin: '0 auto',
          padding: '20px 24px 56px',
          display: 'flex',
          flexDirection: 'column',
          gap: '18px',
        }}
      >
        {/* Top Match Bar */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '16px',
            flexWrap: 'wrap',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
            <Link
              to="/dashboard"
              className="btn-secondary"
              style={{ padding: '8px 12px', fontSize: '13px' }}
            >
              <ArrowLeft size={15} />
              Library
            </Link>

            <div>
              <h1 style={{ fontSize: '22px', lineHeight: 1.2 }}>
                {game.white_player}{' '}
                <span style={{ color: 'var(--text-muted)', fontWeight: 500 }}>vs</span>{' '}
                {game.black_player}
              </h1>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  marginTop: '4px',
                  fontSize: '12.5px',
                  color: 'var(--text-secondary)',
                  flexWrap: 'wrap',
                }}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
                  <BookOpen size={13} color="#fbbf24" />
                  {gameOpening
                    ? gameOpening.variation
                      ? `${gameOpening.name} — ${gameOpening.variation}`
                      : gameOpening.name
                    : game.opening ?? 'Unknown Opening'}
                </span>
                {(gameOpening?.eco || game.eco) && (
                  <span
                    style={{
                      fontFamily: 'var(--font-mono)',
                      fontSize: '11px',
                      padding: '1px 6px',
                      borderRadius: '6px',
                      background: 'rgba(255,255,255,0.06)',
                    }}
                  >
                    {gameOpening?.eco ?? game.eco}
                  </span>
                )}
                <span>• Result: {game.result ?? '*'}</span>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 12px',
                borderRadius: '999px',
                fontSize: '12px',
                fontWeight: 600,
                background: 'rgba(16, 185, 129, 0.12)',
                border: '1px solid rgba(16, 185, 129, 0.3)',
                color: '#34d399',
              }}
            >
              {batchCoaching ? (
                <>
                  <Loader2 size={13} className="animate-spin" />
                  Coach reviewing moves...
                </>
              ) : (
                <>
                  <Sparkles size={13} />
                  {coachedCount}/{game.move_analyses.length} moves reviewed
                </>
              )}
            </span>
          </div>
        </div>

        {/* Main Studio Grid */}
        <div className="review-studio-grid">
          {/* LEFT COLUMN: Eval Bar + Board + Controls + Eval Chart */}
          <section style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {/* Live Opening & Variation Banner */}
            {liveOpening && (
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '10px',
                  flexWrap: 'wrap',
                  padding: '9px 13px',
                  borderRadius: '10px',
                  background: liveOpening.justReached
                    ? 'rgba(245, 158, 11, 0.14)'
                    : 'rgba(18, 23, 34, 0.72)',
                  border: liveOpening.justReached
                    ? '1px solid rgba(245, 158, 11, 0.45)'
                    : '1px solid var(--border-subtle)',
                  transition: 'background 0.2s ease, border-color 0.2s ease',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  <BookOpen
                    size={15}
                    color={liveOpening.justReached ? '#fbbf24' : '#34d399'}
                  />
                  {liveOpening.eco && (
                    <span
                      style={{
                        fontFamily: 'var(--font-mono)',
                        fontSize: '11.5px',
                        fontWeight: 700,
                        padding: '2px 7px',
                        borderRadius: '6px',
                        background: 'rgba(255, 255, 255, 0.08)',
                        color: 'var(--text-primary)',
                      }}
                    >
                      {liveOpening.eco}
                    </span>
                  )}
                  <span style={{ fontSize: '13.5px', fontWeight: 700 }}>
                    {liveOpening.name}
                  </span>
                  {liveOpening.variation && (
                    <span style={{ fontSize: '13px', color: '#fcd34d', fontWeight: 600 }}>
                      — {liveOpening.variation}
                    </span>
                  )}
                </div>

                {liveOpening.justReached && (
                  <span
                    style={{
                      fontSize: '11px',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      letterSpacing: '0.06em',
                      padding: '3px 8px',
                      borderRadius: '999px',
                      background: 'rgba(245, 158, 11, 0.2)',
                      color: '#fcd34d',
                      border: '1px solid rgba(245, 158, 11, 0.4)',
                    }}
                  >
                    {liveOpening.variation ? 'Variation Made' : 'Opening Made'}
                  </span>
                )}
              </div>
            )}

            {/* Top Player Strip */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '8px 14px',
                borderRadius: '10px',
                background: 'rgba(18, 23, 34, 0.72)',
                border: '1px solid var(--border-subtle)',
                fontSize: '13.5px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
                <span
                  style={{
                    width: '12px',
                    height: '12px',
                    borderRadius: '3px',
                    background: flipped ? '#f8fafc' : '#1e2433',
                    border: '1px solid var(--border-strong)',
                  }}
                />
                <span>{topPlayer}</span>
              </div>
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--text-muted)' }}>
                {flipped
                  ? whiteStats?.average_centipawn_loss !== undefined && whiteStats.average_centipawn_loss !== null
                    ? `Avg ${whiteStats.average_centipawn_loss} CPL`
                    : ''
                  : blackStats?.average_centipawn_loss !== undefined && blackStats.average_centipawn_loss !== null
                  ? `Avg ${blackStats.average_centipawn_loss} CPL`
                  : ''}
              </span>
            </div>

            {/* Eval Bar + ChessBoard Row */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: '32px 1fr',
                gap: '12px',
                alignItems: 'stretch',
              }}
            >
              <EvaluationBar
                evaluation={currentEvaluation}
                mate={currentMate}
                flipped={flipped}
              />

              <ChessBoard
                fen={currentFen}
                flipped={flipped}
                lastMoveUci={previewBefore ? null : activeMove?.played_move_uci}
                bestMoveUci={activeMove?.best_move_uci}
                showBestArrow={showBetterArrow}
              />
            </div>

            {/* Bottom Player Strip */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '8px 14px',
                borderRadius: '10px',
                background: 'rgba(18, 23, 34, 0.72)',
                border: '1px solid var(--border-subtle)',
                fontSize: '13.5px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
                <span
                  style={{
                    width: '12px',
                    height: '12px',
                    borderRadius: '3px',
                    background: flipped ? '#1e2433' : '#f8fafc',
                    border: '1px solid var(--border-strong)',
                  }}
                />
                <span>{bottomPlayer}</span>
              </div>
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--text-muted)' }}>
                {flipped
                  ? blackStats?.average_centipawn_loss !== undefined && blackStats.average_centipawn_loss !== null
                    ? `Avg ${blackStats.average_centipawn_loss} CPL`
                    : ''
                  : whiteStats?.average_centipawn_loss !== undefined && whiteStats.average_centipawn_loss !== null
                  ? `Avg ${whiteStats.average_centipawn_loss} CPL`
                  : ''}
              </span>
            </div>

            {/* Playback Controls */}
            <div
              className="glass-panel"
              style={{
                padding: '10px 12px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: '8px',
                flexWrap: 'wrap',
              }}
            >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ padding: '8px 10px' }}
                  onClick={() => {
                    setIsPlaying(false);
                    selectMoveIndex(-1);
                  }}
                  disabled={selectedMove === -1}
                  title="Starting position (Home)"
                >
                  <ChevronFirst size={16} />
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ padding: '8px 10px' }}
                  onClick={() => {
                    setIsPlaying(false);
                    setPreviewBefore(false);
                    setSelectedMove((c) => Math.max(-1, c - 1));
                  }}
                  disabled={selectedMove === -1}
                  title="Previous move (Left arrow)"
                >
                  <ChevronLeft size={16} />
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  style={{ padding: '8px 14px' }}
                  onClick={() => {
                    if (selectedMove >= game.move_analyses.length - 1) {
                      selectMoveIndex(-1);
                    }
                    setIsPlaying((p) => !p);
                  }}
                  title="Play / Pause"
                >
                  {isPlaying ? <Pause size={15} /> : <Play size={15} />}
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ padding: '8px 10px' }}
                  onClick={() => {
                    setIsPlaying(false);
                    setPreviewBefore(false);
                    setSelectedMove((c) =>
                      Math.min(game.move_analyses.length - 1, c + 1)
                    );
                  }}
                  disabled={selectedMove >= game.move_analyses.length - 1}
                  title="Next move (Right arrow)"
                >
                  <ChevronRight size={16} />
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ padding: '8px 10px' }}
                  onClick={() => {
                    setIsPlaying(false);
                    selectMoveIndex(game.move_analyses.length - 1);
                  }}
                  disabled={selectedMove >= game.move_analyses.length - 1}
                  title="Last move (End)"
                >
                  <ChevronLast size={16} />
                </button>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span
                  style={{
                    fontSize: '12px',
                    fontFamily: 'var(--font-mono)',
                    color: 'var(--text-secondary)',
                  }}
                >
                  {selectedMove === -1
                    ? 'Start'
                    : `Ply ${selectedMove + 1}/${game.move_analyses.length}`}
                </span>
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ padding: '8px 11px', fontSize: '12.5px' }}
                  onClick={() => setFlipped((f) => !f)}
                  title="Flip board (F)"
                >
                  <ArrowUpDown size={14} />
                  Flip
                </button>
              </div>
            </div>

            <EvalChart
              moves={game.move_analyses}
              selectedMoveIndex={selectedMove}
              onSelectMove={(idx) => {
                setIsPlaying(false);
                selectMoveIndex(idx);
              }}
            />
          </section>

          {/* RIGHT COLUMN: Sensei Coach Card + Stats + Move Explorer */}
          <aside style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* SENSEI MOVE COACH CARD */}
            <section
              className="glass-panel"
              style={{
                padding: '20px',
                borderColor: activeTheme
                  ? activeTheme.border
                  : 'rgba(16, 185, 129, 0.3)',
                background:
                  'linear-gradient(145deg, rgba(20, 26, 39, 0.94), rgba(13, 18, 28, 0.94))',
                display: 'flex',
                flexDirection: 'column',
                gap: '14px',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '10px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span
                    style={{
                      width: '28px',
                      height: '28px',
                      borderRadius: '8px',
                      background: 'rgba(16, 185, 129, 0.16)',
                      border: '1px solid rgba(16, 185, 129, 0.35)',
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <Sparkles size={15} color="#34d399" />
                  </span>
                  <div>
                    <h2 style={{ fontSize: '16px' }}>Sensei Coach</h2>
                    <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                      {aiConfigured
                        ? 'Ask Coach for move-by-move review'
                        : 'Engine fallback note (configure API key in backend/.env for AI Coach)'}
                    </span>
                  </div>
                </div>

                {activeMove && (
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ padding: '6px 10px', fontSize: '12px' }}
                    onClick={() => requestMoveExplanation(activeMove.ply, true)}
                    disabled={loadingMovePly === activeMove.ply}
                    title="Ask Coach to review this move again"
                  >
                    <RefreshCw
                      size={13}
                      className={
                        loadingMovePly === activeMove.ply ? 'animate-spin' : ''
                      }
                    />
                    Ask Coach
                  </button>
                )}
              </div>

              {!activeMove ? (
                <div
                  style={{
                    padding: '14px',
                    borderRadius: '12px',
                    background: 'rgba(11, 14, 20, 0.6)',
                    border: '1px solid var(--border-subtle)',
                    fontSize: '13.5px',
                    color: 'var(--text-secondary)',
                  }}
                >
                  Press{' '}
                  <strong style={{ color: 'var(--text-primary)' }}>→</strong> or
                  pick any move below to hear what went right, what went wrong,
                  and what move was stronger.
                </div>
              ) : (
                <>
                  {/* Played Move vs Best Move Pill Row */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: '10px',
                      flexWrap: 'wrap',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                      <span
                        style={{
                          fontFamily: 'var(--font-mono)',
                          fontSize: '17px',
                          fontWeight: 700,
                        }}
                      >
                        {activeMove.move_number}
                        {activeMove.color === 'white' ? '.' : '...'} {activeMove.played_move}
                      </span>

                      {activeTheme && (
                        <span
                          style={{
                            padding: '4px 10px',
                            borderRadius: '999px',
                            fontSize: '12px',
                            fontWeight: 700,
                            background: activeTheme.bg,
                            color: activeTheme.color,
                            border: `1px solid ${activeTheme.border}`,
                          }}
                        >
                          {activeTheme.label}
                          {activeTheme.symbol ? ` ${activeTheme.symbol}` : ''}
                        </span>
                      )}

                      {activeMove.centipawn_loss !== null &&
                        activeMove.centipawn_loss > 0 && (
                          <span
                            style={{
                              fontFamily: 'var(--font-mono)',
                              fontSize: '12px',
                              color: 'var(--text-muted)',
                            }}
                          >
                            -{Math.round(activeMove.centipawn_loss)} cp
                          </span>
                        )}
                    </div>

                    {activeMove.game_phase && (
                      <span
                        style={{
                          fontSize: '11.5px',
                          textTransform: 'capitalize',
                          color: 'var(--text-muted)',
                          padding: '3px 8px',
                          borderRadius: '6px',
                          background: 'rgba(255, 255, 255, 0.04)',
                        }}
                      >
                        {activeMove.game_phase}
                      </span>
                    )}
                  </div>

                  {/* Coach Feedback Bubble */}
                  <div
                    style={{
                      padding: '14px 16px',
                      borderRadius: '12px',
                      background: 'rgba(11, 14, 20, 0.72)',
                      border: `1px solid ${activeTheme?.border ?? 'var(--border-subtle)'}`,
                      fontSize: '14px',
                      lineHeight: 1.55,
                      color: 'var(--text-primary)',
                    }}
                  >
                    {loadingMovePly === activeMove.ply && !activeMove.coach_feedback ? (
                      <div
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          color: 'var(--text-secondary)',
                        }}
                      >
                        <Loader2 size={15} className="animate-spin" color="#34d399" />
                        <span>Asking Coach for review...</span>
                      </div>
                    ) : (
                      <p>
                        {activeMove.coach_feedback ??
                          'Ask Coach for review to get concise feedback on this move.'}
                      </p>
                    )}
                  </div>

                  {/* Better Alternative & Visual Helpers */}
                  {activeMove.best_move &&
                    activeMove.best_move !== activeMove.played_move && (
                      <div
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: '10px',
                          flexWrap: 'wrap',
                          padding: '10px 12px',
                          borderRadius: '10px',
                          background: 'rgba(16, 185, 129, 0.09)',
                          border: '1px solid rgba(16, 185, 129, 0.25)',
                          fontSize: '13px',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <Target size={15} color="#34d399" />
                          <span>
                            Better move:{' '}
                            <strong
                              style={{
                                fontFamily: 'var(--font-mono)',
                                color: '#34d399',
                              }}
                            >
                              {activeMove.move_number}
                              {activeMove.color === 'white' ? '.' : '...'}{' '}
                              {activeMove.best_move}
                            </strong>
                          </span>
                        </div>

                        <div style={{ display: 'flex', gap: '6px' }}>
                          <button
                            type="button"
                            onClick={() => setPreviewBefore((b) => !b)}
                            className="btn-secondary"
                            style={{ padding: '5px 9px', fontSize: '11.5px' }}
                            title="Toggle position before this move to see the best move from its starting square"
                          >
                            <Eye size={13} />
                            {previewBefore ? 'After move' : 'Before move'}
                          </button>
                          <button
                            type="button"
                            onClick={() => setShowBestArrow((s) => !s)}
                            className="btn-secondary"
                            style={{ padding: '5px 9px', fontSize: '11.5px' }}
                          >
                            {showBestArrow ? 'Hide arrow' : 'Show arrow'}
                          </button>
                        </div>
                      </div>
                    )}
                </>
              )}
            </section>

            {/* Full Move Classification Tally Counter */}
            {(whiteStats || blackStats || game.move_analyses.length > 0) && (
              <section
                className="glass-panel"
                aria-label="Move classification tally"
                style={{
                  padding: '14px 16px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px',
                }}
              >
                <span
                  style={{
                    fontSize: '11.5px',
                    fontWeight: 700,
                    textTransform: 'uppercase',
                    letterSpacing: '0.06em',
                    color: 'var(--text-muted)',
                  }}
                >
                  Move Tally
                </span>

                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '1fr 1fr',
                    gap: '10px',
                  }}
                >
                  {[
                    { label: game.white_player, color: 'white' as const, stats: whiteStats, dot: '#f8fafc' },
                    { label: game.black_player, color: 'black' as const, stats: blackStats, dot: '#334155' },
                  ].map(({ label, color, stats, dot }) => {
                    const counts: Record<string, number> = {
                      ...(stats?.classification_counts ?? {}),
                    };
                    if (!stats?.classification_counts) {
                      for (const m of game.move_analyses) {
                        if (m.color === color) {
                          const key = (m.classification || '').toLowerCase();
                          counts[key] = (counts[key] ?? 0) + 1;
                        }
                      }
                    }

                    const tallyItems = [
                      { key: 'book', label: 'Book', sym: '📖', color: '#fbbf24' },
                      { key: 'brilliant', label: 'Brilliant', sym: '!!', color: '#00e676' },
                      { key: 'great', label: 'Great', sym: '!', color: '#3b82f6' },
                      { key: 'best', label: 'Best', sym: '★', color: '#34d399' },
                      { key: 'excellent', label: 'Excellent', sym: '✓', color: '#4ade80' },
                      { key: 'good', label: 'Good', sym: '•', color: '#a3e635' },
                      { key: 'inaccuracy', label: 'Inaccuracy', sym: '?!', color: '#facc15' },
                      { key: 'mistake', label: 'Mistake', sym: '?', color: '#fb923c' },
                      { key: 'blunder', label: 'Blunder', sym: '??', color: '#fb7185' },
                    ];

                    return (
                      <div
                        key={label}
                        style={{
                          padding: '10px 12px',
                          borderRadius: '10px',
                          background: 'rgba(11, 14, 20, 0.55)',
                          border: '1px solid var(--border-subtle)',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '8px',
                        }}
                      >
                        <div
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '7px',
                            fontSize: '13px',
                            fontWeight: 700,
                          }}
                        >
                          <span
                            style={{
                              width: '10px',
                              height: '10px',
                              borderRadius: '3px',
                              background: dot,
                              border: '1px solid var(--border-strong)',
                              flexShrink: 0,
                            }}
                          />
                          <span
                            style={{
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                              whiteSpace: 'nowrap',
                            }}
                          >
                            {label}
                          </span>
                        </div>

                        <div
                          style={{
                            display: 'grid',
                            gridTemplateColumns: '1fr auto',
                            rowGap: '3px',
                            columnGap: '8px',
                            fontSize: '11.5px',
                          }}
                        >
                          {tallyItems.map((item) => (
                            <div key={item.key} style={{ display: 'contents' }}>
                              <span
                                style={{
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '5px',
                                  color: 'var(--text-secondary)',
                                }}
                              >
                                <span
                                  style={{
                                    fontFamily: 'var(--font-mono)',
                                    fontWeight: 700,
                                    color: item.color,
                                    minWidth: '18px',
                                    textAlign: 'center',
                                  }}
                                >
                                  {item.sym}
                                </span>
                                {item.label}
                              </span>
                              <span
                                style={{
                                  fontFamily: 'var(--font-mono)',
                                  fontWeight: 700,
                                  color:
                                    (counts[item.key] ?? 0) > 0
                                      ? item.color
                                      : 'var(--text-muted)',
                                }}
                              >
                                {counts[item.key] ?? 0}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>
            )}

            {/* Symbol Legend Box */}
            <section
              className="glass-panel"
              aria-label="Move classification symbol legend"
              style={{
                padding: '12px 14px',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
              }}
            >
              <span
                style={{
                  fontSize: '11.5px',
                  fontWeight: 700,
                  textTransform: 'uppercase',
                  letterSpacing: '0.06em',
                  color: 'var(--text-muted)',
                }}
              >
                Symbol Guide
              </span>
              <div
                style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: '8px',
                }}
              >
                {[
                  { sym: '📖', label: 'Book', color: '#fbbf24', bg: 'rgba(245, 158, 11, 0.14)' },
                  { sym: '!!', label: 'Brilliant', color: '#00e676', bg: 'rgba(0, 230, 118, 0.14)' },
                  { sym: '!', label: 'Great', color: '#3b82f6', bg: 'rgba(59, 130, 246, 0.15)' },
                  { sym: '★', label: 'Best', color: '#34d399', bg: 'rgba(16, 185, 129, 0.14)' },
                  { sym: '✓', label: 'Excellent', color: '#4ade80', bg: 'rgba(34, 197, 94, 0.12)' },
                  { sym: '•', label: 'Good', color: '#a3e635', bg: 'rgba(132, 204, 22, 0.12)' },
                  { sym: '?!', label: 'Inaccuracy', color: '#facc15', bg: 'rgba(234, 179, 8, 0.14)' },
                  { sym: '?', label: 'Mistake', color: '#fb923c', bg: 'rgba(249, 115, 22, 0.14)' },
                  { sym: '??', label: 'Blunder', color: '#fb7185', bg: 'rgba(244, 63, 94, 0.16)' },
                ].map((item) => (
                  <div
                    key={item.label}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      padding: '4px 9px',
                      borderRadius: '999px',
                      background: item.bg,
                      border: `1px solid ${item.color}40`,
                      fontSize: '11.5px',
                    }}
                  >
                    <span
                      style={{
                        fontFamily: 'var(--font-mono)',
                        fontWeight: 700,
                        color: item.color,
                      }}
                    >
                      {item.sym}
                    </span>
                    <span style={{ color: 'var(--text-secondary)', fontWeight: 600 }}>
                      {item.label}
                    </span>
                  </div>
                ))}
              </div>
            </section>

            {/* Move Explorer */}
            <section
              className="glass-panel"
              style={{
                padding: '16px',
                display: 'flex',
                flexDirection: 'column',
                gap: '10px',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '8px',
                }}
              >
                <h2 style={{ fontSize: '16px' }}>Move Explorer</h2>
                <button
                  type="button"
                  onClick={() => setErrorsOnly((v) => !v)}
                  className="btn-secondary"
                  style={{
                    padding: '5px 10px',
                    fontSize: '12px',
                    borderColor: errorsOnly
                      ? 'rgba(251, 146, 60, 0.45)'
                      : undefined,
                    color: errorsOnly ? '#fdba74' : undefined,
                  }}
                >
                  <Filter size={13} />
                  {errorsOnly ? 'Errors Only' : 'All Moves'}
                </button>
              </div>

              <div
                style={{
                  maxHeight: '340px',
                  overflowY: 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                  paddingRight: '4px',
                }}
              >
                {movePairs.length === 0 ? (
                  <p style={{ color: 'var(--text-muted)', fontSize: '13px', padding: '12px' }}>
                    {errorsOnly
                      ? 'No inaccuracies, mistakes, or blunders found!'
                      : 'No move records available.'}
                  </p>
                ) : (
                  movePairs.map((pair) => (
                    <div
                      key={pair.moveNumber}
                      style={{
                        display: 'grid',
                        gridTemplateColumns: '42px 1fr 1fr',
                        gap: '6px',
                        alignItems: 'center',
                      }}
                    >
                      <span
                        style={{
                          fontFamily: 'var(--font-mono)',
                          fontSize: '12px',
                          color: 'var(--text-muted)',
                          textAlign: 'right',
                          paddingRight: '6px',
                        }}
                      >
                        {pair.moveNumber}.
                      </span>

                      {[pair.white, pair.black].map((entry, colIdx) => {
                        if (!entry) {
                          return <div key={`empty-${colIdx}`} />;
                        }
                        const isSelected = selectedMove === entry.idx;
                        const theme = getClassificationTheme(
                          entry.move.classification
                        );

                        return (
                          <button
                            key={entry.move.ply}
                            ref={isSelected ? activeMoveBtnRef : undefined}
                            type="button"
                            onClick={() => {
                              setIsPlaying(false);
                              selectMoveIndex(entry.idx);
                            }}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: '6px',
                              padding: '7px 10px',
                              borderRadius: '8px',
                              border: isSelected
                                ? `1px solid ${theme.color}`
                                : '1px solid transparent',
                              background: isSelected
                                ? theme.bg
                                : 'rgba(11, 14, 20, 0.45)',
                              textAlign: 'left',
                              transition: 'background 0.14s ease, border-color 0.14s ease',
                            }}
                          >
                            <span
                              style={{
                                fontFamily: 'var(--font-mono)',
                                fontSize: '13px',
                                fontWeight: 700,
                                color: 'var(--text-primary)',
                              }}
                            >
                              {entry.move.played_move}
                            </span>

                            <span
                              style={{
                                fontSize: '11px',
                                fontWeight: 700,
                                color: theme.color,
                              }}
                            >
                              {theme.symbol || theme.label}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  ))
                )}
              </div>
            </section>
          </aside>
        </div>
      </main>
    </div>
  );
}
