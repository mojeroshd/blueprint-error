/**
 * FlowNetworkDiagram.tsx
 * Documentary entity / money / decision / load-path flow graph for Remotion.
 * 1920x1080 @ 30fps. Depends only on react, remotion and zod (no new
 * package), plus the frozen format's own theme and layout modules.
 *
 * Integrated into the frozen format (owner order 2027-01-01, second
 * storytelling set) as the registered shot template `FlowNetworkDiagram`
 * (src/templates.tsx): agents pick it for money flows between named
 * parties, a decision / approval chain, a load path, or a network of
 * 3..6 named entities where one link is the story (a `broken` edge).
 *
 * - Edges draw one by one (strokeDashoffset via pathLength=1), the node
 *   each edge lands on gets a pulsing spotlight, value pills fade in at
 *   the curve midpoint, drawn edges carry flow particles, and a `broken`
 *   edge stops short with a crimson X and a warning callout.
 * - Theme: FLOW_THEME is wired to the WARM UNIFIED tokens of
 *   ../../theme.ts (via ./story-palette.ts): GOLD, INK, MUTED, CHARCOAL,
 *   the channel crimson, FONT_CSS Playfair Display / EB Garamond. No
 *   hard-coded hex, rgba or font family; tints are alphas of those
 *   tokens. The owner file's teal has no WARM UNIFIED hue: it paints
 *   MUTED (storyTone).
 * - Geometry: every node, curve, pill, callout and wrapped line comes
 *   from the shared story geometry (./story-geometry.mjs through
 *   ../../layout.mjs), the same boxes layout.mjs registers and judges
 *   (36 px essential / 30 px source floors, 64 px safe margin, no
 *   overlap, fail-closed fit). Lines are painted as measured.
 * - Deterministic: timing (flowTimeline) and the spotlight
 *   (flowActiveNode) are pure functions of the props and the frame; the
 *   film grain seed is the frame.
 * - RULES S06: every flow carries its source line (props.source,
 *   required by layout and the validator) — a diagram of a cited record,
 *   never an invented network.
 */
import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {z} from 'zod';
import {FONT_CSS} from '../../theme';
import {flowGeometry} from '../../layout.mjs';
import {flowActiveNode, qAt, qTangent} from './story-geometry.mjs';
import {STORY_TOKENS as T, alpha, storyTone, storyToneText} from './story-palette';
import {EASE} from './motion';

/* ------------------------------------------------------------------ */
/* Theme (WARM UNIFIED tokens)                                          */
/* ------------------------------------------------------------------ */

export const FLOW_THEME = {
  bg: T.CHARCOAL,
  bgRaised: alpha(T.INK, 0.06),
  text: T.INK,
  textMuted: T.MUTED,
  textFaint: T.TEXT_FAINT,
  gold: T.GOLD,
  crimson: T.CRIMSON,
  crimsonText: T.CRIMSON_TEXT,
  hairline: alpha(T.INK, 0.16),
  plate: T.PLATE_BG,
  display: T.SERIF_DISPLAY,
  body: T.SERIF_TEXT,
} as const;

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ------------------------------------------------------------------ */
/* Props                                                               */
/* ------------------------------------------------------------------ */

export const flowIconSchema = z.enum([
  'person', 'people', 'bank', 'building', 'server', 'document', 'coins',
  'chart', 'shield', 'hardhat', 'wrench', 'clipboard', 'exchange',
]);
export const flowToneSchema = z.enum(['neutral', 'gold', 'teal', 'crimson']);

export const flowNodeSchema = z.object({
  id: z.string(),
  label: z.string(),
  role: z.string().optional(),
  icon: flowIconSchema.optional(),
  tone: flowToneSchema.optional(),
  /** Manual position as a 0..1 fraction of the stage (layout = 'manual'). */
  x: z.number().min(0).max(1).optional(),
  y: z.number().min(0).max(1).optional(),
});

export const flowEdgeSchema = z.object({
  from: z.string(),
  to: z.string(),
  label: z.string().optional(),
  value: z.string().optional(),
  /** Stops short with a crimson X and shows `warning`. */
  broken: z.boolean().optional(),
  warning: z.string().optional(),
  /** Bend: 0 straight; positive bows up on left-to-right edges. */
  curve: z.number().min(-1.5).max(1.5).optional(),
  tone: flowToneSchema.optional(),
});

export const flowSpotlightCueSchema = z.object({
  fromFrame: z.number().int().min(0),
  nodeId: z.string().nullable(),
});

export const flowNetworkDiagramSchema = z.object({
  kicker: z.string().optional(),
  title: z.string().optional(),
  nodes: z.array(flowNodeSchema).min(3).max(6),
  edges: z.array(flowEdgeSchema).min(1).max(8),
  layout: z.enum(['auto', 'manual']).optional(),
  startFrame: z.number().int().min(0).optional(),
  /** Frames between the start of one edge and the next. */
  stepFrames: z.number().int().positive().optional(),
  /** Frames one edge takes to draw. */
  drawFrames: z.number().int().positive().optional(),
  /** Optional per-edge start frames (one per edge, strictly increasing),
   * e.g. beat-timed from word-level VO cues (./schemas/vo-cues.ts);
   * overrides startFrame + k * stepFrames. */
  edgeStarts: z.array(z.number().int().min(0)).optional(),
  revealNodes: z.enum(['progressive', 'all']).optional(),
  /** Overrides the automatic spotlight (target of the latest drawn edge). */
  spotlight: z.array(flowSpotlightCueSchema).optional(),
  flowParticles: z.boolean().optional(),
  grainOpacity: z.number().min(0).max(1).optional(),
  source: z.string().optional(),
});

export type FlowIcon = z.infer<typeof flowIconSchema>;
export type FlowTone = z.infer<typeof flowToneSchema>;
export type FlowNode = z.infer<typeof flowNodeSchema>;
export type FlowEdge = z.infer<typeof flowEdgeSchema>;
export type FlowNetworkDiagramProps = z.infer<typeof flowNetworkDiagramSchema> & {
  /** Precomputed geometry (the shot template passes layout's own). */
  geometry?: any;
};

/* ------------------------------------------------------------------ */
/* Icons (24x24 stroke paths, drawn here, no assets)                   */
/* ------------------------------------------------------------------ */

const FLOW_ICONS: Record<FlowIcon, string> = {
  person: 'M16 8a4 4 0 1 1-8 0a4 4 0 1 1 8 0M4 21c0-4 3.6-7 8-7s8 3 8 7',
  people: 'M13 8a3.5 3.5 0 1 1-7 0a3.5 3.5 0 1 1 7 0M2.5 20c0-3.6 3-6 7-6s7 2.4 7 6M15.5 4.7a3.5 3.5 0 0 1 0 6.6M18 14.3c2.2.7 3.5 2.8 3.5 5.7',
  bank: 'M12 3l9 5H3zM5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18',
  building: 'M5 21V3h14v18M3 21h18M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2',
  server: 'M4 4h16v6H4zM4 14h16v6H4zM7.5 7h.01M7.5 17h.01M11 7h6M11 17h6',
  document: 'M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6',
  coins: 'M19 6c0 1.7-3.1 3-7 3S5 7.7 5 6s3.1-3 7-3 7 1.3 7 3M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6',
  chart: 'M4 20V11M10 20V4M16 20v-7M3 20h18',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z',
  hardhat: 'M2 18h20M4.5 18v-3.5a7.5 7.5 0 0 1 15 0V18M10 7.3V4.5h4v2.8M8 18v-5M16 18v-5',
  wrench: 'M14.5 5.5a4 4 0 0 0-5 5L4 16l4 4 5.5-5.5a4 4 0 0 0 5-5L16 12l-2.5-.5L13 9z',
  clipboard: 'M6 4h12v17H6zM9 4V2.5h6V4M9 11h6M9 15h4',
  exchange: 'M4 8h15l-3.5-3.5M20 16H5l3.5 3.5',
};

type Label = {
  role: string; text: string; lines: string[]; fontKey: string; size: number; ls: number;
  lineHeight: number; x: number; y: number; w: number; h: number; align?: 'left' | 'center' | 'right';
};

/** Paints one measured label: one block per measured line, no re-wrap. */
const Lines: React.FC<{l: Label; color: string; style?: React.CSSProperties; attrs?: Record<string, string>}> = ({l, color, style, attrs}) => (
  <div
    {...attrs}
    style={{
      position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h,
      ...FONT_CSS[l.fontKey], fontSize: l.size, letterSpacing: l.ls, lineHeight: `${l.lineHeight}px`,
      color, whiteSpace: 'pre', textAlign: l.align ?? 'left', ...style,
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
  const id = 'fnd-grain-' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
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

export const FlowNetworkDiagram: React.FC<FlowNetworkDiagramProps> = (props) => {
  const {flowParticles = true, grainOpacity = 0.08} = props;
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const maskBase = 'fnd-' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const g = React.useMemo(
    () => props.geometry ?? flowGeometry(props, {width, height}),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.geometry, width, height, JSON.stringify(props)],
  );
  const tl = g.timeline;
  const draw = tl.drawFrames;
  const activeId = flowActiveNode(props, tl, frame);
  const R = g.R;
  const headerIn = spring({frame, fps, config: {damping: 200}, durationInFrames: 24});
  const overlays: React.ReactNode[] = [];

  const edgeEls = g.edges.map((e: any) => {
    const s = e.start;
    const color = e.broken ? FLOW_THEME.crimson : storyTone(e.tone, FLOW_THEME.gold);
    const textColor = e.broken ? FLOW_THEME.crimsonText : storyToneText(e.tone, FLOW_THEME.gold);
    if (e.broken) {
      const xIn = spring({frame: frame - (s + draw * 0.6), fps, config: {damping: 12, stiffness: 180}});
      const bp = {x: e.xmark.cx, y: e.xmark.cy};
      const sz = 14 * xIn * g.s;
      const wobble = xIn > 0 ? Math.sin((frame - s) / 3) * 1.5 * Math.max(0, 1 - (frame - s - draw) / 20) : 0;
      const ghostIn = interpolate(frame, [s + draw * 0.6, s + draw], [0, 1], clamp);
      if (e.callout) {
        const co = e.callout;
        const cIn = spring({frame: frame - (s + draw * 0.75), fps, config: {damping: 200}, durationInFrames: 18});
        overlays.push(
          <div key={`warn-${e.k}`} data-flow-callout={e.k} style={{position: 'absolute', inset: 0, opacity: cIn, transform: `translateY(${(1 - cIn) * 14}px)`}}>
            <div
              style={{
                position: 'absolute', left: co.x, top: co.y, width: co.w, height: co.h, boxSizing: 'border-box',
                backgroundColor: FLOW_THEME.plate, borderLeft: `${4 * g.s}px solid ${FLOW_THEME.crimson}`,
                outline: `1px solid ${alpha(T.CRIMSON, 0.45)}`,
              }}
            />
            <svg width={32 * g.s} height={32 * g.s} viewBox="0 0 24 24" style={{position: 'absolute', left: co.head.x - 40 * g.s, top: co.head.y + (co.head.h - 32 * g.s) / 2}}>
              <path d="M12 3l10 18H2z" fill="none" stroke={FLOW_THEME.crimson} strokeWidth={2} strokeLinejoin="round" />
              <path d="M12 10v5M12 18h.01" stroke={FLOW_THEME.crimson} strokeWidth={2.2} strokeLinecap="round" />
            </svg>
            <Lines l={co.head} color={FLOW_THEME.crimsonText} />
            <Lines l={co.body} color={FLOW_THEME.text} />
          </div>,
        );
      }
      return (
        <g key={e.k}>
          <path d={e.d} fill="none" stroke={alpha(T.CRIMSON, 0.22)} strokeWidth={2} strokeDasharray="4 10" opacity={ghostIn} />
          <path d={e.d} fill="none" stroke={color} strokeWidth={3} strokeDasharray="12 9" mask={`url(#${maskBase}-m${e.k})`} />
          {e.callout ? (
            <path
              d={`M${bp.x} ${bp.y + 24 * g.s}L${bp.x} ${e.callout.y}`}
              stroke={FLOW_THEME.crimson} strokeOpacity={0.6} strokeWidth={1.5} strokeDasharray="3 6"
              opacity={interpolate(frame, [s + draw * 0.7, s + draw], [0, 1], clamp)}
            />
          ) : null}
          <g transform={`translate(${bp.x} ${bp.y + wobble})`} opacity={xIn}>
            <circle r={e.xmark.r * Math.max(0, xIn)} fill={FLOW_THEME.bg} stroke={FLOW_THEME.crimson} strokeWidth={2} />
            <path d={`M${-sz * 0.6} ${-sz * 0.6}L${sz * 0.6} ${sz * 0.6}M${sz * 0.6} ${-sz * 0.6}L${-sz * 0.6} ${sz * 0.6}`} stroke={FLOW_THEME.crimson} strokeWidth={3.5} strokeLinecap="round" />
          </g>
        </g>
      );
    }
    const p = interpolate(frame, [s, s + draw], [0, 1], {...clamp, easing: EASE.GLIDE});
    if (e.pill) {
      const pl = e.pill;
      const lIn = interpolate(p, [0.45, 0.9], [0, 1], clamp);
      overlays.push(
        <div key={`pill-${e.k}`} data-flow-pill={e.k} style={{position: 'absolute', inset: 0, opacity: lIn, transform: `translateY(${(1 - lIn) * 8}px)`}}>
          <div style={{position: 'absolute', left: pl.x, top: pl.y, width: pl.w, height: pl.h, backgroundColor: FLOW_THEME.plate, outline: `1px solid ${FLOW_THEME.hairline}`, borderRadius: 4}} />
          {pl.value ? <Lines l={pl.value} color={textColor} /> : null}
          {pl.label ? <Lines l={pl.label} color={FLOW_THEME.textMuted} /> : null}
        </div>,
      );
    }
    if (p <= 0) return null;
    const tan = qTangent(e.p0, e.c, e.p2, 1);
    const head = spring({frame: frame - (s + draw - 3), fps, config: {damping: 14, stiffness: 200}});
    const ah = 16 * head * g.s;
    const left = {x: e.p2.x - tan.x * ah - tan.y * ah * 0.6, y: e.p2.y - tan.y * ah + tan.x * ah * 0.6};
    const right = {x: e.p2.x - tan.x * ah + tan.y * ah * 0.6, y: e.p2.y - tan.y * ah - tan.x * ah * 0.6};
    const tip = qAt(e.p0, e.c, e.p2, p);
    const particles = flowParticles && p >= 1
      ? [0, 1, 2].map((j) => {
          const tt = ((((frame - s - draw) / 48 + j / 3) % 1) + 1) % 1;
          const q = qAt(e.p0, e.c, e.p2, tt);
          return <circle key={j} cx={q.x} cy={q.y} r={4 * g.s} fill={color} opacity={Math.sin(Math.PI * tt) * 0.9} />;
        })
      : null;
    return (
      <g key={e.k} data-flow-edge={e.k}>
        <path d={e.d} fill="none" stroke={color} strokeOpacity={0.14} strokeWidth={10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} strokeLinecap="round" />
        <path d={e.d} fill="none" stroke={color} strokeWidth={3} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} strokeLinecap="round" />
        {p < 1 ? <circle cx={tip.x} cy={tip.y} r={6 * g.s} fill={color} /> : null}
        {head > 0.01 ? <path d={`M${e.p2.x} ${e.p2.y}L${left.x} ${left.y}L${right.x} ${right.y}Z`} fill={color} /> : null}
        {particles}
      </g>
    );
  });

  const nodeEls = g.nodes.map((nd: any) => {
    const a = spring({frame: frame - nd.appear, fps, config: {damping: 15, stiffness: 140}});
    if (a <= 0.001) return null;
    const isActive = activeId === nd.id;
    const act = isActive ? spring({frame: frame - Math.max(nd.appear, 0), fps, config: {damping: 200}, durationInFrames: 14}) : 0;
    const ring = storyTone(nd.tone, isActive ? FLOW_THEME.gold : alpha(T.INK, 0.35));
    const rings = isActive
      ? [0, 0.5].map((off) => {
          const ph = ((frame / 40 + off) % 1 + 1) % 1;
          return <circle key={off} r={R + 6 * g.s + ph * 36 * g.s} fill="none" stroke={ring} strokeWidth={2} opacity={(1 - ph) * 0.55} />;
        })
      : null;
    return (
      <g key={nd.id} data-flow-node={nd.id} data-active={isActive ? '1' : '0'} transform={`translate(${nd.x} ${nd.y}) scale(${0.6 + 0.4 * a})`} opacity={Math.min(1, a) * (activeId && !isActive ? 0.72 : 1)}>
        {rings}
        <circle r={R + 14 * g.s} fill={ring} opacity={0.08 * act} />
        <circle r={R} fill={FLOW_THEME.bg} stroke={ring} strokeWidth={isActive ? 2.5 : 1.5} />
        <circle r={R} fill={FLOW_THEME.bgRaised} />
        {nd.icon ? (
          <g transform={`translate(${-24 * g.s} ${-24 * g.s}) scale(${2 * g.s})`}>
            <path d={FLOW_ICONS[nd.icon as FlowIcon]} fill="none" stroke={isActive ? FLOW_THEME.text : alpha(T.INK, 0.78)} strokeWidth={1.4} strokeLinecap="round" strokeLinejoin="round" />
          </g>
        ) : (
          <text textAnchor="middle" dy="0.35em" style={{...FONT_CSS.playfair700}} fontSize={44 * g.s} fill={FLOW_THEME.gold}>
            {nd.initial}
          </text>
        )}
      </g>
    );
  });

  return (
    <AbsoluteFill style={{backgroundColor: FLOW_THEME.bg}}>
      <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 60% at 50% 50%, ${alpha(T.GOLD, 0.06)} 0%, ${alpha(T.CHARCOAL, 0)} 70%)`}} />
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${alpha(T.INK, 0.07)} 1px, transparent 1.2px)`,
          backgroundSize: `${32 * g.s}px ${32 * g.s}px`,
          opacity: interpolate(frame, [0, 20], [0, 1], clamp),
        }}
      />
      <div style={{position: 'absolute', inset: 0, opacity: headerIn, transform: `translateY(${(1 - headerIn) * 16}px)`}}>
        {g.kicker ? <Lines l={g.kicker} color={FLOW_THEME.gold} /> : null}
        {g.title ? <Lines l={g.title} color={FLOW_THEME.text} /> : null}
      </div>
      <svg width={g.W} height={g.H} style={{position: 'absolute', inset: 0}}>
        <defs>
          {g.edges.map((e: any) =>
            e.broken ? (
              <mask key={e.k} id={`${maskBase}-m${e.k}`} maskUnits="userSpaceOnUse" x={0} y={0} width={g.W} height={g.H}>
                <path
                  d={e.d} fill="none" stroke="white" strokeWidth={14} pathLength={1} strokeDasharray="1 1"
                  strokeDashoffset={1 - 0.55 * interpolate(frame, [e.start, e.start + draw * 0.6], [0, 1], {...clamp, easing: EASE.GLIDE})}
                />
              </mask>
            ) : null,
          )}
        </defs>
        {edgeEls}
        {nodeEls}
      </svg>
      {g.nodes.map((nd: any) => {
        const a = interpolate(frame, [nd.appear + 4, nd.appear + 18], [0, 1], clamp);
        const isActive = activeId === nd.id;
        const op = a * (activeId && !isActive ? 0.72 : 1);
        return (
          <div key={`lbl-${nd.id}`} data-flow-label={nd.id} style={{position: 'absolute', inset: 0, opacity: op, transform: `translateY(${(1 - a) * 8}px)`}}>
            <Lines l={nd.label} color={isActive ? FLOW_THEME.text : alpha(T.INK, 0.88)} />
            {nd.role ? <Lines l={nd.role} color={FLOW_THEME.textMuted} /> : null}
          </div>
        );
      })}
      {overlays}
      {g.source ? <Lines l={g.source} color={FLOW_THEME.textFaint} style={{opacity: interpolate(frame, [tl.startFrame, tl.startFrame + 20], [0, 1], clamp)}} /> : null}
      <AbsoluteFill style={{background: `radial-gradient(ellipse 85% 85% at 50% 50%, ${alpha(T.CHARCOAL, 0)} 58%, ${alpha(T.CHARCOAL, 0.6)} 100%)`, pointerEvents: 'none'}} />
      <FilmGrain opacity={grainOpacity} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* Sample props (public record)                                        */
/* ------------------------------------------------------------------ */

/** Simplified from U.S. v. Bankman-Fried trial testimony and DOJ filings. */
export const flowNetworkDiagramDefaultProps: FlowNetworkDiagramProps = {
  kicker: 'Where the deposits went',
  title: 'The fiat@ftx.com pipeline',
  nodes: [
    {id: 'customers', label: 'FTX customers', role: 'Wired USD deposits', icon: 'people'},
    {id: 'fiat', label: 'fiat@ftx.com', role: 'Alameda account', icon: 'server', tone: 'gold'},
    {id: 'alameda', label: 'Alameda Research', role: 'Trading firm', icon: 'building'},
    {id: 'spend', label: 'Investments', role: 'Venture, property, loans', icon: 'coins'},
  ],
  edges: [
    {from: 'customers', to: 'fiat', label: 'Bank wires', value: 'USD'},
    {from: 'fiat', to: 'alameda', label: 'Customer funds', value: '$8 billion'},
    {from: 'alameda', to: 'spend', label: 'Spent'},
    {from: 'alameda', to: 'customers', label: 'Repayment', broken: true, warning: 'No path back: the money was gone when withdrawals surged in Nov 2022.'},
  ],
  layout: 'auto',
  startFrame: 18,
  stepFrames: 40,
  drawFrames: 26,
  revealNodes: 'progressive',
  flowParticles: true,
  grainOpacity: 0.08,
  source: 'Source: U.S. v. Bankman-Fried, SDNY trial record, 2023 (simplified)',
};

export default FlowNetworkDiagram;
