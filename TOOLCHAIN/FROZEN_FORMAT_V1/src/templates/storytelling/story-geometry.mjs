// STORYTELLING REGISTRY — geometry for the two storytelling shot
// templates DossierCastGrid and PrimaryArtifactCard (owner order
// 2027-01-01).
//
// One pure, deterministic module computes EVERY box and EVERY wrapped
// line both templates paint: layout.mjs calls it to lay the shot out
// (painted-text law, registration, fit refusal) and the React
// components call the SAME instance (through layout.mjs) and paint
// exactly those boxes. Text is wrapped here with the format's own
// measurer (font-metrics.json: Playfair Display / EB Garamond) and every
// line is painted on its own line box, so the browser never re-wraps.
//
// Typography follows the format's rules: only the theme fonts (FONT_CSS
// Playfair Display / EB Garamond), essential text >= the phone floor
// (limits.json global.essential_text_min_px_at_1080), the attribution
// line >= the credit floor, and every painted box inside the safe area.
// A prop set that cannot meet them throws LimitError (fail closed), the
// same enforcement every other template uses.
//
// No randomness and no clock: the monogram shade is a stable FNV-1a
// hash of the name, and spotlight cues resolve from the frame alone.

/** The frame rate the storytelling templates are authored in. */
export const STORY_FPS = 30;

// ------------------------------------------------------------------
// Pure helpers (exported for the components and the unit tests)
// ------------------------------------------------------------------

/** Normalise artifact text the way it is wrapped and painted: each
 * paragraph (split on newlines) has its whitespace runs collapsed to
 * one space; empty paragraphs (blank lines) are kept. */
export function normalizeArtifactText(text) {
  return String(text ?? '').split(/\r?\n/)
    .map((p) => p.split(/\s+/).filter(Boolean).join(' '))
    .join('\n');
}

/** [start, end) of the requested occurrence (0-based) of `phrase` in
 * `text`, or null. Exact substring first; when the exact phrase is not
 * there, a case-insensitive match (only when lower-casing keeps the
 * string length, true for Latin text). The highlight always paints the
 * artifact's own characters. */
export function findPhraseRange(text, phrase, occurrence = 0) {
  if (!phrase) return null;
  const occ = Number.isInteger(occurrence) && occurrence >= 0 ? occurrence : 0;
  const search = (hay, needle) => {
    let from = 0;
    let idx = -1;
    for (let k = 0; k <= occ; k++) {
      idx = hay.indexOf(needle, from);
      if (idx < 0) return -1;
      from = idx + needle.length;
    }
    return idx;
  };
  let idx = search(text, phrase);
  if (idx < 0) {
    const lower = text.toLowerCase();
    const plower = phrase.toLowerCase();
    if (lower.length === text.length && plower.length === phrase.length) idx = search(lower, plower);
  }
  return idx < 0 ? null : [idx, idx + phrase.length];
}

/** Deterministic initials: first letter of the first and last word,
 * upper-cased ('?' for an empty name). */
export function initialsOf(name) {
  const parts = String(name ?? '').trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = [...parts[0]][0] ?? '';
  const last = parts.length > 1 ? ([...parts[parts.length - 1]][0] ?? '') : '';
  return (first + last).toUpperCase();
}

export function lastNameOf(name) {
  const parts = String(name ?? '').trim().split(/\s+/).filter(Boolean);
  return parts.length ? parts[parts.length - 1] : String(name ?? '');
}

/** FNV-1a 32-bit over UTF-16 code units: a stable string hash. */
export function stableHash(str) {
  let h = 0x811c9dc5;
  const s = String(str ?? '');
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** Which of `count` monogram shades a name takes (stable per name). */
export function monogramShadeIndex(name, count) {
  if (!(count > 0)) return 0;
  return stableHash(String(name ?? '').trim().toLowerCase()) % count;
}

/** Spotlight cues sorted by fromFrame (stable for ties), with an index
 * outside the cast mapped to null (nobody spotlit). */
export function normalizeCues(cues, memberCount) {
  return (cues ?? [])
    .map((c, k) => ({ fromFrame: c.fromFrame, index: c.index !== null && c.index !== undefined && c.index < memberCount ? c.index : null, k }))
    .sort((a, b) => a.fromFrame - b.fromFrame || a.k - b.k)
    .map(({ fromFrame, index }) => ({ fromFrame, index }));
}

/** The cue state at `frame`: the spotlit index now, the one before the
 * latest cue, and the frame that cue started. Before the first cue
 * nothing is spotlit (hasCue false). `cues` must be normalised. */
export function resolveCue(frame, cues) {
  let cur = -1;
  for (let i = 0; i < cues.length; i++) {
    if (cues[i].fromFrame <= frame) cur = i;
  }
  if (cur === -1) return { current: null, previous: null, since: 0, hasCue: false };
  return {
    current: cues[cur].index,
    previous: cur > 0 ? cues[cur - 1].index : null,
    since: cues[cur].fromFrame,
    hasCue: true,
  };
}

/** -1 dimmed, 0 neutral, 1 spotlit. */
export function targetEmphasis(active, i) {
  return active === null || active === undefined ? 0 : active === i ? 1 : -1;
}

/** Emphasis of member `i` for a cue state, `t` in [0, 1] being the
 * transition progress since the latest cue (0 = still the previous
 * state, 1 = settled on the current one). */
export function cueEmphasis(state, i, t) {
  const a = targetEmphasis(state.previous, i);
  const b = targetEmphasis(state.current, i);
  const u = Math.min(1, Math.max(0, t));
  return a + (b - a) * u;
}

/** The cues a DossierCastGrid actually plays: the timed `spotlight`
 * list, else a static `activeIndex` as one cue at frame 0, else none. */
export function effectiveCues(props, memberCount) {
  const raw = props.spotlight
    ?? (props.activeIndex !== null && props.activeIndex !== undefined
      ? [{ fromFrame: 0, index: props.activeIndex }] : []);
  return normalizeCues(raw, memberCount);
}

/** Split [0, text.length) line ranges into the highlighted and plain
 * segments of one line: returns [{text, start, end, hl}]. */
export function lineSegments(lineText, lineStart, range) {
  const end = lineStart + lineText.length;
  if (!range || range[1] <= lineStart || range[0] >= end) {
    return [{ text: lineText, start: lineStart, end, hl: false }];
  }
  const a = Math.max(range[0], lineStart);
  const b = Math.min(range[1], end);
  const out = [];
  if (a > lineStart) out.push({ text: lineText.slice(0, a - lineStart), start: lineStart, end: a, hl: false });
  out.push({ text: lineText.slice(a - lineStart, b - lineStart), start: a, end: b, hl: true });
  if (b < end) out.push({ text: lineText.slice(b - lineStart), start: b, end, hl: false });
  return out;
}

// ------------------------------------------------------------------
// Geometry (factory: layout.mjs injects its measurer, so this module
// never imports layout.mjs back — the hero-object.mjs pattern)
// ------------------------------------------------------------------

const r2 = (v) => Math.round(v * 100) / 100;

export function createStoryGeometry({ measureText, wrapText, FONT_METRICS, LimitError, G }) {
  const LH = (k) => FONT_METRICS[k].line_height;
  const ITALIC = (k) => /i$/.test(k);

  // Wrap paragraph by paragraph; `offs` is each painted line's
  // character offset into `text` (lines of one paragraph join with one
  // space, paragraphs with '\n' — the normalised text's own shape).
  function wrapParas(text, fontKey, size, maxW, ls) {
    const out = [];
    const offs = [];
    let p = 0;
    for (const para of text.split('\n')) {
      if (!para) { out.push(''); offs.push(p); p += 1; continue; }
      const l = wrapText(para, fontKey, size, maxW, ls);
      if (!l) return null;
      let q = p;
      for (const ln of l) { out.push(ln); offs.push(q); q += ln.length + 1; }
      if (l.join(' ') !== para) throw new LimitError(`story wrap lost characters in ${JSON.stringify(para.slice(0, 32))}`);
      p += para.length + 1;
    }
    out.offs = offs;
    return out;
  }

  // Fit `text` into maxW x maxLines, shrinking from start to min.
  // Returns the painted block (box at 0,0; caller places it).
  function fit(what, text, o) {
    const { font, start, min = start, maxW, maxLines = 1, lsEm = 0, upper = false, lineHeight } = o;
    const t = upper ? text.toUpperCase() : text;
    for (let size = start; size >= min - 1e-9; size -= 1) {
      const ls = lsEm * size;
      const over = (ITALIC(font) ? 0.22 * size : 0) + ls;
      const lines = wrapParas(t, font, size, maxW - over, ls);
      if (lines && lines.length <= maxLines) {
        const lh = lineHeight !== undefined ? lineHeight : size * LH(font);
        const width = Math.max(0, ...lines.map((l) => (l ? measureText(l, font, size, ls) : 0))) + over;
        return { text: t, lines: [...lines], offsets: lines.offs, fontKey: font, size: r2(size), ls: r2(ls), lineHeight: r2(lh), w: r2(width), h: r2(lines.length * lh) };
      }
    }
    throw new LimitError(`${what} does not fit: ${JSON.stringify(String(text).slice(0, 48))} font=${font} maxWidth=${Math.round(maxW)} maxLines=${maxLines} minSize=${Math.round(min)}`);
  }

  const place = (b, x, y, extra = {}) => ({ ...b, x: r2(x), y: r2(y), ...extra });

  function frameOf(env) {
    const W = env.width;
    const H = env.height;
    const s = H / 1080;
    const margin = G.safe_margin_px_at_1080 * s;
    const mx = Math.max(margin, 0.1 * W);
    const my = Math.max(margin, 0.08 * H);
    return { W, H, s, mx, my, x0: mx, x1: W - mx, sw: W - 2 * mx, ess: G.essential_text_min_px_at_1080 * s, cred: G.credit_text_min_px_at_1080 * s };
  }

  // A status / stamp badge: a dot (optional) + one upper-case line.
  function badge(what, label, size, maxW, s, dot = true, maxLines = 2) {
    const b = fit(what, label, { font: 'garamond700', start: size, maxW: maxW - (dot ? 52 : 32) * s, lsEm: 0.08, upper: true, maxLines });
    const padX = 16 * s;
    const padY = 6 * s;
    const dotW = dot ? 10 * s : 0;
    const gap = dot ? 10 * s : 0;
    const w = padX * 2 + dotW + gap + b.w;
    if (w > maxW + 0.5) throw new LimitError(`${what} badge ${JSON.stringify(label)} is wider than its card (${Math.round(w)} > ${Math.round(maxW)}px)`);
    return { w: r2(w), h: r2(b.h + 2 * padY), padX: r2(padX), padY: r2(padY), dot: r2(dotW), gap: r2(gap), text: b };
  }

  // ---------------------------------------------------------------
  // DossierCastGrid
  // ---------------------------------------------------------------
  function dossierGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, x1, sw, my, ess, cred } = F;
    const members = props.members ?? [];
    const n = members.length;
    const minM = L.min_members ?? 2;
    const maxM = L.max_members ?? 5;
    if (n < minM || n > maxM) throw new LimitError(`DossierCastGrid needs ${minM}..${maxM} members (has ${n})`);
    const layout = props.layout ?? 'grid';
    if (layout !== 'grid' && layout !== 'sequential') throw new LimitError(`DossierCastGrid layout must be grid | sequential`);
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };

    // Header: kicker, title, gold rule.
    let y = my;
    let kicker = null;
    if (props.kicker) {
      kicker = add('kicker', place(fit('kicker', props.kicker, { font: 'garamond700', start: ess, maxW: sw, lsEm: 0.14, upper: true }), x0, y));
      y += kicker.h + 10 * s;
    }
    const title = add('title', place(fit('title', props.title, { font: 'playfair700', start: 60 * s, min: 44 * s, maxW: sw }), x0, y));
    y += title.h + 14 * s;
    const rule = { x: r2(x0), y: r2(y), w: r2(sw), h: r2(2 * s) };
    const stageTop = y + 2 * s + 40 * s;
    let source = null;
    let stageBottom = H - my;
    if (props.source) {
      const b = fit('source', props.source, { font: 'garamond400', start: cred, maxW: sw });
      source = add('attribution', place(b, x0, H - my - b.h), { attribution: true });
      stageBottom = source.y - 32 * s;
    }
    const avail = stageBottom - stageTop;

    const monogram = (box, name) => {
      const d = Math.min(box.w, box.h) * 0.62;
      const size = Math.max(ess, Math.round(d * 0.4));
      const text = initialsOf(name);
      const tw = measureText(text, 'playfair700', size, 0.04 * size);
      if (tw > d * 0.9) throw new LimitError(`DossierCastGrid monogram ${JSON.stringify(text)} does not fit its ${Math.round(d)}px disc`);
      const lh = size * LH('playfair700');
      const cx = box.x + box.w / 2;
      const cy = box.y + box.h / 2;
      return {
        cx: r2(cx), cy: r2(cy), d: r2(d), shade: monogramShadeIndex(name, 4),
        label: { role: 'monogram', text, lines: [text], fontKey: 'playfair700', size: r2(size), ls: r2(0.04 * size), lineHeight: r2(lh), x: r2(cx - tw / 2), y: r2(cy - lh / 2), w: r2(tw), h: r2(lh) },
      };
    };

    const out = { kind: 'DossierCastGrid', layout, W, H, s, margins: { x: r2(F.mx), y: r2(my) }, kicker, title, rule, source, labels, stage: { top: r2(stageTop), bottom: r2(stageBottom) } };

    if (layout === 'grid') {
      const gap = (n >= 5 ? 24 : n === 4 ? 36 : 48) * s;
      const cardW = Math.min(440 * s, (sw - gap * (n - 1)) / n);
      const rowW = n * cardW + (n - 1) * gap;
      const rowX = x0 + (sw - rowW) / 2;
      // Text stacks per member (relative to the text top).
      const stacks = members.map((m, i) => {
        const what = `member ${i}`;
        const name = fit(`${what} name`, m.name, { font: 'playfair700', start: 40 * s, min: ess, maxW: cardW, maxLines: 2 });
        const role = m.role ? fit(`${what} role`, m.role, { font: 'garamond400i', start: ess, maxW: cardW, maxLines: 2 }) : null;
        const fact = m.keyFact ? fit(`${what} keyFact`, m.keyFact, { font: 'garamond400', start: ess, maxW: cardW, maxLines: 3 }) : null;
        const st = m.status ? badge(`${what} status`, m.status.label, ess, cardW, s) : null;
        let h = 22 * s;
        const pos = {};
        pos.name = h; h += name.h;
        if (role) { h += 8 * s; pos.role = h; h += role.h; }
        h += 14 * s; pos.rule = h; h += 1 * s;
        if (fact) { h += 14 * s; pos.fact = h; h += fact.h; }
        if (st) { h += 18 * s; pos.badge = h; h += st.h; }
        return { name, role, fact, st, pos, h };
      });
      const textH = Math.max(...stacks.map((t) => t.h));
      const portraitH = Math.min(Math.round(cardW * 1.25), 400 * s, avail - textH);
      const minPortrait = (L.min_portrait_px_at_1080 ?? 150) * s;
      if (portraitH < minPortrait - 1e-6) {
        throw new LimitError(`DossierCastGrid cast does not fit: ${n} cards leave a ${Math.round(portraitH / s)}px portrait (< ${Math.round(minPortrait / s)}px@1080) — shorten the copy or use layout 'sequential'`);
      }
      const blockH = portraitH + textH;
      const top = stageTop + (avail - blockH) / 2;
      const cards = stacks.map((t, i) => {
        const x = rowX + i * (cardW + gap);
        const portrait = { x: r2(x), y: r2(top), w: r2(cardW), h: r2(portraitH) };
        const ty = top + portraitH;
        const idxB = fit(`member ${i} index`, String(i + 1).padStart(2, '0'), { font: 'garamond700', start: ess, maxW: cardW, lsEm: 0.14 });
        const card = {
          x: r2(x), y: r2(top), w: r2(cardW), h: r2(blockH), portrait,
          index: add('index', place(idxB, x + 16 * s, top + 10 * s)),
          name: add('name', place(t.name, x, ty + t.pos.name)),
          role: t.role ? add('role', place(t.role, x, ty + t.pos.role)) : null,
          rule: { x: r2(x), y: r2(ty + t.pos.rule), w: r2(cardW), h: r2(1 * s) },
          fact: t.fact ? add('fact', place(t.fact, x, ty + t.pos.fact)) : null,
          badge: null,
          monogram: monogram(portrait, members[i].name),
        };
        labels.push(card.monogram.label);
        if (t.st) {
          const bx = x;
          const by = ty + t.pos.badge;
          card.badge = { x: r2(bx), y: r2(by), w: t.st.w, h: t.st.h, dot: t.st.dot, padX: t.st.padX, padY: t.st.padY, gap: t.st.gap, tone: members[i].status.tone,
            label: add('status', place(t.st.text, bx + t.st.padX + t.st.dot + t.st.gap, by + t.st.padY)) };
        }
        return card;
      });
      out.grid = { gap: r2(gap), cardW: r2(cardW), portraitH: r2(portraitH), textH: r2(textH), cards };
    } else {
      // Roster row (every last name), then the feature card above it.
      const rb = members.map((m, i) => fit(`member ${i} roster`, lastNameOf(m.name), { font: 'garamond700', start: ess, maxW: sw, lsEm: 0.1, upper: true }));
      const rosterGap = 44 * s;
      const rosterW = rb.reduce((a, b) => a + b.w, 0) + rosterGap * (n - 1);
      if (rosterW > sw + 0.5) throw new LimitError(`DossierCastGrid roster (${Math.round(rosterW)}px) is wider than the safe width — shorten the names or use layout 'grid'`);
      const rosterH = Math.max(...rb.map((b) => b.h)) + 12 * s;
      const rosterY = stageBottom - rosterH;
      let rx = x0;
      const roster = rb.map((b) => { const l = add('roster', place(b, rx, rosterY)); rx += b.w + rosterGap; return l; });
      const featureH = Math.min(560 * s, rosterY - 40 * s - stageTop);
      const pw = Math.round(featureH * 0.8);
      const portrait = { x: r2(x0), y: r2(stageTop), w: r2(pw), h: r2(featureH) };
      const colX = x0 + pw + 72 * s;
      const colW = x1 - colX;
      if (featureH < (L.min_portrait_px_at_1080 ?? 150) * s || colW < 480 * s) {
        throw new LimitError(`DossierCastGrid sequential feature card does not fit the stage (${Math.round(featureH / s)}px tall)`);
      }
      const factW = Math.min(colW, 860 * s);
      const feats = members.map((m, i) => {
        const what = `member ${i}`;
        const idx = fit(`${what} index`, `${String(i + 1).padStart(2, '0')} / ${String(n).padStart(2, '0')}`, { font: 'garamond700', start: ess, maxW: colW, lsEm: 0.14 });
        const name = fit(`${what} name`, m.name, { font: 'playfair700', start: 76 * s, min: 48 * s, maxW: colW, maxLines: 2 });
        const role = m.role ? fit(`${what} role`, m.role, { font: 'garamond400i', start: 40 * s, min: ess, maxW: colW, maxLines: 2 }) : null;
        const fact = m.keyFact ? fit(`${what} keyFact`, m.keyFact, { font: 'garamond400', start: 40 * s, min: ess, maxW: factW, maxLines: 4 }) : null;
        const st = m.status ? badge(`${what} status`, m.status.label, 40 * s, colW, s) : null;
        let h = 0;
        const pos = { index: 0 };
        h += idx.h + 12 * s; pos.name = h; h += name.h;
        if (role) { h += 14 * s; pos.role = h; h += role.h; }
        h += 22 * s; pos.rule = h; h += 1 * s;
        if (fact) { h += 22 * s; pos.fact = h; h += fact.h; }
        if (st) { h += 26 * s; pos.badge = h; h += st.h; }
        if (h > featureH + 0.5) throw new LimitError(`DossierCastGrid ${what} column (${Math.round(h / s)}px@1080) is taller than the feature card (${Math.round(featureH / s)}px) — shorten the copy`);
        const cy = stageTop + (featureH - h) / 2;
        const f = {
          index: add('index', place(idx, colX, cy)),
          name: add('name', place(name, colX, cy + pos.name)),
          role: role ? add('role', place(role, colX, cy + pos.role)) : null,
          rule: { x: r2(colX), y: r2(cy + pos.rule), w: r2(factW), h: r2(1 * s) },
          fact: fact ? add('fact', place(fact, colX, cy + pos.fact)) : null,
          badge: null,
          monogram: monogram(portrait, m.name),
        };
        labels.push(f.monogram.label);
        if (st) {
          const by = cy + pos.badge;
          f.badge = { x: r2(colX), y: r2(by), w: st.w, h: st.h, dot: st.dot, padX: st.padX, padY: st.padY, gap: st.gap, tone: m.status.tone,
            label: add('status', place(st.text, colX + st.padX + st.dot + st.gap, by + st.padY)) };
        }
        return f;
      });
      out.sequential = { portrait, colX: r2(colX), colW: r2(colW), features: feats, roster, rosterY: r2(rosterY), rosterH: r2(rosterH) };
    }
    assertInside('DossierCastGrid', labels, F);
    return out;
  }

  // ---------------------------------------------------------------
  // PrimaryArtifactCard
  // ---------------------------------------------------------------
  function artifactGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, sw, my, ess, cred } = F;
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };
    const variant = props.variant;
    if (!['tweet', 'email', 'headline', 'court_filing'].includes(variant)) throw new LimitError(`PrimaryArtifactCard variant must be tweet | email | headline | court_filing`);
    const text = normalizeArtifactText(props.text);
    if (!text.trim()) throw new LimitError(`PrimaryArtifactCard text is empty`);
    let range = null;
    if (props.highlightPhrase) {
      range = findPhraseRange(text, normalizeArtifactText(props.highlightPhrase), props.highlightOccurrence ?? 0);
      if (!range) throw new LimitError(`PrimaryArtifactCard highlightPhrase ${JSON.stringify(props.highlightPhrase)} (occurrence ${props.highlightOccurrence ?? 0}) is not in the artifact text — a highlight is never guessed`);
    }
    // Attribution band: gold dash + one upper-case line (credit floor).
    const dashW = 28 * s;
    const srcB = fit('source', props.source ?? '', { font: 'garamond700', start: cred, maxW: sw - dashW - 14 * s, lsEm: 0.12, upper: true });
    const source = add('attribution', place(srcB, x0 + dashW + 14 * s, H - my - srcB.h), { attribution: true });
    const dash = { x: r2(x0), y: r2(source.y + source.h / 2 - 1 * s), w: r2(dashW), h: r2(2 * s) };
    const stageTop = my;
    const stageBottom = source.y - 28 * s;
    const stageH = stageBottom - stageTop;

    // Card content is built at (0,0) and shifted into the stage.
    const parts = [];
    const put = (role, b, x, y, extra = {}) => { const l = { role, ...b, x, y, ...extra }; parts.push(l); return l; };
    const rules = [];
    const boxes = {};
    let cardW;
    let cardH;
    if (variant === 'tweet') {
      cardW = 1120 * s;
      const padX = 64 * s;
      const inner = cardW - 2 * padX;
      let y = 56 * s;
      const av = 96 * s;
      const name = fit('authorName', props.authorName ?? 'Unknown', { font: 'garamond700', start: 40 * s, min: ess, maxW: inner - av - 22 * s - (props.verified ? 44 * s : 0) });
      const handle = props.authorHandle ? fit('authorHandle', props.authorHandle, { font: 'garamond400', start: ess, maxW: inner - av - 22 * s }) : null;
      const headH = Math.max(av, name.h + (handle ? 2 * s + handle.h : 0));
      boxes.avatar = { x: padX, y, w: av, h: av };
      const hx = padX + av + 22 * s;
      const hy = y + (headH - (name.h + (handle ? 2 * s + handle.h : 0))) / 2;
      put('author', name, hx, hy);
      if (props.verified) boxes.verified = { x: hx + name.w + 10 * s, y: hy + (name.h - 34 * s) / 2, w: 34 * s, h: 34 * s };
      if (handle) put('handle', handle, hx, hy + name.h + 2 * s);
      const avText = initialsOf(props.authorName ?? 'Unknown');
      const avSize = ess;
      const avW = measureText(avText, 'playfair700', avSize);
      put('avatar-initials', { text: avText, lines: [avText], fontKey: 'playfair700', size: r2(avSize), ls: 0, lineHeight: r2(avSize * LH('playfair700')), w: r2(avW), h: r2(avSize * LH('playfair700')) }, padX + (av - avW) / 2, y + (av - avSize * LH('playfair700')) / 2);
      y += headH + 34 * s;
      const body = fit('text', text, { font: 'garamond400', start: 52 * s, min: 40 * s, maxW: inner, maxLines: L.tweet_max_lines ?? 7 });
      put('body', body, padX, y);
      y += body.h;
      if (props.timestamp) { y += 30 * s; const t = fit('timestamp', props.timestamp, { font: 'garamond400', start: ess, maxW: inner }); put('timestamp', t, padX, y); y += t.h; }
      const mk = props.metrics ? [['replies', 'Replies'], ['reposts', 'Reposts'], ['likes', 'Likes']].filter(([k]) => props.metrics[k]) : [];
      if (mk.length) {
        y += 24 * s;
        rules.push({ x: padX, y, w: inner, h: 1 * s });
        y += 24 * s;
        let mx = padX;
        let mh = 0;
        for (const [k, lab] of mk) {
          const b = fit(`metrics.${k}`, `${props.metrics[k]} ${lab}`, { font: 'garamond400', start: ess, maxW: inner });
          put('metric', b, mx, y, { strong: String(props.metrics[k]).length });
          mx += b.w + 48 * s;
          mh = Math.max(mh, b.h);
        }
        if (mx - 48 * s > padX + inner + 0.5) throw new LimitError(`PrimaryArtifactCard tweet metrics row is wider than the card`);
        y += mh;
      }
      cardH = y + 44 * s;
    } else if (variant === 'email') {
      cardW = 1320 * s;
      const padX = 64 * s;
      const inner = cardW - 2 * padX;
      let y = 44 * s;
      let stamp = null;
      if (props.exhibitLabel) stamp = badge('exhibitLabel', props.exhibitLabel, ess, 420 * s, s, false);
      const head = fit('email header', 'Email message', { font: 'garamond700', start: ess, maxW: inner - (stamp ? stamp.w + 40 * s : 0), lsEm: 0.2, upper: true });
      put('kicker', head, padX, y);
      if (stamp) {
        boxes.stamp = { x: cardW - 48 * s - stamp.w, y: 30 * s, w: stamp.w, h: stamp.h, lines: 1 };
        put('stamp', stamp.text, boxes.stamp.x + stamp.padX, boxes.stamp.y + stamp.padY);
      }
      y += Math.max(head.h, stamp ? stamp.h - (44 - 30) * s : 0) + 14 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 8 * s;
      const labW = 220 * s;
      for (const [k, lab, big] of [['from', 'From'], ['to', 'To'], ['cc', 'Cc'], ['timestamp', 'Sent'], ['subject', 'Subject', true]]) {
        if (!props[k]) continue;
        y += 10 * s;
        const lb = fit(`${k} label`, lab, { font: 'garamond700', start: ess, maxW: labW, lsEm: 0.12, upper: true });
        const vb = fit(k, props[k], big
          ? { font: 'playfair700', start: 40 * s, min: ess, maxW: inner - labW - 24 * s, maxLines: 2 }
          : { font: 'garamond400', start: ess, maxW: inner - labW - 24 * s, maxLines: 2 });
        put('field-label', lb, padX, y + (big ? (40 * s * LH('playfair700') - lb.h) / 2 : 0));
        put(big ? 'subject' : 'field', vb, padX + labW + 24 * s, y);
        y += Math.max(lb.h, vb.h) + 10 * s;
      }
      y += 8 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 34 * s;
      const body = fit('text', text, { font: 'garamond400', start: 40 * s, min: ess, maxW: inner, maxLines: L.email_max_lines ?? 9 });
      put('body', body, padX, y);
      y += body.h;
      cardH = y + 56 * s;
    } else if (variant === 'headline') {
      cardW = 1400 * s;
      const padX = 84 * s;
      const inner = cardW - 2 * padX;
      let y = 52 * s;
      const pub = fit('publication', props.publication ?? 'The Publication', { font: 'playfair900', start: 52 * s, min: 40 * s, maxW: inner });
      put('publication', pub, padX + (inner - pub.w) / 2, y, { align: 'center' });
      y += pub.h + 18 * s;
      rules.push({ x: padX, y, w: inner, h: 3 * s });
      y += 3 * s + 4 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 1 * s + 12 * s;
      const sec = props.section ? fit('section', props.section, { font: 'garamond700', start: ess, maxW: inner / 2 - 20 * s, lsEm: 0.12, upper: true }) : null;
      const ts = props.timestamp ? fit('timestamp', props.timestamp, { font: 'garamond700', start: ess, maxW: inner / 2 - 20 * s, lsEm: 0.12, upper: true }) : null;
      const rowH = Math.max(sec ? sec.h : 0, ts ? ts.h : 0, ess * LH('garamond700'));
      if (sec) put('section', sec, padX, y);
      if (ts) put('timestamp', ts, padX + inner - ts.w, y, { align: 'right' });
      y += rowH + 12 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 36 * s;
      const body = fit('text', text, { font: 'playfair700', start: 84 * s, min: 52 * s, maxW: inner, maxLines: L.headline_max_lines ?? 3 });
      put('body', body, padX, y);
      y += body.h;
      if (props.dek) { y += 26 * s; const d = fit('dek', props.dek, { font: 'garamond400i', start: 38 * s, min: ess, maxW: inner, maxLines: 3 }); put('dek', d, padX, y); y += d.h; }
      if (props.byline) { y += 28 * s; const b = fit('byline', props.byline, { font: 'garamond700', start: ess, maxW: inner, lsEm: 0.12, upper: true }); put('byline', b, padX, y); y += b.h; }
      cardH = y + 60 * s;
    } else {
      cardW = 1400 * s;
      const marginW = 92 * s;
      const cx = marginW + 44 * s;
      const inner = cardW - cx - 60 * s;
      let y = 44 * s;
      let filed = null;
      if (props.filedDate) {
        const l1 = fit('filed stamp', 'Filed', { font: 'garamond700', start: ess, maxW: 380 * s, lsEm: 0.08, upper: true });
        const l2 = fit('filedDate', props.filedDate, { font: 'garamond700', start: ess, maxW: 380 * s, lsEm: 0.08, upper: true });
        const w = Math.max(l1.w, l2.w) + 32 * s;
        filed = { x: cardW - 44 * s - w, y: 34 * s, w, h: l1.h + l2.h + 16 * s, lines: 2 };
        boxes.filed = filed;
        put('stamp', l1, filed.x + (w - l1.w) / 2, filed.y + 8 * s, { align: 'center' });
        put('stamp', l2, filed.x + (w - l2.w) / 2, filed.y + 8 * s + l1.h, { align: 'center' });
      }
      // The court heading centres in the width left of the FILED stamp.
      const headW = filed ? filed.x - 24 * s - cx : inner;
      const court = fit('court', props.court ?? 'United States District Court', { font: 'garamond700', start: ess, maxW: headW, maxLines: 4, lsEm: 0.03, upper: true });
      put('court', court, cx + (headW - court.w) / 2, y, { align: 'center' });
      y += Math.max(court.h, filed ? filed.y + filed.h - y : 0) + 24 * s;
      const tableTop = y;
      rules.push({ x: cx, y, w: inner, h: 1 * s });
      const leftW = inner * 1.2 / 2.2;
      const rightW = inner - leftW;
      const cap = props.caseCaption ? fit('caseCaption', normalizeArtifactText(props.caseCaption), { font: 'garamond400', start: ess, maxW: leftW - 24 * s, maxLines: 8 }) : null;
      const num = props.caseNumber ? fit('caseNumber', props.caseNumber, { font: 'garamond700', start: ess, maxW: rightW - 28 * s, maxLines: 2 }) : null;
      const doc = props.documentTitle ? fit('documentTitle', props.documentTitle, { font: 'garamond700', start: ess, maxW: rightW - 28 * s, maxLines: 3, lsEm: 0.05, upper: true }) : null;
      const rightH = (num ? num.h : 0) + (num && doc ? 12 * s : 0) + (doc ? doc.h : 0);
      const tableH = Math.max(cap ? cap.h : 0, rightH, ess * LH('garamond400')) + 32 * s;
      if (cap) put('caption', cap, cx, y + 16 * s);
      let ry = y + (tableH - rightH) / 2;
      if (num) { put('case-number', num, cx + leftW + 28 * s, ry); ry += num.h + 12 * s; }
      if (doc) put('document-title', doc, cx + leftW + 28 * s, ry);
      boxes.divider = { x: cx + leftW, y, w: 1 * s, h: tableH };
      y += tableH;
      rules.push({ x: cx, y, w: inner, h: 1 * s });
      boxes.table = { x: cx, y: tableTop, w: inner, h: tableH };
      y += 26 * s;
      const pitch = 52 * s;
      const body = fit('text', text, { font: 'garamond400', start: ess, maxW: inner, maxLines: L.filing_max_lines ?? 7, lineHeight: pitch });
      put('body', body, cx, y);
      body.lines.forEach((_, i) => {
        const t = String(i + 1);
        const tw = measureText(t, 'garamond400', ess);
        put('line-number', { text: t, lines: [t], fontKey: 'garamond400', size: r2(ess), ls: 0, lineHeight: r2(pitch), w: r2(tw), h: r2(pitch) }, marginW - 16 * s - tw, y + i * pitch, { align: 'right' });
      });
      y += body.h;
      if (props.pageLabel) { y += 24 * s; const p = fit('pageLabel', props.pageLabel, { font: 'garamond400', start: ess, maxW: inner }); put('page-label', p, cx + (inner - p.w) / 2, y, { align: 'center' }); y += p.h; }
      if (props.exhibitLabel) {
        const st = badge('exhibitLabel', props.exhibitLabel, ess, 420 * s, s, false);
        y += 24 * s;
        boxes.stamp = { x: cardW - 48 * s - st.w, y, w: st.w, h: st.h, lines: 1 };
        put('stamp', st.text, boxes.stamp.x + st.padX, y + st.padY);
        y += st.h;
      }
      boxes.margin = { x: 0, y: 0, w: marginW, h: 0 };
      cardH = y + 30 * s;
      boxes.margin.h = cardH;
    }

    // The slow 3D drift scales the card up to 1.03 and tilts it: the
    // card at 1.04x must still sit inside the stage.
    if (cardW * 1.04 > sw + 0.5 || cardH * 1.04 > stageH + 0.5) {
      throw new LimitError(`PrimaryArtifactCard ${variant} card (${Math.round(cardW / s)}x${Math.round(cardH / s)}px@1080) does not fit the stage (${Math.round(sw / s)}x${Math.round(stageH / s)}) — shorten the artifact text`);
    }
    const ox = x0 + (sw - cardW) / 2;
    const oy = stageTop + (stageH - cardH) / 2;
    const shift = (b) => ({ ...b, x: r2(b.x + ox), y: r2(b.y + oy), w: r2(b.w), h: r2(b.h) });
    const card = { x: r2(ox), y: r2(oy), w: r2(cardW), h: r2(cardH) };
    const shifted = parts.map((p) => add(p.role, shift(p)));
    const out = {
      kind: 'PrimaryArtifactCard', variant, W, H, s, text, range,
      card, source, dash,
      parts: shifted,
      rules: rules.map(shift),
      boxes: Object.fromEntries(Object.entries(boxes).map(([k, b]) => [k, { ...shift(b), ...(b.lines ? { lines: b.lines } : {}) }])),
      labels,
      stage: { top: r2(stageTop), bottom: r2(stageBottom) },
    };
    assertInside('PrimaryArtifactCard', labels, F);
    return out;
  }

  function assertInside(tpl, labels, F) {
    const m = G.safe_margin_px_at_1080 * F.s;
    for (const l of labels) {
      if (l.x < m - 0.5 || l.y < m - 0.5 || l.x + l.w > F.W - m + 0.5 || l.y + l.h > F.H - m + 0.5) {
        throw new LimitError(`${tpl} ${l.role} ${JSON.stringify(l.text.slice(0, 32))} sits outside the ${G.safe_margin_px_at_1080}px@1080 safe area`);
      }
    }
  }

  return { dossierGeometry, artifactGeometry };
}
