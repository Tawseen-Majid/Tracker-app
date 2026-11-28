/**
 * Placeholder shown by every skeleton page/component. Delete the <Stub /> usage when you
 * build the real thing. (Scaffold file: not owned by any part.)
 */
export function Stub({ part, file }: { part: string; file: string }) {
  return (
    <div role="note" style={{ padding: 16, border: '1px dashed #999', borderRadius: 8 }}>
      <strong>{part}</strong> is not implemented yet. TODO in <code>{file}</code>
    </div>
  )
}
