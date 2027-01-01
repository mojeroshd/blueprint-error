// STORYTELLING REGISTRY — text-locked highlighting (owner order
// 2027-01-01, mirror of Time And Ledger E38 Render #3 fix a).
//
// A highlight is locked to TEXT, never to pixels: the data names the
// exact quoted substring and this module derives WHERE it is. Two
// derivations, one rule each, both deterministic and refusing rather
// than guessing:
//
//   textLockSpans(lines, quote)   typeset excerpt (QuoteCard
//       source_excerpt): the character spans of the ONE exact
//       occurrence of `quote` in the excerpt lines, a line break read
//       as one space. Zero or several occurrences refuse.
//
//   textLockBand(words, quote)    scanned page (DocPage): the union box
//       of the OCR words whose texts spell `quote` exactly, one box per
//       printed line. No OCR word boxes, no match, or an ambiguous
//       match refuse — there is no fallback to authored pixels.
//
// tools/text_lock.py is the byte-for-byte Python twin the validator
// runs; tools/storytelling_render3_tests.py pins their parity.

export class TextLockError extends Error {}

const collapse = (s) => String(s).replace(/\s+/g, ' ').trim();

export function normalizeQuote(quote) {
  if (typeof quote !== 'string') throw new TextLockError('text lock: the quote must be a string');
  const q = collapse(quote.normalize('NFC'));
  if (!q) throw new TextLockError('text lock: the quote is empty');
  return q;
}

export function textLockSpans(lines, quote) {
  if (!Array.isArray(lines) || lines.length === 0
      || lines.some((t) => typeof t !== 'string')) {
    throw new TextLockError('text lock: excerpt lines must be a non-empty list of strings');
  }
  const q = normalizeQuote(quote);
  const norm = lines.map((t) => t.normalize('NFC'));
  // Joined text with a one-space separator per line break; offsets map
  // back to (line, char) through `starts`.
  const starts = [];
  let joined = '';
  norm.forEach((t, i) => {
    if (i > 0) joined += ' ';
    starts.push(joined.length);
    joined += t;
  });
  const hits = [];
  for (let at = joined.indexOf(q); at !== -1; at = joined.indexOf(q, at + 1)) hits.push(at);
  if (hits.length === 0) {
    throw new TextLockError(`text lock: the quoted substring ${JSON.stringify(q)} does not appear verbatim in the excerpt lines — highlight only words the source prints`);
  }
  if (hits.length > 1) {
    throw new TextLockError(`text lock: the quoted substring ${JSON.stringify(q)} appears ${hits.length} times in the excerpt — quote enough words to name one passage`);
  }
  const a = hits[0];
  const b = a + q.length;
  const spans = [];
  norm.forEach((t, i) => {
    const s0 = starts[i];
    const s1 = s0 + t.length;
    const lo = Math.max(a, s0);
    const hi = Math.min(b, s1);
    if (hi > lo) spans.push({ line: i, start: lo - s0, end: hi - s0 });
  });
  return spans;
}

const FINITE = (v) => typeof v === 'number' && Number.isFinite(v);

export function textLockBand(words, quote, occurrence = null) {
  if (!Array.isArray(words) || words.length === 0) {
    throw new TextLockError('text lock: no OCR word boxes — a highlight on a scan derives from OCR words matching the quote; without them it is refused');
  }
  words.forEach((w, i) => {
    const bb = w && w.bbox;
    if (!w || typeof w.text !== 'string' || !Array.isArray(bb) || bb.length !== 4
        || !bb.every(FINITE) || !(bb[2] > bb[0] && bb[3] > bb[1])) {
      throw new TextLockError(`text lock: OCR word ${i} is malformed (needs text + bbox [x0, y0, x1, y1])`);
    }
  });
  const q = normalizeQuote(quote).split(' ');
  const toks = words.map((w) => collapse(w.text.normalize('NFC')));
  const hits = [];
  for (let i = 0; i + q.length <= toks.length; i++) {
    let ok = true;
    for (let k = 0; k < q.length; k++) if (toks[i + k] !== q[k]) { ok = false; break; }
    if (ok) hits.push(i);
  }
  if (hits.length === 0) {
    throw new TextLockError(`text lock: no run of OCR words spells ${JSON.stringify(q.join(' '))} exactly`);
  }
  let first;
  if (occurrence === null || occurrence === undefined) {
    if (hits.length > 1) {
      throw new TextLockError(`text lock: ${JSON.stringify(q.join(' '))} matches ${hits.length} OCR runs — name text_lock.occurrence`);
    }
    first = hits[0];
  } else {
    if (!Number.isInteger(occurrence) || occurrence < 0 || occurrence >= hits.length) {
      throw new TextLockError(`text lock: occurrence ${occurrence} out of range (${hits.length} matches)`);
    }
    first = hits[occurrence];
  }
  const run = words.slice(first, first + q.length);
  // One box per printed line: the OCR line id when given, else a new
  // line whenever a word starts left of the previous word's start.
  const groups = [];
  run.forEach((w, k) => {
    const prev = k > 0 ? run[k - 1] : null;
    const newLine = !prev || (Number.isInteger(w.line) && Number.isInteger(prev.line)
      ? w.line !== prev.line : w.bbox[0] < prev.bbox[0]);
    if (newLine) groups.push([]);
    groups[groups.length - 1].push(w.bbox);
  });
  const union = (bbs) => [
    Math.min(...bbs.map((b) => b[0])), Math.min(...bbs.map((b) => b[1])),
    Math.max(...bbs.map((b) => b[2])), Math.max(...bbs.map((b) => b[3])),
  ];
  const r6 = (v) => Math.round(v * 1e6) / 1e6;
  const lines = groups.map((g) => union(g).map(r6));
  return {
    method: 'ocr-text-lock',
    quote: q.join(' '),
    words: [first, first + q.length - 1],
    rect: union(lines).map(r6),
    lines,
  };
}
