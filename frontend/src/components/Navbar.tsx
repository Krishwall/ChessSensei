import { Link, useLocation } from 'react-router-dom';
import { LogOut, Sparkles, LayoutGrid } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import ChessSenseiLogo from './ChessSenseiLogo';

interface NavbarProps {
  geminiConfigured?: boolean | null;
}

export default function Navbar({ geminiConfigured }: NavbarProps) {
  const { user, signOut } = useAuth();
  const location = useLocation();

  async function handleLogout() {
    const { error } = await signOut();
    if (error) {
      console.error('Logout failed:', error.message);
    }
  }

  return (
    <header
      style={{
        position: 'sticky',
        top: 0,
        zIndex: 30,
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        background: 'rgba(11, 14, 20, 0.82)',
        borderBottom: '1px solid var(--border-subtle)',
      }}
    >
      <div
        style={{
          maxWidth: '1320px',
          margin: '0 auto',
          padding: '12px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '16px',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '24px' }}>
          <Link to="/dashboard">
            <ChessSenseiLogo size={34} />
          </Link>

          <nav style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Link
              to="/dashboard"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '7px 12px',
                borderRadius: '10px',
                fontSize: '13.5px',
                fontWeight: 600,
                background:
                  location.pathname === '/dashboard'
                    ? 'rgba(16, 185, 129, 0.14)'
                    : 'transparent',
                color:
                  location.pathname === '/dashboard'
                    ? '#34d399'
                    : 'var(--text-secondary)',
                border:
                  location.pathname === '/dashboard'
                    ? '1px solid rgba(16, 185, 129, 0.28)'
                    : '1px solid transparent',
              }}
            >
              <LayoutGrid size={15} />
              Library
            </Link>
          </nav>
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            flexWrap: 'wrap',
          }}
        >
          {geminiConfigured !== undefined && geminiConfigured !== null && (
            <span
              title={
                geminiConfigured
                  ? 'AI Coach connected for move-by-move review'
                  : 'Add GEMINI_API_KEY in backend/.env to enable AI Coach review'
              }
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 11px',
                borderRadius: '999px',
                fontSize: '12px',
                fontWeight: 600,
                background: geminiConfigured
                  ? 'rgba(16, 185, 129, 0.14)'
                  : 'rgba(245, 158, 11, 0.14)',
                border: geminiConfigured
                  ? '1px solid rgba(16, 185, 129, 0.3)'
                  : '1px solid rgba(245, 158, 11, 0.3)',
                color: geminiConfigured ? '#34d399' : '#fbbf24',
              }}
            >
              <Sparkles size={13} />
              {geminiConfigured ? 'Coach Ready' : 'Coach Offline'}
            </span>
          )}

          {user?.email && (
            <span
              style={{
                padding: '6px 12px',
                borderRadius: '999px',
                background: 'rgba(255, 255, 255, 0.04)',
                border: '1px solid var(--border-subtle)',
                fontSize: '12.5px',
                color: 'var(--text-secondary)',
                maxWidth: '210px',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}
            >
              {user.email}
            </span>
          )}

          <button
            type="button"
            onClick={handleLogout}
            className="btn-secondary"
            style={{ padding: '7px 12px', fontSize: '13px' }}
          >
            <LogOut size={14} />
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
