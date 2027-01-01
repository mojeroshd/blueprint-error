/**
 * CodeSpecTerminal.tsx
 * Editorial technical window for code, database records, engineering specs,
 * standards excerpts and terminal logs.
 * 1920x1080 @ 30fps. Depends only on react, remotion and zod (no new
 * package), plus the frozen format's own theme and layout modules.
 *
 * Integrated into the frozen format (owner order 2027-01-01, second
 * storytelling set) as the registered shot template `CodeSpecTerminal`
 * (src/templates.tsx): agents pick it when the evidence is a code line, a
 * config flag, a spec / standard clause, a database record or a terminal
 * log, shown verbatim with the spoken token marked.
 *
 * - Rows have a fixed line height, so the line spotlight, the scroll and
 *   the annotation leader all derive from row indices, never measured
 *   pixels. A highlight's `match` is an exact substring of its line
 *   (findCodeMatch: no case folding, no fuzzy match — never guessed).
 * - Typography (owner order 2027-01-01 07:36 EST): code rows and line
 *   numbers are set in the bundled IBM Plex Mono 400 (SIL OFL 1.1,
 *   ./fonts/, face `plexmono400` in fonts.json / FONT_CSS) at the 36 px
 *   floor — never EB Garamond. ./font-loader.ts loads it as a local
 *   FontFace and holds the render with delayRender until it is in
 *   document.fonts; layout measures the same hash-pinned file
 *   (font-metrics.json), so the painted row is the measured row. Every
 *   editorial text here (kicker, window title, annotation, source) stays
 *   Playfair Display / EB Garamond. Leading indentation is a column stop
 *   (one mono space per column, tab = 4), painted as a left offset; a
 *   line wider than the code column refuses at layout (never clipped).
 * - Theme: CODE_THEME (and its syntax inks) is wired to the WARM UNIFIED
 *   tokens of ../../theme.ts via ./story-palette.ts. No hard-coded hex,
 *   rgba or font family. The owner file's teal tone paints MUTED.
 * - Geometry: window, title bar, gutter, rows, annotations, kicker and
 *   source come from the shared story geometry (./story-geometry.mjs
 *   through ../../layout.mjs), the boxes layout registers and judges.
 * - RULES S06: the excerpt is real and cited (props.source, required):
 *   a real code / spec / standard / log excerpt, never invented code or
 *   a mock screenshot presented as the record.
 */
import React from 'react';
import {AbsoluteFill, interpolate, interpolateColors, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {z} from 'zod';
import {FONT_CSS} from '../../theme';
import {codeGeometry} from '../../layout.mjs';
import {codeHighlightState, codeScrollAt, splitCodeTokens, tokenizeCodeLine} from './story-geometry.mjs';
import {STORY_TOKENS as T, alpha, storyTone, storyToneText} from './story-palette';
import {EASE, stagger} from './motion';
import {MONO_FONT_KEY, useMonoFont} from './font-loader';

/* ------------------------------------------------------------------ */
/* Theme (WARM UNIFIED tokens)                                          */
/* ------------------------------------------------------------------ */

export const CODE_THEME = {
  bg: T.CHARCOAL,
  window: T.PLATE_BG,
  titlebar: alpha(T.INK, 0.05),
  text: T.INK,
  textMuted: T.MUTED,
  textFaint: T.TEXT_FAINT,
  gold: T.GOLD,
  crimson: T.CRIMSON,
  crimsonText: T.CRIMSON_TEXT,
  hairline: alpha(T.INK, 0.12),
  syntax: {
    plain: alpha(T.INK, 0.9),
    keyword: T.GOLD,
    string: T.MUTED,
    number: alpha(T.GOLD, 0.82),
    literal: T.CRIMSON_TEXT,
    key: T.INK,
    fn: alpha(T.INK, 0.82),
    comment: T.TEXT_FAINT,
    punct: alpha(T.INK, 0.55),
    prompt: T.GOLD,
    specKey: T.MUTED,
  } as Record<string, string>,
  display: T.SERIF_DISPLAY,
  body: T.SERIF_TEXT,
} as const;

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ------------------------------------------------------------------ */
/* Props                                                               */
/* ------------------------------------------------------------------ */

export const codeLanguageSchema = z.enum(['rust', 'python', 'typescript', 'c', 'json', 'sql', 'yaml', 'spec', 'shell', 'plain']);
export const codeToneSchema = z.enum(['gold', 'teal', 'crimson']);

export const codeHighlightSchema = z.object({
  /** Line number as displayed (respects firstLineNumber). */
  line: z.number().int(),
  fromFrame: z.number().int().min(0),
  toFrame: z.number().int().min(0).optional(),
  /** Exact substring of that line to mark, e.g. "true". */
  match: z.string().optional(),
  tone: codeToneSchema.optional(),
  annotation: z.object({label: z.string().optional(), title: z.string(), body: z.string().optional()}).optional(),
});

export const codeSpecTerminalSchema = z.object({
  kicker: z.string().optional(),
  windowTitle: z.string(),
  variant: z.enum(['editor', 'terminal', 'spec']).optional(),
  language: codeLanguageSchema,
  code: z.string(),
  firstLineNumber: z.number().int().optional(),
  highlights: z.array(codeHighlightSchema).optional(),
  reveal: z.enum(['all', 'lines']).optional(),
  startFrame: z.number().int().min(0).optional(),
  lineRevealFrames: z.number().int().positive().optional(),
  maxVisibleLines: z.number().int().min(4).max(18).optional(),
  grainOpacity: z.number().min(0).max(1).optional(),
  source: z.string().optional(),
});

export type CodeLanguage = z.infer<typeof codeLanguageSchema>;
export type CodeTone = z.infer<typeof codeToneSchema>;
export type CodeHighlight = z.infer<typeof codeHighlightSchema>;
export type CodeSpecTerminalProps = z.infer<typeof codeSpecTerminalSchema> & {
  /** Precomputed geometry (the shot template passes layout's own). */
  geometry?: any;
};

type Label = {
  role: string; text: string; lines: string[]; fontKey: string; size: number; ls: number;
  lineHeight: number; x: number; y: number; w: number; h: number; align?: 'left' | 'center' | 'right';
};

/** Paints one measured label: one block per measured line, no re-wrap. */
const Lines: React.FC<{l: Label; color: string; dx?: number; dy?: number; style?: React.CSSProperties}> = ({l, color, dx = 0, dy = 0, style}) => (
  <div
    style={{
      position: 'absolute', left: l.x - dx, top: l.y - dy, width: l.w, height: l.h,
      ...FONT_CSS[l.fontKey], fontSize: l.size, letterSpacing: l.ls, lineHeight: `${l.lineHeight}px`,
      color, whiteSpace: 'pre', textAlign: l.align ?? 'left', ...style,
    }}
  >
    {l.lines.map((ln, i) => (
      <div key={i} style={{height: l.lineHeight}}>{ln}</div>
    ))}
  </div>
);

const FilmGrain: React.FC<{opacity: number}> = ({opacity}) => {
  const frame = useCurrentFrame();
  const id = 'cst-grain-' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
  if (opacity <= 0) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', opacity, mixBlendMode: 'overlay'}}>
      <svg width="100%" height="100%">
        <filter id={id}>
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={Math.floor(frame / 2) % 997} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter={`url(#${id})`} />
      </svg>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* Component                                                           */
/* ------------------------------------------------------------------ */

export const CodeSpecTerminal: React.FC<CodeSpecTerminalProps> = (props) => {
  const {variant = 'editor', language, reveal = 'lines', startFrame = 8, lineRevealFrames = 3, grainOpacity = 0.08} = props;
  useMonoFont();
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const MONO = FONT_CSS[MONO_FONT_KEY];
  const g = React.useMemo(
    () => props.geometry ?? codeGeometry(props, {width, height}),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.geometry, width, height, JSON.stringify(props)],
  );
  const s = g.s;
  const win = g.window;
  const LH = win.lh;
  const n = g.rows.length;
  const V = win.visible;
  const hls = g.highlights;

  const state = codeHighlightState(props.highlights ?? [], frame);
  const active = state.active >= 0 ? hls[state.active] : null;
  const activeIn = active ? spring({frame: frame - active.from, fps, config: {damping: 200}, durationInFrames: 16}) : 0;
  const scrollT = state.last >= 0 ? spring({frame: frame - hls[state.last].from, fps, config: {damping: 200}, durationInFrames: 22}) : 0;
  const scroll = codeScrollAt(g.rowsOf, n, V, state, scrollT);

  const enter = spring({frame, fps, config: {damping: 200}, durationInFrames: 26});
  const push = interpolate(frame, [0, durationInFrames], [0.98, 1.02], clamp);
  const tone = storyTone(active?.tone, CODE_THEME.gold);
  const toneText = storyToneText(active?.tone, CODE_THEME.gold);

  const rows = g.rows.map((r: any, i: number) => {
    const at = startFrame + stagger(i, lineRevealFrames);
    const shown = reveal === 'all' ? 1 : interpolate(frame, [at, at + 6], [0, 1], clamp);
    const isActive = active !== null && i === active.row;
    const rowFocus = isActive ? activeIn : 0;
    const dim = active !== null && !isActive ? 1 - 0.58 * activeIn : 1;
    let toks: Array<{text: string; kind: string; inMatch: boolean}> = tokenizeCodeLine(r.text, language, variant).map((t: any) => ({...t, inMatch: false}));
    let matchP = 0;
    if (isActive && active.range) {
      toks = splitCodeTokens(toks, active.range[0], active.range[1]);
      matchP = interpolate(frame, [active.from + 8, active.from + 24], [0, 1], {...clamp, easing: EASE.GLIDE});
    }
    const num = String(r.n);
    return (
      <div
        key={i}
        data-code-row={r.n}
        data-active={isActive ? '1' : '0'}
        style={{
          position: 'absolute', left: 0, top: i * LH, width: win.w, height: LH,
          opacity: shown * dim, transform: `translateX(${(1 - shown) * 12 * s}px)`,
          backgroundImage: isActive ? `linear-gradient(90deg, ${alpha(tone, 0.18)}, ${alpha(tone, 0.07)})` : undefined,
          backgroundRepeat: 'no-repeat', backgroundSize: `${rowFocus * 100}% 100%`,
        }}
      >
        <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: 4 * s, backgroundColor: tone, opacity: rowFocus}} />
        <div style={{position: 'absolute', left: 0, top: 0, width: win.gutW - 26 * s, height: LH, textAlign: 'right', ...MONO, fontSize: win.fs, lineHeight: `${LH}px`, color: isActive ? toneText : CODE_THEME.textFaint, whiteSpace: 'pre'}}>
          {num}
        </div>
        <div style={{position: 'absolute', left: win.gutW + r.indentPx, top: 0, height: LH, ...MONO, fontSize: win.fs, lineHeight: `${LH}px`, whiteSpace: 'pre'}}>
          {toks.map((t, j) => {
            const base = CODE_THEME.syntax[t.kind] ?? CODE_THEME.syntax.plain;
            const italic = t.kind === 'comment' ? 'italic' : undefined;
            if (!t.inMatch) return <span key={j} style={{color: base, fontStyle: italic}}>{t.text}</span>;
            return (
              <span
                key={j}
                data-code-match="1"
                style={{
                  color: interpolateColors(matchP, [0.3, 0.8], [base, CODE_THEME.bg]),
                  backgroundImage: `linear-gradient(${tone}, ${tone})`,
                  backgroundRepeat: 'no-repeat', backgroundSize: `${matchP * 100}% 100%`, fontStyle: italic,
                }}
              >
                {t.text}
              </span>
            );
          })}
        </div>
      </div>
    );
  });

  const tb = g.titlebar;
  const annotation = active && active.box ? active : null;
  const rowCenterY = annotation ? win.tb + win.padY + (annotation.row - scroll) * LH + LH / 2 : 0;
  const titleLabels = g.labels.filter((l: any) => ['spec-label', 'badge', 'window-title'].includes(l.role));

  return (
    <AbsoluteFill style={{backgroundColor: CODE_THEME.bg}}>
      <AbsoluteFill style={{background: `radial-gradient(ellipse 65% 60% at 45% 50%, ${alpha(T.GOLD, 0.06)} 0%, ${alpha(T.CHARCOAL, 0)} 70%)`}} />
      {g.kicker ? <Lines l={g.kicker} color={CODE_THEME.gold} style={{opacity: enter}} /> : null}
      <div
        data-code-window="1"
        style={{
          position: 'absolute', left: win.x, top: win.y, width: win.w, height: win.h,
          backgroundColor: CODE_THEME.window, borderRadius: variant === 'spec' ? 2 : 14 * s,
          outline: `1px solid ${CODE_THEME.hairline}`, boxShadow: `0 ${40 * s}px ${90 * s}px ${alpha(T.CHARCOAL, 0.7)}`,
          overflow: 'hidden', opacity: enter,
          transform: `translateY(${(1 - enter) * 40 * s}px) scale(${push})`, transformOrigin: '50% 50%',
        }}
      >
        <div style={{position: 'absolute', left: 0, top: 0, width: win.w, height: win.tb, backgroundColor: CODE_THEME.titlebar, borderBottom: `1px solid ${CODE_THEME.hairline}`}} />
        {tb.lead ? null : (
          [0, 1, 2].map((i) => (
            <div key={i} style={{position: 'absolute', left: tb.pad + i * (tb.dots.d + tb.dots.gap), top: (win.tb - tb.dots.d) / 2, width: tb.dots.d, height: tb.dots.d, boxSizing: 'border-box', borderRadius: '50%', border: `1.5px solid ${CODE_THEME.textFaint}`}} />
          ))
        )}
        <div style={{position: 'absolute', left: tb.badge.x - win.x, top: tb.badge.y - win.y, width: tb.badge.w, height: tb.badge.h, boxSizing: 'border-box', border: `1px solid ${CODE_THEME.hairline}`, borderRadius: 4}} />
        {titleLabels.map((l: Label, i: number) => (
          <Lines key={i} l={l} dx={win.x} dy={win.y} color={l.role === 'window-title' ? CODE_THEME.textMuted : l.role === 'spec-label' ? CODE_THEME.gold : CODE_THEME.textFaint} />
        ))}
        <div style={{position: 'absolute', left: 0, top: win.tb, width: win.w, height: win.bodyH, overflow: 'hidden'}}>
          <div style={{position: 'absolute', left: 0, right: 0, top: win.padY, transform: `translateY(${-scroll * LH}px)`}}>{rows}</div>
          {n > V ? (
            <>
              <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 30 * s, background: `linear-gradient(${CODE_THEME.window}, ${alpha(T.CHARCOAL, 0)})`}} />
              <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 30 * s, background: `linear-gradient(${alpha(T.CHARCOAL, 0)}, ${CODE_THEME.window})`}} />
            </>
          ) : null}
        </div>
      </div>
      {annotation ? (
        <div data-code-annotation={annotation.k} style={{position: 'absolute', inset: 0}}>
          <svg width={annotation.leader.gap + 20 * s} height={win.h} style={{position: 'absolute', left: win.x + win.w - 10 * s, top: win.y, overflow: 'visible'}}>
            <path
              d={`M${10 * s} ${rowCenterY} H${annotation.leader.gap * 0.5} V${annotation.leader.top + 36 * s} H${annotation.leader.gap + 10 * s}`}
              fill="none" stroke={tone} strokeWidth={1.5} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - activeIn}
            />
            <circle cx={10 * s} cy={rowCenterY} r={5 * s} fill={tone} opacity={activeIn} />
          </svg>
          <div style={{position: 'absolute', inset: 0, opacity: interpolate(frame, [annotation.from + 6, annotation.from + 20], [0, 1], clamp), transform: `translateX(${(1 - activeIn) * 20 * s}px)`}}>
            <div style={{position: 'absolute', left: annotation.box.x, top: annotation.box.y, width: annotation.box.w, height: annotation.box.h, boxSizing: 'border-box', backgroundColor: CODE_THEME.window, borderLeft: `${3 * s}px solid ${tone}`, outline: `1px solid ${CODE_THEME.hairline}`}} />
            {annotation.label ? <Lines l={annotation.label} color={toneText} /> : null}
            <Lines l={annotation.title} color={CODE_THEME.text} />
            {annotation.body ? <Lines l={annotation.body} color={CODE_THEME.textMuted} /> : null}
          </div>
        </div>
      ) : null}
      {g.source ? <Lines l={g.source} color={CODE_THEME.textFaint} style={{opacity: enter}} /> : null}
      <AbsoluteFill style={{background: `radial-gradient(ellipse 85% 85% at 50% 50%, ${alpha(T.CHARCOAL, 0)} 58%, ${alpha(T.CHARCOAL, 0.6)} 100%)`, pointerEvents: 'none'}} />
      <FilmGrain opacity={grainOpacity} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* Sample props (a real, cited excerpt — RULES S06)                    */
/* ------------------------------------------------------------------ */

/** OpenSSL 1.0.1f (git tag OpenSSL_1_0_1f), ssl/t1_lib.c lines
 * 2562-2564, tls1_process_heartbeat (Heartbleed, CVE-2014-0160) —
 * verbatim, tabs included, verified against
 * raw.githubusercontent.com/openssl/openssl/OpenSSL_1_0_1f/ssl/t1_lib.c
 * (the DTLS twin is ssl/d1_both.c lines 1463-1465,
 * dtls1_process_heartbeat). The comment above them (line 2561, "Read
 * type and payload length first") is 39 mono characters — wider than the
 * annotated code column at the 36 px floor, so it is not excerpted
 * (layout refuses it; never clipped). `payload` is later the memcpy
 * length with no check against the record length (line 2586). */
export const codeSpecTerminalDefaultProps: CodeSpecTerminalProps = {
  kicker: 'The missing bounds check',
  windowTitle: 'ssl/t1_lib.c, tls1_process_heartbeat',
  variant: 'editor',
  language: 'c',
  code: '\thbtype = *p++;\n\tn2s(p, payload);\n\tpl = p;',
  firstLineNumber: 2562,
  highlights: [
    {line: 2563, fromFrame: 60, toFrame: 150, match: 'payload', tone: 'gold', annotation: {label: 'Length', title: 'Taken on trust', body: 'The requested length is read from the message itself.'}},
    {line: 2564, fromFrame: 150, match: 'pl = p;', tone: 'crimson', annotation: {label: 'Pointer', title: 'Never checked', body: 'memcpy later copies payload bytes from here.'}},
  ],
  reveal: 'lines',
  startFrame: 10,
  lineRevealFrames: 3,
  grainOpacity: 0.08,
  source: 'Source: OpenSSL 1.0.1f, ssl/t1_lib.c lines 2562–2564 (CVE-2014-0160)',
};

export default CodeSpecTerminal;
