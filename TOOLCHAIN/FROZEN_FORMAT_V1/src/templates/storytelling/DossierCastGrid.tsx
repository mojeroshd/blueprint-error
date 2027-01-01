/**
 * DossierCastGrid.tsx
 * Broadcast-grade documentary "cast / dossier" template for Remotion.
 * 1920x1080 @ 30fps. Depends only on react, remotion and zod (no new
 * package), plus the frozen format's own theme and layout modules.
 *
 * Integrated into the frozen format (owner order 2027-01-01) as the
 * registered shot template `DossierCastGrid` (src/templates.tsx): agents
 * pick it for a people / cast breakdown (2..5 named people, each with a
 * role, one key fact and an optional status badge).
 *
 * - Theme: DOSSIER_THEME is wired to the WARM UNIFIED tokens of
 *   ../../theme.ts (via ./story-palette.ts): GOLD, INK, MUTED, CHARCOAL,
 *   the channel crimson, FONT_CSS Playfair Display / EB Garamond. No
 *   hard-coded hex, rgba or font family; derived tints are alphas of
 *   those tokens. Portraits pass through GRADE_FILTER only (the grade is
 *   baked into the assets; no second grade on top).
 * - Geometry: every box and every wrapped line comes from the shared
 *   story geometry (./story-geometry.mjs through ../../layout.mjs), the
 *   same boxes layout.mjs registers and judges (phone floors, 64 px
 *   safe margin, fail-closed fit). Lines are painted as measured.
 * - Portraits: `photoSrc` is optional. Omitted, or failing to load, the
 *   card paints a deterministic monogram: initials from the name and a
 *   background shade picked by a stable FNV-1a hash of the name (no
 *   randomness, no clock). Remotion's <Img> holds a delayRender handle
 *   until the image loads and releases it on unmount; with maxRetries=0
 *   and an onError handler, the first error flips component state to the
 *   monogram, which unmounts the <Img> and releases the handle — a
 *   missing or broken portrait never hangs or cancels the render.
 * - Spotlight: timed cues [{fromFrame, index|null}] (pure helpers
 *   resolveCue / cueEmphasis in ./story-geometry.mjs), spring-smoothed.
 *
 * Register standalone:
 *   <Composition
 *     id="DossierCastGrid"
 *     component={DossierCastGrid}
 *     schema={dossierCastGridSchema}
 *     defaultProps={dossierCastGridDefaultProps}
 *     width={1920} height={1080} fps={30} durationInFrames={270}
 *   />
 */
import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {z} from 'zod';
import {FONT_CSS} from '../../theme';
import {dossierGeometry} from '../../layout.mjs';
import {cueEmphasis, effectiveCues, resolveCue} from './story-geometry.mjs';
import {STORY_TOKENS as T, alpha} from './story-palette';

/* ------------------------------------------------------------------ */
/* Theme (WARM UNIFIED tokens)                                          */
/* ------------------------------------------------------------------ */

export const DOSSIER_THEME = {
  bg: T.CHARCOAL,
  raised: alpha(T.INK, 0.05),
  text: T.INK,
  textMuted: T.MUTED,
  textFaint: alpha(T.INK, 0.5),
  gold: T.GOLD,
  crimson: T.CRIMSON,
  hairline: alpha(T.INK, 0.16),
  hairlineStrong: alpha(T.INK, 0.3),
  display: T.SERIF_DISPLAY,
  body: T.SERIF_TEXT,
  /** Monogram disc shades (picked by a stable hash of the name). */
  monogramShades: [alpha(T.GOLD, 0.1), alpha(T.INK, 0.07), alpha(T.MUTED, 0.1), alpha(T.GOLD, 0.16)],
} as const;

const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);

/* ------------------------------------------------------------------ */
/* Props                                                               */
/* ------------------------------------------------------------------ */

export const statusToneSchema = z.enum(['crimson', 'gold', 'neutral', 'cream']);

export const castMemberSchema = z.object({
  name: z.string().min(1),
  role: z.string(),
  keyFact: z.string(),
  /** staticFile('...') or a file name the host resolves. Omit for a monogram. */
  photoSrc: z.string().optional(),
  status: z
    .object({
      label: z.string(),
      tone: statusToneSchema,
    })
    .optional(),
});

/** From `fromFrame` on, `index` is the spotlit member (null = nobody, all equal). */
export const spotlightCueSchema = z.object({
  fromFrame: z.number().int().min(0),
  index: z.number().int().min(0).nullable(),
});

export const dossierCastGridSchema = z.object({
  kicker: z.string().optional(),
  title: z.string(),
  members: z.array(castMemberSchema).min(2).max(5),
  /** grid = all side by side; sequential = one large card at a time plus a roster. */
  layout: z.enum(['grid', 'sequential']).optional(),
  /** Static spotlight. Ignored when `spotlight` cues are given. */
  activeIndex: z.number().int().min(0).nullable().optional(),
  /** Timed spotlight changes; transitions are spring-smoothed. */
  spotlight: z.array(spotlightCueSchema).optional(),
  /** Sequential layout without cues: frames each member holds. */
  holdFrames: z.number().int().positive().optional(),
  revealDelay: z.number().int().min(0).optional(),
  staggerFrames: z.number().int().min(0).optional(),
  grainOpacity: z.number().min(0).max(1).optional(),
  source: z.string().optional(),
});

export type StatusTone = z.infer<typeof statusToneSchema>;
export type CastMember = z.infer<typeof castMemberSchema>;
export type SpotlightCue = z.infer<typeof spotlightCueSchema>;
export type DossierCastGridProps = z.infer<typeof dossierCastGridSchema> & {
  /** Precomputed geometry (the shot template passes layout's own). */
  geometry?: any;
};

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const TONES: Record<StatusTone, {fg: string; bg: string; border: string}> = {
  crimson: {fg: T.INK, bg: alpha(T.CRIMSON, 0.28), border: T.CRIMSON},
  gold: {fg: T.GOLD, bg: alpha(T.GOLD, 0.12), border: alpha(T.GOLD, 0.75)},
  neutral: {fg: T.MUTED, bg: alpha(T.INK, 0.05), border: DOSSIER_THEME.hairlineStrong},
  cream: {fg: T.CHARCOAL, bg: T.INK, border: T.INK},
};

type Label = {
  role: string; text: string; lines: string[]; fontKey: string; size: number; ls: number;
  lineHeight: number; x: number; y: number; w: number; h: number; align?: 'left' | 'center' | 'right';
};

/** Paints one measured label: one block per measured line, no re-wrap. */
const Lines: React.FC<{l: Label; color: string; dx?: number; dy?: number; style?: React.CSSProperties}> = ({
  l, color, dx = 0, dy = 0, style,
}) => (
  <div
    style={{
      position: 'absolute',
      left: l.x - dx,
      top: l.y - dy,
      width: l.w,
      height: l.h,
      ...FONT_CSS[l.fontKey],
      fontSize: l.size,
      letterSpacing: l.ls,
      lineHeight: `${l.lineHeight}px`,
      color,
      whiteSpace: 'pre',
      textAlign: l.align ?? 'left',
      ...style,
    }}
  >
    {l.lines.map((ln, i) => (
      <div key={i} style={{height: l.lineHeight}}>{ln}</div>
    ))}
  </div>
);

/* ------------------------------------------------------------------ */
/* Atmosphere                                                          */
/* ------------------------------------------------------------------ */

const FilmGrain: React.FC<{opacity: number}> = ({opacity}) => {
  const frame = useCurrentFrame();
  const id = 'dcg-grain-' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const seed = Math.floor(frame / 2) % 997; // deterministic, changes every 2 frames
  if (opacity <= 0) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', opacity, mixBlendMode: 'overlay'}}>
      <svg width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
        <filter id={id}>
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={seed} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter={`url(#${id})`} />
      </svg>
    </AbsoluteFill>
  );
};

const Backdrop: React.FC = () => (
  <>
    <AbsoluteFill style={{backgroundColor: DOSSIER_THEME.bg}} />
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse 70% 60% at 50% 45%, ${alpha(T.GOLD, 0.07)} 0%, ${alpha(T.CHARCOAL, 0)} 70%)`,
      }}
    />
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse 85% 85% at 50% 50%, ${alpha(T.CHARCOAL, 0)} 55%, ${alpha(T.CHARCOAL, 0.7)} 100%)`,
        pointerEvents: 'none',
      }}
    />
  </>
);

/* ------------------------------------------------------------------ */
/* Portrait with deterministic monogram fallback                       */
/* ------------------------------------------------------------------ */

const Monogram: React.FC<{mono: any; box: any; active: number}> = ({mono, box, active}) => {
  const shade = DOSSIER_THEME.monogramShades[mono.shade % DOSSIER_THEME.monogramShades.length];
  return (
    <AbsoluteFill
      data-monogram={mono.label.text}
      style={{
        background: `radial-gradient(circle at 50% 38%, ${shade} 0%, ${alpha(T.CHARCOAL, 0)} 78%), linear-gradient(${DOSSIER_THEME.raised}, ${DOSSIER_THEME.raised}), ${T.CHARCOAL}`,
      }}
    >
      <div
        style={{
          position: 'absolute',
          left: mono.cx - box.x - mono.d / 2,
          top: mono.cy - box.y - mono.d / 2,
          width: mono.d,
          height: mono.d,
          borderRadius: '50%',
          backgroundColor: shade,
          border: `1px solid ${alpha(T.GOLD, 0.3 + 0.45 * active)}`,
        }}
      />
      <Lines l={mono.label} color={T.GOLD} dx={box.x} dy={box.y} style={{opacity: 0.75 + 0.25 * active}} />
    </AbsoluteFill>
  );
};

const Portrait: React.FC<{src?: string; box: any; mono: any; active: number; clip?: string}> = ({
  src, box, mono, active, clip,
}) => {
  // State flip on the first load error (maxRetries=0): the <Img>
  // unmounts, which releases its delayRender handle, and the
  // deterministic monogram paints instead.
  const [failed, setFailed] = React.useState(false);
  const showImage = Boolean(src) && !failed;
  return (
    <div
      style={{
        position: 'absolute',
        left: box.x,
        top: box.y,
        width: box.w,
        height: box.h,
        overflow: 'hidden',
        backgroundColor: T.CHARCOAL,
        outline: `1px solid ${active > 0.01 ? alpha(T.GOLD, 0.2 + 0.5 * active) : DOSSIER_THEME.hairline}`,
        outlineOffset: -1,
        clipPath: clip,
      }}
    >
      {showImage ? (
        <>
          <Img
            src={src as string}
            maxRetries={0}
            onError={() => setFailed(true)}
            style={{width: '100%', height: '100%', objectFit: 'cover', filter: T.GRADE_FILTER}}
          />
          <AbsoluteFill
            style={{
              background: `linear-gradient(180deg, ${alpha(T.GOLD, 0.06)} 0%, ${alpha(T.CHARCOAL, 0)} 45%, ${alpha(T.CHARCOAL, 0.55)} 100%)`,
            }}
          />
        </>
      ) : (
        <Monogram mono={mono} box={box} active={active} />
      )}
      <div
        style={{
          position: 'absolute', top: 0, left: 0, right: 0, height: 3,
          backgroundColor: T.GOLD, transform: `scaleX(${active})`, transformOrigin: 'left center',
        }}
      />
    </div>
  );
};

const StatusBadge: React.FC<{b: any; progress: number}> = ({b, progress}) => {
  const c = TONES[b.tone as StatusTone] ?? TONES.neutral;
  return (
    <div
      style={{
        position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h,
        opacity: progress,
        transform: `translateY(${(1 - progress) * 8}px) scale(${0.92 + 0.08 * progress})`,
        transformOrigin: `${b.x}px ${b.y + b.h / 2}px`,
      }}
    >
      <div
        style={{
          position: 'absolute', inset: 0, boxSizing: 'border-box',
          border: `1.5px solid ${c.border}`, backgroundColor: c.bg, borderRadius: 3,
        }}
      />
      <div
        style={{
          position: 'absolute', left: b.padX, top: b.h / 2 - b.dot / 2,
          width: b.dot, height: b.dot, borderRadius: '50%', backgroundColor: c.border,
        }}
      />
      <Lines l={b.label} color={c.fg} dx={b.x} dy={b.y} />
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Component                                                           */
/* ------------------------------------------------------------------ */

export const DossierCastGrid: React.FC<DossierCastGridProps> = (props) => {
  const {
    members,
    layout = 'grid',
    holdFrames = 60,
    revealDelay = 14,
    staggerFrames = 7,
    grainOpacity = 0.08,
  } = props;
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const n = members.length;
  const g = React.useMemo(
    () => props.geometry ?? dossierGeometry(props, {width, height}),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.geometry, width, height, JSON.stringify(props)],
  );

  const cues = effectiveCues(props, n);
  const cue = resolveCue(frame, cues);
  const cueT = spring({frame: frame - cue.since, fps, config: {damping: 200}, durationInFrames: 18});

  const head = spring({frame, fps, config: {damping: 200}, durationInFrames: 24});
  const ruleP = interpolate(frame, [6, 40], [0, 1], {...clamp, easing: EASE_IN_OUT});
  const sourceIn = interpolate(frame, [revealDelay + n * staggerFrames + 10, revealDelay + n * staggerFrames + 30], [0, 1], clamp);

  let stage: React.ReactNode;
  if (layout === 'grid' && g.grid) {
    stage = g.grid.cards.map((c: any, i: number) => {
      const m = members[i];
      const delay = revealDelay + i * staggerFrames;
      const reveal = spring({frame: frame - delay, fps, config: {damping: 200, mass: 0.9}, durationInFrames: 26});
      const badge = spring({frame: frame - delay - 16, fps, config: {damping: 16, stiffness: 160}});
      const emphasis = cueEmphasis(cue, i, cueT);
      const active = Math.max(emphasis, 0);
      const dim = Math.max(-emphasis, 0);
      return (
        <div
          key={`${m.name}-${i}`}
          data-cast-card={i}
          style={{
            position: 'absolute', inset: 0,
            opacity: reveal * (1 - dim * 0.55),
            transform: `translateY(${(1 - reveal) * 40}px) scale(${1 + active * 0.03 - dim * 0.02})`,
            transformOrigin: `${c.x + c.w / 2}px ${c.y + c.h * 0.6}px`,
          }}
        >
          <Portrait src={m.photoSrc} box={c.portrait} mono={c.monogram} active={active} clip={`inset(${(1 - reveal) * 100}% 0 0 0)`} />
          <Lines l={c.index} color={DOSSIER_THEME.textFaint} />
          <Lines l={c.name} color={T.INK} />
          {c.role ? <Lines l={c.role} color={T.MUTED} /> : null}
          <div style={{position: 'absolute', left: c.rule.x, top: c.rule.y, width: c.rule.w, height: c.rule.h, backgroundColor: DOSSIER_THEME.hairline}} />
          {c.fact ? <Lines l={c.fact} color={T.INK} style={{opacity: 0.88}} /> : null}
          {c.badge ? <StatusBadge b={c.badge} progress={badge} /> : null}
        </div>
      );
    });
  } else {
    const sq = g.sequential;
    const autoIdx = Math.max(0, Math.min(n - 1, Math.floor((frame - revealDelay) / holdFrames)));
    const useCue = cue.hasCue && cue.current !== null;
    const idx = useCue ? (cue.current as number) : autoIdx;
    const since = useCue ? cue.since : revealDelay + autoIdx * holdFrames;
    const prevIdx = useCue ? cue.previous : autoIdx > 0 ? autoIdx - 1 : null;
    const t = spring({frame: frame - since, fps, config: {damping: 200}, durationInFrames: 22});
    const badge = spring({frame: frame - since - 14, fps, config: {damping: 16, stiffness: 160}});
    const feature = (k: number, bp: number) => {
      const f = sq.features[k];
      return (
        <>
          <Portrait src={members[k].photoSrc} box={sq.portrait} mono={f.monogram} active={1} />
          <Lines l={f.index} color={DOSSIER_THEME.textFaint} />
          <Lines l={f.name} color={T.INK} />
          {f.role ? <Lines l={f.role} color={T.GOLD} /> : null}
          <div style={{position: 'absolute', left: f.rule.x, top: f.rule.y, width: f.rule.w, height: f.rule.h, backgroundColor: DOSSIER_THEME.hairline}} />
          {f.fact ? <Lines l={f.fact} color={T.INK} style={{opacity: 0.9}} /> : null}
          {f.badge ? <StatusBadge b={f.badge} progress={bp} /> : null}
        </>
      );
    };
    stage = (
      <>
        {prevIdx !== null && prevIdx !== idx && t < 1 ? (
          <div key={`prev-${prevIdx}`} style={{position: 'absolute', inset: 0, opacity: 1 - t, transform: `translateX(${-48 * t}px)`}}>
            {feature(prevIdx, 1)}
          </div>
        ) : null}
        <div key={`cur-${idx}`} style={{position: 'absolute', inset: 0, opacity: t, transform: `translateX(${48 * (1 - t)}px)`}}>
          {feature(idx, badge)}
        </div>
        {sq.roster.map((r: any, i: number) => {
          const on = i === idx;
          return (
            <React.Fragment key={`roster-${i}`}>
              <Lines l={r} color={on ? T.INK : DOSSIER_THEME.textFaint} />
              <div style={{position: 'absolute', left: r.x, top: sq.rosterY + sq.rosterH - 3, width: r.w, height: 2, backgroundColor: on ? T.GOLD : 'transparent'}} />
            </React.Fragment>
          );
        })}
      </>
    );
  }

  return (
    <AbsoluteFill>
      <Backdrop />
      <div style={{position: 'absolute', inset: 0, opacity: head, transform: `translateY(${(1 - head) * 16}px)`}}>
        {g.kicker ? <Lines l={g.kicker} color={T.GOLD} /> : null}
        <Lines l={g.title} color={T.INK} />
        <div
          style={{
            position: 'absolute', left: g.rule.x, top: g.rule.y, width: g.rule.w, height: g.rule.h,
            backgroundColor: T.GOLD, opacity: 0.5, transform: `scaleX(${ruleP})`, transformOrigin: 'left center',
          }}
        />
      </div>
      {stage}
      {g.source ? <Lines l={g.source} color={DOSSIER_THEME.textFaint} style={{opacity: sourceIn}} /> : null}
      <FilmGrain opacity={grainOpacity} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* Sample props (public record, U.S. v. Bankman-Fried and related)    */
/* ------------------------------------------------------------------ */

export const dossierCastGridDefaultProps: DossierCastGridProps = {
  kicker: 'United States v. Bankman-Fried',
  title: 'The inner circle',
  layout: 'grid',
  members: [
    {
      name: 'Sam Bankman-Fried',
      role: 'Founder & CEO, FTX',
      keyFact: 'Convicted on all seven counts, Nov 2023',
      status: {label: '25 years', tone: 'crimson'},
    },
    {
      name: 'Caroline Ellison',
      role: 'CEO, Alameda Research',
      keyFact: 'Cooperated and testified for three days',
      status: {label: '2 years', tone: 'crimson'},
    },
    {
      name: 'Gary Wang',
      role: 'Co-founder & CTO, FTX',
      keyFact: 'Wrote the code that let Alameda go negative',
      status: {label: 'Time served', tone: 'gold'},
    },
    {
      name: 'Nishad Singh',
      role: 'Director of Engineering',
      keyFact: 'Pleaded guilty to six counts, Feb 2023',
      status: {label: 'Time served', tone: 'gold'},
    },
    {
      name: 'Ryan Salame',
      role: 'Co-CEO, FTX Digital Markets',
      keyFact: 'Pleaded guilty, Sept 2023',
      status: {label: '7.5 years', tone: 'crimson'},
    },
  ],
  spotlight: [
    {fromFrame: 0, index: null},
    {fromFrame: 80, index: 0},
    {fromFrame: 140, index: 1},
    {fromFrame: 200, index: null},
  ],
  revealDelay: 14,
  staggerFrames: 7,
  grainOpacity: 0.08,
  source: 'Source: U.S. Department of Justice, SDNY sentencing records, 2024',
};

export default DossierCastGrid;
