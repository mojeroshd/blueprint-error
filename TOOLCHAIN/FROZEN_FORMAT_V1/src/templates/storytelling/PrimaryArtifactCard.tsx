/**
 * PrimaryArtifactCard.tsx
 * Documentary primary-evidence card for Remotion: tweet | email | headline | court_filing.
 * 1920x1080 @ 30fps. Depends only on react, remotion and zod (no new
 * package), plus the frozen format's own theme and layout modules.
 *
 * Integrated into the frozen format (owner order 2027-01-01) as the
 * registered shot template `PrimaryArtifactCard` (src/templates.tsx):
 * agents pick it for a primary artifact shown verbatim — a post/tweet,
 * an email, a newspaper headline, or a court / engineering filing.
 *
 * Highlight: pass the exact `text` and a `highlightPhrase`. The phrase is
 * located by string search (findPhraseRange: the exact substring, with a
 * case-insensitive fallback; `highlightOccurrence` picks a repeat) and
 * painted on the measured lines it spans, word by word in reading order,
 * so a phrase that wraps across lines sweeps naturally. No pixel
 * coordinates are authored. Spans add no padding or margin, so the
 * highlighted and plain layouts are identical. A phrase that is not in
 * the text refuses at layout (never guessed).
 *
 * Theme: ARTIFACT_THEME is wired to the WARM UNIFIED tokens of
 * ../../theme.ts (via ./story-palette.ts): the paper is INK, the ink is
 * CHARCOAL, the marker GOLD or the channel crimson; fonts are FONT_CSS
 * Playfair Display / EB Garamond. Geometry (every box and wrapped line)
 * comes from the shared story geometry (../../layout.mjs), the boxes
 * layout.mjs registers and judges.
 *
 * Register standalone:
 *   <Composition
 *     id="PrimaryArtifactCard"
 *     component={PrimaryArtifactCard}
 *     schema={primaryArtifactCardSchema}
 *     defaultProps={primaryArtifactCardDefaultProps}
 *     width={1920} height={1080} fps={30} durationInFrames={180}
 *   />
 */
import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  interpolateColors,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {z} from 'zod';
import {FONT_CSS} from '../../theme';
import {artifactGeometry} from '../../layout.mjs';
import {findPhraseRange, lineSegments} from './story-geometry.mjs';
import {STORY_TOKENS as T, alpha} from './story-palette';

export {findPhraseRange};

/* ------------------------------------------------------------------ */
/* Theme (WARM UNIFIED tokens)                                          */
/* ------------------------------------------------------------------ */

export const ARTIFACT_THEME = {
  bg: T.CHARCOAL,
  text: T.INK,
  textMuted: T.MUTED,
  textFaint: alpha(T.INK, 0.5),
  gold: T.GOLD,
  crimson: T.CRIMSON,
  paper: T.INK,
  ink: T.CHARCOAL,
  inkMuted: alpha(T.CHARCOAL, 0.66),
  inkFaint: alpha(T.CHARCOAL, 0.5),
  rule: alpha(T.CHARCOAL, 0.16),
  display: T.SERIF_DISPLAY,
  body: T.SERIF_TEXT,
} as const;

const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);
const EASE_OUT = Easing.bezier(0.33, 0, 0.2, 1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ------------------------------------------------------------------ */
/* Props                                                               */
/* ------------------------------------------------------------------ */

export const artifactVariantSchema = z.enum(['tweet', 'email', 'headline', 'court_filing']);

export const primaryArtifactCardSchema = z.object({
  variant: artifactVariantSchema,
  /** The exact words of the artifact (post body, email body, headline, filing excerpt). */
  text: z.string().min(1),
  /** Exact substring of `text` to highlight (case-insensitive fallback). */
  highlightPhrase: z.string().optional(),
  /** Which occurrence to highlight when the phrase repeats (0-based). */
  highlightOccurrence: z.number().int().min(0).optional(),
  highlightColor: z.enum(['gold', 'crimson']).optional(),
  highlightStartFrame: z.number().int().min(0).optional(),
  highlightDurationFrames: z.number().int().positive().optional(),

  /* tweet */
  authorName: z.string().optional(),
  authorHandle: z.string().optional(),
  avatarSrc: z.string().optional(),
  verified: z.boolean().optional(),
  metrics: z
    .object({replies: z.string(), reposts: z.string(), likes: z.string()})
    .partial()
    .optional(),

  /* shared */
  timestamp: z.string().optional(),
  exhibitLabel: z.string().optional(),

  /* email */
  from: z.string().optional(),
  to: z.string().optional(),
  cc: z.string().optional(),
  subject: z.string().optional(),

  /* headline */
  publication: z.string().optional(),
  section: z.string().optional(),
  dek: z.string().optional(),
  byline: z.string().optional(),

  /* court_filing */
  court: z.string().optional(),
  caseCaption: z.string().optional(),
  caseNumber: z.string().optional(),
  documentTitle: z.string().optional(),
  filedDate: z.string().optional(),
  pageLabel: z.string().optional(),

  /** Attribution line under the card, e.g. "Source: SDNY, Dkt. 1". */
  source: z.string(),
  /** 0 = flat, 1 = default drift, 2 = dramatic. */
  driftIntensity: z.number().min(0).max(2).optional(),
  grainOpacity: z.number().min(0).max(1).optional(),
});

export type ArtifactVariant = z.infer<typeof artifactVariantSchema>;
export type PrimaryArtifactCardProps = z.infer<typeof primaryArtifactCardSchema> & {
  /** Precomputed geometry (the shot template passes layout's own). */
  geometry?: any;
};

/* ------------------------------------------------------------------ */
/* Deterministic substring highlight, painted on measured lines        */
/* ------------------------------------------------------------------ */

interface HighlightSpec {
  range: [number, number] | null;
  text: string;
  progress: number; // 0..1
  bar: string;
  inkOff: string;
  inkOn: string;
}

type Label = {
  role: string; text: string; lines: string[]; offsets?: number[]; fontKey: string; size: number; ls: number;
  lineHeight: number; x: number; y: number; w: number; h: number; align?: 'left' | 'center' | 'right';
};

/** Word index (0-based, reading order) of every word start inside the
 * highlighted range: the sweep runs word by word across line wraps. */
function phraseWords(text: string, range: [number, number] | null): Map<number, number> {
  const out = new Map<number, number>();
  if (!range) return out;
  const re = /\S+/g;
  const slice = text.slice(range[0], range[1]);
  let m: RegExpExecArray | null;
  let k = 0;
  while ((m = re.exec(slice)) !== null) out.set(range[0] + m.index, k++);
  return out;
}

const BodyLines: React.FC<{l: Label; hl: HighlightSpec; dx: number; dy: number}> = ({l, hl, dx, dy}) => {
  const words = React.useMemo(() => phraseWords(hl.text, hl.range), [hl.text, hl.range]);
  const wordCount = Math.max(1, words.size);
  const sweep = hl.progress * wordCount;
  const tokenStyle = (local: number): React.CSSProperties => ({
    backgroundImage: `linear-gradient(${hl.bar}, ${hl.bar})`,
    backgroundRepeat: 'no-repeat',
    backgroundPosition: 'left center',
    backgroundSize: `${local * 100}% 100%`,
    color: interpolateColors(local, [0.3, 0.8], [hl.inkOff, hl.inkOn]),
    boxDecorationBreak: 'clone',
    WebkitBoxDecorationBreak: 'clone',
  });
  return (
    <div
      style={{
        position: 'absolute', left: l.x - dx, top: l.y - dy, width: l.w, height: l.h,
        ...FONT_CSS[l.fontKey], fontSize: l.size, letterSpacing: l.ls,
        lineHeight: `${l.lineHeight}px`, color: hl.inkOff, whiteSpace: 'pre',
      }}
    >
      {l.lines.map((ln, li) => {
        const start = (l.offsets ?? [])[li] ?? 0;
        const segs = lineSegments(ln, start, hl.range);
        return (
          <div key={li} style={{height: l.lineHeight}}>
            {segs.map((sg, si) => {
              if (!sg.hl) return <span key={si}>{sg.text}</span>;
              // Split the highlighted run into words and gaps.
              const parts: React.ReactNode[] = [];
              const re = /(\s+)/;
              let off = sg.start;
              let lastWord = -1;
              for (const tok of sg.text.split(re).filter((t) => t.length > 0)) {
                let local: number;
                if (/^\s+$/.test(tok)) {
                  local = sweep - (lastWord + 1) > 0 ? 1 : 0;
                } else {
                  const wi = words.get(off) ?? lastWord + 1;
                  lastWord = wi;
                  local = Math.min(1, Math.max(0, sweep - wi));
                }
                parts.push(
                  <span key={`${si}-${off}`} data-hl-word={/^\s+$/.test(tok) ? undefined : lastWord} style={tokenStyle(local)}>
                    {tok}
                  </span>,
                );
                off += tok.length;
              }
              return <React.Fragment key={si}>{parts}</React.Fragment>;
            })}
          </div>
        );
      })}
    </div>
  );
};

const Lines: React.FC<{l: Label; color: string; dx?: number; dy?: number; style?: React.CSSProperties}> = ({
  l, color, dx = 0, dy = 0, style,
}) => (
  <div
    style={{
      position: 'absolute', left: l.x - dx, top: l.y - dy, width: l.w, height: l.h,
      ...FONT_CSS[l.fontKey], fontSize: l.size, letterSpacing: l.ls,
      lineHeight: `${l.lineHeight}px`, color, whiteSpace: 'pre', textAlign: l.align ?? 'left',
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
  const id = 'pac-grain-' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const seed = Math.floor(frame / 2) % 997;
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

const Avatar: React.FC<{src?: string; box: any; initials: Label | undefined; dx: number; dy: number}> = ({src, box, initials, dx, dy}) => {
  // Same deterministic fallback as the cast portraits: the first load
  // error unmounts the <Img> (releasing its delayRender handle) and the
  // initials paint.
  const [failed, setFailed] = React.useState(false);
  const showImage = Boolean(src) && !failed;
  return (
    <>
      <div
        style={{
          position: 'absolute', left: box.x - dx, top: box.y - dy, width: box.w, height: box.h,
          borderRadius: '50%', overflow: 'hidden', backgroundColor: T.CHARCOAL,
        }}
      >
        {showImage ? (
          <Img src={src as string} maxRetries={0} onError={() => setFailed(true)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: T.GRADE_FILTER}} />
        ) : null}
      </div>
      {!showImage && initials ? <Lines l={initials} color={T.INK} dx={dx} dy={dy} /> : null}
    </>
  );
};

const VerifiedBadge: React.FC<{box: any; dx: number; dy: number}> = ({box, dx, dy}) => (
  <svg width={box.w} height={box.h} viewBox="0 0 24 24" style={{position: 'absolute', left: box.x - dx, top: box.y - dy}}>
    <path
      d="M12 1.5l2.6 1.9 3.2-.2 1 3.1 2.6 1.9-1 3.1 1 3.1-2.6 1.9-1 3.1-3.2-.2L12 22.5l-2.6-1.9-3.2.2-1-3.1-2.6-1.9 1-3.1-1-3.1 2.6-1.9 1-3.1 3.2.2z"
      fill={T.GOLD}
    />
    <path d="M7.8 12.3l2.7 2.7 5.7-5.9" stroke={T.CHARCOAL} strokeWidth={2.2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const StampFrame: React.FC<{box: any; color: string; progress: number; dx: number; dy: number; children: React.ReactNode}> = ({
  box, color, progress, dx, dy, children,
}) => (
  <div
    style={{
      position: 'absolute', left: 0, top: 0, width: '100%', height: '100%',
      opacity: 0.85 * progress,
      transform: `rotate(-7deg) scale(${1.35 - 0.35 * progress})`,
      transformOrigin: `${box.x - dx + box.w / 2}px ${box.y - dy + box.h / 2}px`,
      mixBlendMode: 'multiply',
    }}
  >
    <div style={{position: 'absolute', left: box.x - dx, top: box.y - dy, width: box.w, height: box.h, boxSizing: 'border-box', border: `3px solid ${color}`, borderRadius: 4}} />
    {children}
  </div>
);

/* ------------------------------------------------------------------ */
/* Component                                                           */
/* ------------------------------------------------------------------ */

const ROLE_COLOR: Record<string, string> = {
  author: ARTIFACT_THEME.ink,
  handle: ARTIFACT_THEME.inkMuted,
  timestamp: ARTIFACT_THEME.inkMuted,
  metric: ARTIFACT_THEME.inkMuted,
  kicker: ARTIFACT_THEME.inkFaint,
  'field-label': ARTIFACT_THEME.inkFaint,
  field: ARTIFACT_THEME.ink,
  subject: ARTIFACT_THEME.ink,
  publication: ARTIFACT_THEME.ink,
  section: ARTIFACT_THEME.inkMuted,
  dek: ARTIFACT_THEME.inkMuted,
  byline: ARTIFACT_THEME.inkMuted,
  court: ARTIFACT_THEME.ink,
  caption: ARTIFACT_THEME.ink,
  'case-number': ARTIFACT_THEME.ink,
  'document-title': ARTIFACT_THEME.ink,
  'line-number': ARTIFACT_THEME.inkFaint,
  'page-label': ARTIFACT_THEME.inkMuted,
};

export const PrimaryArtifactCard: React.FC<PrimaryArtifactCardProps> = (props) => {
  const {
    variant,
    highlightColor = 'gold',
    highlightStartFrame = 36,
    highlightDurationFrames = 30,
    driftIntensity = 1,
    grainOpacity = 0.08,
  } = props;

  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const g = React.useMemo(
    () => props.geometry ?? artifactGeometry(props, {width, height}),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.geometry, width, height, JSON.stringify(props)],
  );

  // entrance
  const enter = spring({frame, fps, config: {damping: 200}, durationInFrames: 32});
  // slow continuous 3D drift + push-in over the whole shot
  const t = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {...clamp, easing: EASE_OUT});
  const k = driftIntensity;
  const rotX = interpolate(t, [0, 1], [7, 1.5]) * k;
  const rotY = interpolate(t, [0, 1], [-9, 3.5]) * k;
  const scale = interpolate(t, [0, 1], [0.93, 0.93 + 0.1 * Math.min(k, 1)]);
  const lift = (1 - enter) * 70;

  const hlProgress = interpolate(
    frame,
    [highlightStartFrame, highlightStartFrame + highlightDurationFrames],
    [0, 1],
    {...clamp, easing: EASE_IN_OUT},
  );
  const stamp = spring({frame: frame - 22, fps, config: {damping: 14, stiffness: 180}});
  const sourceIn = interpolate(frame, [18, 40], [0, 1], clamp);

  const hl: HighlightSpec = {
    range: g.range,
    text: g.text,
    progress: hlProgress,
    bar: highlightColor === 'crimson' ? T.CRIMSON : T.GOLD,
    inkOff: ARTIFACT_THEME.ink,
    inkOn: highlightColor === 'crimson' ? T.INK : ARTIFACT_THEME.ink,
  };

  const c = g.card;
  const dx = c.x;
  const dy = c.y;
  const parts: Label[] = g.parts;
  const stampsOf = (box: any) => parts.filter((p) => p.role === 'stamp' && p.y >= box.y - 0.5 && p.y <= box.y + box.h + 0.5);
  const paperColor = ARTIFACT_THEME.paper;
  const radius = variant === 'tweet' ? 28 : variant === 'email' ? 10 : variant === 'headline' ? 4 : 0;

  const card = (
    <div style={{position: 'absolute', left: 0, top: 0, width: c.w, height: c.h}}>
      <div
        style={{
          position: 'absolute', inset: 0, backgroundColor: paperColor, borderRadius: radius,
          boxShadow: `0 50px 100px ${alpha(T.CHARCOAL, 0.6)}, 0 12px 28px ${alpha(T.CHARCOAL, 0.4)}`,
          overflow: 'hidden',
        }}
      >
        {variant === 'court_filing' && g.boxes.margin ? (
          <div
            style={{
              position: 'absolute', left: 0, top: 0, width: g.boxes.margin.w, height: c.h,
              borderRight: `3px double ${alpha(T.CRIMSON, 0.55)}`, boxSizing: 'border-box',
            }}
          />
        ) : null}
      </div>
      {g.rules.map((r: any, i: number) => (
        <div key={`rule-${i}`} style={{position: 'absolute', left: r.x - dx, top: r.y - dy, width: r.w, height: r.h, backgroundColor: r.h > 2 ? ARTIFACT_THEME.ink : ARTIFACT_THEME.rule}} />
      ))}
      {g.boxes.divider ? (
        <div style={{position: 'absolute', left: g.boxes.divider.x - dx, top: g.boxes.divider.y - dy, width: g.boxes.divider.w, height: g.boxes.divider.h, backgroundColor: ARTIFACT_THEME.ink}} />
      ) : null}
      {g.boxes.avatar ? (
        <Avatar src={props.avatarSrc} box={g.boxes.avatar} initials={parts.find((p) => p.role === 'avatar-initials')} dx={dx} dy={dy} />
      ) : null}
      {g.boxes.verified ? <VerifiedBadge box={g.boxes.verified} dx={dx} dy={dy} /> : null}
      {parts.map((p, i) => {
        if (p.role === 'body') return <BodyLines key={i} l={p} hl={hl} dx={dx} dy={dy} />;
        if (p.role === 'stamp' || p.role === 'avatar-initials') return null;
        return <Lines key={i} l={p} color={ROLE_COLOR[p.role] ?? ARTIFACT_THEME.ink} dx={dx} dy={dy} />;
      })}
      {g.boxes.stamp ? (
        <StampFrame box={g.boxes.stamp} color={variant === 'email' ? T.CRIMSON : ARTIFACT_THEME.ink} progress={stamp} dx={dx} dy={dy}>
          {stampsOf(g.boxes.stamp).map((p, i) => <Lines key={i} l={p} color={variant === 'email' ? T.CRIMSON : ARTIFACT_THEME.ink} dx={dx} dy={dy} />)}
        </StampFrame>
      ) : null}
      {g.boxes.filed ? (
        <StampFrame box={g.boxes.filed} color={T.CRIMSON} progress={stamp} dx={dx} dy={dy}>
          {stampsOf(g.boxes.filed).map((p, i) => <Lines key={i} l={p} color={T.CRIMSON} dx={dx} dy={dy} />)}
        </StampFrame>
      ) : null}
    </div>
  );

  return (
    <AbsoluteFill style={{backgroundColor: ARTIFACT_THEME.bg}}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 60% 55% at 50% 46%, ${alpha(T.GOLD, 0.09)} 0%, ${alpha(T.CHARCOAL, 0)} 72%)`,
        }}
      />
      <AbsoluteFill style={{perspective: 2400}}>
        <div
          style={{
            position: 'absolute', left: c.x, top: c.y, width: c.w, height: c.h,
            opacity: enter,
            transform: `translateY(${lift}px) rotateX(${rotX}deg) rotateY(${rotY}deg) scale(${scale})`,
            transformStyle: 'preserve-3d',
            transformOrigin: '50% 50%',
            willChange: 'transform',
          }}
        >
          {card}
        </div>
      </AbsoluteFill>
      <div style={{position: 'absolute', inset: 0, opacity: sourceIn}}>
        <div style={{position: 'absolute', left: g.dash.x, top: g.dash.y, width: g.dash.w, height: g.dash.h, backgroundColor: T.GOLD}} />
        <Lines l={g.source} color={ARTIFACT_THEME.textMuted} />
      </div>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 85% 85% at 50% 50%, ${alpha(T.CHARCOAL, 0)} 58%, ${alpha(T.CHARCOAL, 0.6)} 100%)`,
          pointerEvents: 'none',
        }}
      />
      <FilmGrain opacity={grainOpacity} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* Sample props                                                        */
/* ------------------------------------------------------------------ */

/** Default: real post (later deleted), @SBF_FTX, Nov 7, 2022. */
export const primaryArtifactCardDefaultProps: PrimaryArtifactCardProps = {
  variant: 'tweet',
  authorName: 'SBF',
  authorHandle: '@SBF_FTX',
  verified: true,
  text: '1) FTX is fine. Assets are fine.',
  highlightPhrase: 'Assets are fine.',
  highlightColor: 'gold',
  highlightStartFrame: 36,
  highlightDurationFrames: 28,
  timestamp: 'Nov 7, 2022 · Later deleted',
  source: 'Source: archived post, @SBF_FTX, Nov 7, 2022',
  driftIntensity: 1,
  grainOpacity: 0.08,
};

/* Layout samples for the other variants. Placeholder wording: replace with verified text. */

export const sampleEmailProps: PrimaryArtifactCardProps = {
  variant: 'email',
  from: 'J. Doe <jdoe@example-corp.com>',
  to: 'Finance Team <finance@example-corp.com>',
  timestamp: 'Tue, Aug 14, 2001, 9:12 AM',
  subject: 'Re: Q3 reserve adjustments',
  text: 'Please hold the reserve release until after the analyst call.\n\nWe cannot let these numbers reach the market before Thursday.',
  highlightPhrase: 'We cannot let these numbers reach the market',
  highlightColor: 'crimson',
  exhibitLabel: 'Exhibit 14',
  source: 'Sample layout: replace with the verified exhibit',
};

export const sampleHeadlineProps: PrimaryArtifactCardProps = {
  variant: 'headline',
  publication: 'The Ledger Review',
  section: 'Markets',
  timestamp: 'Nov 11, 2022',
  text: 'Crypto Exchange Files for Bankruptcy as Billions Go Missing',
  highlightPhrase: 'Billions Go Missing',
  highlightColor: 'gold',
  dek: 'Customers rushed to withdraw funds that the platform could no longer cover.',
  byline: 'By Staff Reporters',
  source: 'Sample layout: replace with the verified headline',
};

export const sampleCourtFilingProps: PrimaryArtifactCardProps = {
  variant: 'court_filing',
  court: 'United States District Court\nSouthern District of New York',
  caseCaption: 'UNITED STATES OF AMERICA\n\n– v. –\n\nSAMUEL BANKMAN-FRIED,\n          Defendant.',
  caseNumber: 'S6 22 Cr. 673 (LAK)',
  documentTitle: 'Sample filing excerpt',
  filedDate: 'Sample date',
  text: 'The defendant misappropriated customer deposits and used those funds for venture investments, real estate purchases, and political contributions, while publicly representing that customer assets were safe.',
  highlightPhrase: 'customer assets were safe',
  highlightColor: 'crimson',
  pageLabel: 'Page 3 of 14',
  source: 'Sample layout: replace with the verified docket text',
};

export default PrimaryArtifactCard;
