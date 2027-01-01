// STORYTELLING REGISTRY — TextLockedHighlight (REVIVE of the Premium
// Dark 3D kit's HighlightSweep overlay, docs/TEMPLATE_ARCHAEOLOGY.md).
//
// The old HighlightSweep swept a rectangle across a region someone
// placed by hand. This port is locked to TEXT: the painted line is split
// at the exact character spans of the quoted substring (derived by
// text-lock.mjs in layout, recorded on the element as `spans`), and only
// those characters carry the marker. The browser lays the highlighted
// characters out itself, so the mark can never drift off the words it
// claims, whatever the font metrics do. The sweep runs left to right on
// the shared spring preset.
import React from 'react';
import { HIGHLIGHT_FILL, TextLockedHighlightProps, TextSpan } from './contract';

/** Split `text` into [segment, highlighted] runs at `spans` (sorted,
 * non-overlapping, clamped to the text). Pure; exported for tests. */
export function splitSpans(text: string, spans: TextSpan[]): Array<[string, boolean]> {
  const out: Array<[string, boolean]> = [];
  let at = 0;
  const sorted = [...spans]
    .map((s) => ({ start: Math.max(0, Math.min(text.length, s.start)), end: Math.max(0, Math.min(text.length, s.end)) }))
    .filter((s) => s.end > s.start)
    .sort((a, b) => a.start - b.start);
  for (const s of sorted) {
    if (s.start < at) continue;
    if (s.start > at) out.push([text.slice(at, s.start), false]);
    out.push([text.slice(s.start, s.end), true]);
    at = s.end;
  }
  if (at < text.length) out.push([text.slice(at), false]);
  return out;
}

export const TextLockedHighlight: React.FC<TextLockedHighlightProps> = ({ text, spans, style, color, sweep }) => {
  const p = Math.min(1, Math.max(0, sweep));
  return (
    <div style={{ ...(style as React.CSSProperties), color, whiteSpace: 'pre' }}>
      {splitSpans(text, spans).map(([seg, hi], i) => (hi ? (
        <span key={i} data-text-lock="1" style={{
          backgroundImage: `linear-gradient(${HIGHLIGHT_FILL}, ${HIGHLIGHT_FILL})`,
          backgroundRepeat: 'no-repeat',
          backgroundSize: `${(p * 100).toFixed(3)}% 100%`,
          boxDecorationBreak: 'clone',
          WebkitBoxDecorationBreak: 'clone',
        }}>{seg}</span>
      ) : <span key={i}>{seg}</span>))}
    </div>
  );
};
