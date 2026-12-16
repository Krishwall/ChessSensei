interface LogoProps {
  size?: number;
  showText?: boolean;
}

export default function ChessSenseiLogo({
  size = 34,
  showText = true,
}: LogoProps) {
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '10px',
      }}
    >
      <div
        style={{
          width: size,
          height: size,
          borderRadius: '10px',
          background:
            'linear-gradient(135deg, rgba(16, 185, 129, 0.22), rgba(245, 158, 11, 0.18))',
          border: '1px solid rgba(16, 185, 129, 0.45)',
          display: 'grid',
          placeItems: 'center',
          boxShadow: '0 6px 18px -6px rgba(16, 185, 129, 0.45)',
          flexShrink: 0,
        }}
      >
        <svg
          width={size * 0.62}
          height={size * 0.62}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M19 21H5v-2l2-2h10l2 2v2Z"
            fill="#10b981"
            fillOpacity="0.9"
          />
          <path
            d="M7 17c.5-3.2 2.2-5.4 4.5-6.6-1.2-.6-2.8-.2-3.8.7L6 9.5c1.1-2.7 3.4-4.7 6.3-5.2L13 2l2.1 1.7c2.4.6 3.9 2.7 3.9 5.3 0 2.6-1.2 4.8-2.2 8H7Z"
            fill="#f3f5f9"
          />
          <circle cx="13.5" cy="7.2" r="1" fill="#0b0e14" />
        </svg>
      </div>

      {showText && (
        <div style={{ display: 'flex', flexDirection: 'column', lineHeight: 1.1 }}>
          <span
            style={{
              fontFamily: 'var(--font-display)',
              fontWeight: 700,
              fontSize: '18px',
              letterSpacing: '-0.03em',
              color: 'var(--text-primary)',
            }}
          >
            Chess<span style={{ color: 'var(--accent-emerald)' }}>Sensei</span>
          </span>
          <span
            style={{
              fontSize: '10px',
              textTransform: 'uppercase',
              letterSpacing: '0.12em',
              color: 'var(--text-muted)',
              fontWeight: 600,
            }}
          >
            Stockfish × AI Coach
          </span>
        </div>
      )}
    </div>
  );
}
