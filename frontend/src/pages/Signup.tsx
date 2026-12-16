import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Eye,
  EyeOff,
  Lock,
  Mail,
  ArrowRight,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import ChessSenseiLogo from '../components/ChessSenseiLogo';
import PlayfulChess3D from '../components/PlayfulChess3D';

export default function Signup() {
  const { signUp } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isPasswordFocused, setIsPasswordFocused] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);

    try {
      const { error } = await signUp(email, password);

      if (error) {
        setError(error.message);
        return;
      }

      setMessage(
        'Account created! Check your inbox if email verification is enabled, or sign in right away.'
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      style={{
        minHeight: '100svh',
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
        alignItems: 'stretch',
      }}
    >
      {/* Left: Interactive 3D Chess Playground */}
      <section
        style={{
          position: 'relative',
          minHeight: '440px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          padding: '28px 32px',
          overflow: 'hidden',
          borderRight: '1px solid var(--border-subtle)',
          background:
            'radial-gradient(circle at 30% 40%, rgba(56, 189, 248, 0.13), transparent 55%), radial-gradient(circle at 75% 70%, rgba(16, 185, 129, 0.12), transparent 50%), rgba(10, 14, 21, 0.85)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            zIndex: 2,
          }}
        >
          <ChessSenseiLogo />
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              borderRadius: '999px',
              fontSize: '12px',
              fontWeight: 600,
              color: '#38bdf8',
              background: 'rgba(56, 189, 248, 0.12)',
              border: '1px solid rgba(56, 189, 248, 0.28)',
            }}
          >
            <Sparkles size={13} />
            Playful 3D Lobby
          </span>
        </div>

        <div style={{ flex: 1, minHeight: '360px', position: 'relative' }}>
          <PlayfulChess3D
            isPasswordFocused={isPasswordFocused && !showPassword}
            isSubmitting={submitting}
          />
        </div>
      </section>

      {/* Right: Signup Card */}
      <main
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '32px 24px',
        }}
      >
        <div
          className="glass-panel"
          style={{
            width: '100%',
            maxWidth: '430px',
            padding: '34px 32px',
          }}
        >
          <div style={{ marginBottom: '26px' }}>
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '12px',
                fontWeight: 600,
                color: '#34d399',
                marginBottom: '10px',
              }}
            >
              <span>JOIN CHESSSENSEI</span>
            </div>
            <h1 style={{ fontSize: '30px', lineHeight: 1.15 }}>
              Create your coach profile
            </h1>
            <p
              style={{
                color: 'var(--text-secondary)',
                marginTop: '8px',
                fontSize: '14px',
              }}
            >
              Import games from Chess.com or PGN and ask Coach for crisp,
              move-by-move review on every mistake.
            </p>
          </div>

          <form
            onSubmit={handleSubmit}
            style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}
          >
            <div>
              <label
                htmlFor="signup-email"
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 600,
                  color: 'var(--text-secondary)',
                  marginBottom: '6px',
                }}
              >
                Email
              </label>
              <div style={{ position: 'relative' }}>
                <Mail
                  size={16}
                  style={{
                    position: 'absolute',
                    left: '13px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    color: 'var(--text-muted)',
                  }}
                />
                <input
                  id="signup-email"
                  className="input-field"
                  style={{ paddingLeft: '38px' }}
                  type="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="signup-password"
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 600,
                  color: 'var(--text-secondary)',
                  marginBottom: '6px',
                }}
              >
                Password (min. 6 characters)
              </label>
              <div style={{ position: 'relative' }}>
                <Lock
                  size={16}
                  style={{
                    position: 'absolute',
                    left: '13px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    color: 'var(--text-muted)',
                  }}
                />
                <input
                  id="signup-password"
                  className="input-field"
                  style={{ paddingLeft: '38px', paddingRight: '42px' }}
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Create a strong password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  onFocus={() => setIsPasswordFocused(true)}
                  onBlur={() => setIsPasswordFocused(false)}
                  minLength={6}
                  required
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  style={{
                    position: 'absolute',
                    right: '10px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    background: 'transparent',
                    border: 'none',
                    color: 'var(--text-muted)',
                    padding: '4px',
                    display: 'grid',
                    placeItems: 'center',
                  }}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                style={{
                  padding: '10px 12px',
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

            {message && (
              <div
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '8px',
                  padding: '10px 12px',
                  borderRadius: '10px',
                  background: 'rgba(16, 185, 129, 0.14)',
                  border: '1px solid rgba(16, 185, 129, 0.35)',
                  color: '#6ee7b7',
                  fontSize: '13px',
                }}
              >
                <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                <span>{message}</span>
              </div>
            )}

            <button
              type="submit"
              className="btn-primary"
              disabled={submitting}
              style={{ marginTop: '4px', width: '100%', padding: '12px 18px' }}
            >
              {submitting ? 'Creating Account...' : 'Create Account'}
              {!submitting && <ArrowRight size={16} />}
            </button>
          </form>

          <div
            style={{
              marginTop: '22px',
              paddingTop: '18px',
              borderTop: '1px solid var(--border-subtle)',
              textAlign: 'center',
              fontSize: '13.5px',
              color: 'var(--text-secondary)',
            }}
          >
            Already have an account?{' '}
            <Link
              to="/login"
              style={{
                color: '#34d399',
                fontWeight: 600,
              }}
            >
              Sign in →
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
