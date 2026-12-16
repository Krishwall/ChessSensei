import { useState, type FormEvent } from 'react';
import {
  Activity,
  AlertTriangle,
  Award,
  Search,
  Sparkles,
  TrendingUp,
  Info,
  Loader2,
} from 'lucide-react';
import { getPlayerInsights } from '../services/gameService';
import type { CoachingInsight, PlayerInsightsResponse } from '../types/game';

interface Props {
  suggestedUsernames: string[];
}

function getSeverityStyle(severity: CoachingInsight['severity']) {
  switch (severity) {
    case 'high':
      return {
        bg: 'rgba(244, 63, 94, 0.12)',
        border: 'rgba(244, 63, 94, 0.32)',
        color: '#fda4af',
        Icon: AlertTriangle,
      };
    case 'medium':
      return {
        bg: 'rgba(245, 158, 11, 0.12)',
        border: 'rgba(245, 158, 11, 0.32)',
        color: '#fcd34d',
        Icon: TrendingUp,
      };
    case 'positive':
      return {
        bg: 'rgba(16, 185, 129, 0.12)',
        border: 'rgba(16, 185, 129, 0.32)',
        color: '#6ee7b7',
        Icon: Award,
      };
    default:
      return {
        bg: 'rgba(56, 189, 248, 0.12)',
        border: 'rgba(56, 189, 248, 0.3)',
        color: '#7dd3fc',
        Icon: Info,
      };
  }
}

export default function PlayerInsightsPanel({ suggestedUsernames }: Props) {
  const [username, setUsername] = useState(suggestedUsernames[0] ?? '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [data, setData] = useState<PlayerInsightsResponse | null>(null);

  async function fetchInsights(target: string) {
    const clean = target.trim();
    if (!clean) return;
    setUsername(clean);
    setLoading(true);
    setError('');
    try {
      const res = await getPlayerInsights(clean);
      setData(res);
    } catch (err: unknown) {
      setData(null);
      if (typeof err === 'object' && err !== null && 'response' in err) {
        const detail = (
          err as { response?: { data?: { detail?: string } } }
        ).response?.data?.detail;
        setError(detail ?? 'No insights found for that username.');
      } else {
        setError('Unable to load player insights.');
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    fetchInsights(username);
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
          <h2 style={{ fontSize: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Activity size={20} color="#38bdf8" />
            Player Performance & Sensei Insights
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px', marginTop: '3px' }}>
            Inspect recurring patterns across your imported Chess.com games.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}
        >
          <div style={{ position: 'relative' }}>
            <Search
              size={14}
              style={{
                position: 'absolute',
                left: '11px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-muted)',
              }}
            />
            <input
              className="input-field"
              style={{ paddingLeft: '32px', width: '210px', paddingBlock: '8px' }}
              placeholder="Chess.com username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>
          <button
            type="submit"
            className="btn-secondary"
            disabled={loading || !username.trim()}
            style={{ paddingBlock: '8px' }}
          >
            {loading ? <Loader2 size={14} className="animate-spin" /> : 'Analyze Profile'}
          </button>
        </form>
      </div>

      {suggestedUsernames.length > 0 && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Quick pick:</span>
          {suggestedUsernames.slice(0, 6).map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => fetchInsights(name)}
              style={{
                padding: '4px 10px',
                borderRadius: '999px',
                border: '1px solid var(--border-subtle)',
                background:
                  data?.username.toLowerCase() === name.toLowerCase()
                    ? 'rgba(56, 189, 248, 0.16)'
                    : 'rgba(255,255,255,0.03)',
                color:
                  data?.username.toLowerCase() === name.toLowerCase()
                    ? '#7dd3fc'
                    : 'var(--text-secondary)',
                fontSize: '12px',
                fontWeight: 600,
              }}
            >
              {name}
            </button>
          ))}
        </div>
      )}

      {error && (
        <p style={{ color: '#fda4af', fontSize: '13.5px' }}>{error}</p>
      )}

      {data && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {/* Summary metrics */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
              gap: '12px',
            }}
          >
            <div
              style={{
                padding: '14px',
                borderRadius: '12px',
                background: 'rgba(11, 14, 20, 0.65)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                Games Analyzed
              </span>
              <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px' }}>
                {data.analytics.games_analyzed}
              </div>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                {data.analytics.total_moves} player moves
              </span>
            </div>

            <div
              style={{
                padding: '14px',
                borderRadius: '12px',
                background: 'rgba(11, 14, 20, 0.65)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                Win Rate
              </span>
              <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#34d399' }}>
                {data.analytics.results.win_rate !== null
                  ? `${data.analytics.results.win_rate}%`
                  : 'N/A'}
              </div>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                {data.analytics.results.wins}W · {data.analytics.results.draws}D ·{' '}
                {data.analytics.results.losses}L
              </span>
            </div>

            <div
              style={{
                padding: '14px',
                borderRadius: '12px',
                background: 'rgba(11, 14, 20, 0.65)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                Avg Centipawn Loss
              </span>
              <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#fbbf24' }}>
                {data.analytics.performance.average_cpl ?? 'N/A'}
              </div>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                Lower is sharper
              </span>
            </div>

            <div
              style={{
                padding: '14px',
                borderRadius: '12px',
                background: 'rgba(11, 14, 20, 0.65)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                Phase Breakdown
              </span>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '3px', marginTop: '6px' }}>
                {['opening', 'middlegame', 'endgame'].map((phase) => {
                  const p = data.analytics.phase_performance[phase];
                  if (!p) return null;
                  return (
                    <div
                      key={phase}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: '12px',
                      }}
                    >
                      <span style={{ textTransform: 'capitalize', color: 'var(--text-secondary)' }}>
                        {phase}
                      </span>
                      <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                        {p.average_cpl ?? '—'} CPL
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Coaching Insights */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
              gap: '12px',
            }}
          >
            {data.coaching.insights.map((item, idx) => {
              const style = getSeverityStyle(item.severity);
              const Icon = style.Icon;
              return (
                <article
                  key={`${item.title}-${idx}`}
                  style={{
                    padding: '16px',
                    borderRadius: '14px',
                    background: style.bg,
                    border: `1px solid ${style.border}`,
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '8px',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: style.color }}>
                    <Icon size={16} />
                    <h3 style={{ fontSize: '15px', color: 'var(--text-primary)' }}>
                      {item.title}
                    </h3>
                  </div>
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                    {item.observation}
                  </p>
                  <p
                    style={{
                      fontSize: '12.5px',
                      color: style.color,
                      display: 'flex',
                      alignItems: 'flex-start',
                      gap: '6px',
                      marginTop: 'auto',
                    }}
                  >
                    <Sparkles size={13} style={{ flexShrink: 0, marginTop: '3px' }} />
                    <span>{item.recommendation}</span>
                  </p>
                </article>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
