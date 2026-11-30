export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      role="img"
      aria-label="Tracker logo"
      className="logo-mark"
    >
      <defs>
        <linearGradient id="logo-grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#748ffc" />
          <stop offset="1" stopColor="#4263eb" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="12" fill="url(#logo-grad)" />
      <rect x="9" y="10" width="8" height="20" rx="2.5" fill="#fff" opacity="0.55" />
      <rect x="20" y="10" width="8" height="28" rx="2.5" fill="#fff" opacity="0.8" />
      <rect x="31" y="10" width="8" height="14" rx="2.5" fill="#fff" />
    </svg>
  )
}

export function Logo({ size = 40 }: { size?: number }) {
  return (
    <div className="logo">
      <LogoMark size={size} />
      <span className="logo-text">Tracker</span>
    </div>
  )
}
