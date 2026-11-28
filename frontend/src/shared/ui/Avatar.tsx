const PALETTE = [
  '#4c6ef5',
  '#7950f2',
  '#0ca678',
  '#f08c00',
  '#e64980',
  '#1098ad',
  '#d9480f',
  '#5c940d',
]

function colorFor(name: string): string {
  let h = 0
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return PALETTE[h % PALETTE.length]!
}

export function Avatar({ name, size = 28 }: { name: string; size?: number }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]!.toUpperCase())
    .join('')
  return (
    <span
      className="avatar"
      title={name}
      style={{
        width: size,
        height: size,
        fontSize: Math.max(10, size / 2.6),
        background: colorFor(name),
      }}
    >
      {initials || '?'}
    </span>
  )
}
