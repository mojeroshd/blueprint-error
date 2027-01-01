// FROZEN FORMAT v1 — the eight shot templates.
//
// Every component renders EXACTLY the element boxes that layout.mjs
// computes (the same code path the manifest builder runs). Components hold
// no layout decisions of their own: no free positioning, no local text
// sizing. A prop that violates a hard limit makes layoutShot() throw and
// the render fails — that is the enforcement mechanism.

import React, { useEffect, useMemo, useState } from 'react';
import {
  AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import { layoutShot, validateTransitions } from './layout.mjs';
import { MARKER_GEOMETRY, dl2LabelOpacity } from './chart.mjs';
import { frontAt } from './animated-line-chart.mjs';
import { flowPoint, heroStateAt } from './hero-object.mjs';
// The count formatter comes from the ONE authoritative module
// (src/format.mjs), the same module layout.mjs measures with —
// rendered string = measured string by construction (post-E8
// fix build, shora synthesis decision 4).
import { formatCountValue, formatDeclaredCount } from './format.mjs';
import { backdropTable, defaultCamera, lerp, springAt, springProgress, springTable } from './camera.mjs';
// Scene-as-event helpers (motion prototype): used only when a shot
// carries an event prop; absent, none of these paths runs.
import { ICONS, cameraPathAt, parallaxLayer, transitionStyles } from './events.mjs';
import {
  BP_AMBER, BP_INK, BP_MUTED, BP_NAVY, BP_RAISED, BP_SURFACE,
  FONT_CSS, GOLD, GRADE_FILTER, INK, LINE_HEIGHT, MUTED, PLATE_BG, PLATE_BG_FROSTED,
  STATUS_NEGATIVE, STATUS_POSITIVE,
} from './theme';
// @remotion/layout-utils is vendored with the library (vendor/@remotion/
// layout-utils) and copied into the host project's node_modules by the
// pilot prep step; see docs/FROZEN_FORMAT_V1.md.
// @ts-ignore - vendored package, no bundled types resolution in host
import { fitText as luFitText, fitTextOnNLines } from '@remotion/layout-utils';
import {
  EASE, SPRING, TextLockedHighlight, progressAt,
  DossierCastGrid as DossierCastGridView, PrimaryArtifactCard as PrimaryArtifactCardView,
} from './templates/storytelling';
// Second storytelling set (owner 2027-01-01): imported by file, never
// through the registry index.
import { FlowNetworkDiagram as FlowNetworkDiagramView } from './templates/storytelling/FlowNetworkDiagram';
import { MapLocationZoom as MapLocationZoomView } from './templates/storytelling/MapLocationZoom';
import { CodeSpecTerminal as CodeSpecTerminalView } from './templates/storytelling/CodeSpecTerminal';

export type ShotData = {
  shot_id: string;
  template: string;
  duration_s: number;
  asset?: { file: string } | null;
  credit?: string | null;
  props: any;
};

type El = {
  id: string; kind: string; role?: string; text?: string;
  fontKey?: string; fontSize?: number; plate?: boolean; frosted?: boolean;
  file?: string; highlight?: boolean;
  bbox: { x: number; y: number; w: number; h: number };
  frames: { from: number; to: number };
};

const easeInOut = Easing.bezier(0.42, 0, 0.58, 1);

function elOpacity(frame: number, el: El, fadeIn = 5, fadeOut = 5) {
  const a = interpolate(frame, [el.frames.from, el.frames.from + fadeIn], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  const b = interpolate(frame, [el.frames.to - fadeOut, el.frames.to], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  return Math.min(a, b);
}

const box = (el: El): React.CSSProperties => ({
  position: 'absolute', left: el.bbox.x, top: el.bbox.y, width: el.bbox.w, height: el.bbox.h,
});

/* Fit-or-fail backstop (2026-11-21 steer): the deterministic PIL-metric
 * engine in layout.mjs is the primary measurement and the one the manifest
 * shares; @remotion/layout-utils fitText / fitTextOnNLines re-measure the
 * same text in the browser with the actually-loaded font. If the browser
 * says the placed size does not fit the placed box, the render throws —
 * the E1 clipped-card defect class becomes a render error, not a finding.
 * A font-not-loaded error skips the guard for that pass (the deterministic
 * engine and the validator remain the gate); a measured overflow throws. */
const FIT_META: Record<string, { family: string; weight: number; style?: string }> = {
  playfair700: { family: 'Playfair Display', weight: 700 },
  playfair900: { family: 'Playfair Display', weight: 900 },
  garamond400: { family: 'EB Garamond', weight: 400 },
  garamond400i: { family: 'EB Garamond', weight: 400, style: 'italic' },
  garamond700: { family: 'EB Garamond', weight: 700 },
};
const fitCache = new Map<string, number | null>();
/* Fonts-ready gate (root-fix build, 2026-11-23; lesson L382 item 1):
 * a measurement taken before document.fonts.ready can silently be a
 * FALLBACK-font measurement — @remotion/layout-utils' fallback
 * detection only fires for strings with more than 4 unique
 * characters, so a short string ("6%", 2 unique chars) measured
 * early returned the fallback serif's width and fitCache then held
 * that wrong width for the whole chunk process; every frame of the
 * shot threw FIT FAIL and two E1 chunks died. Two-part fix:
 * (1) FrozenShot holds the render with delayRender until
 * document.fonts.ready resolves, so no frame is ever captured
 * pre-fonts; (2) fitGuard itself refuses to measure — and above
 * all refuses to CACHE a measurement — before the ready flag is
 * set, so no pre-ready pass (metadata, a stray early render) can
 * poison the cache. */
let fontsReadyFlag = false;

/* Face-load forcing (stability build, 2026-11-24; hardening (a),
 * the E7_32 root cause in docs/DECISIONS.md 2026-11-24):
 * document.fonts.ready resolves when no loads are PENDING — it
 * does not prove any particular face is loaded. A face nobody has
 * used yet is simply absent, and a short string measured in that
 * state is measured against the fallback serif: E7_32's "153"
 * priced at 224.5px (0.5em-digit fallback) against its 219px box
 * and FIT FAILed a whole chunk, while a chunk whose earlier shots
 * had already forced Playfair 900 to load measured the same
 * string correctly — chunk-position-dependent. So before the
 * ready flag may be set, every face fitGuard can measure with is
 * explicitly loaded with a glyph-rich probe string (digits,
 * currency, punctuation — the short-string glyph set), and
 * fitGuard below additionally refuses to measure or cache a
 * string of <= 4 unique characters unless fonts.check proves
 * the face is loaded for that exact text. */
const FONT_LOAD_PROBE = 'AgRqWw0923456789%$.,;:!?—–-()\'"%';

function fontSpec(meta: { family: string; weight: number; style?: string }, px = 100) {
  return `${meta.style ? 'italic ' : ''}${meta.weight} ${px}px "${meta.family}"`;
}

function useFontsReady() {
  const [handle] = useState(() => delayRender('frozen-format: waiting for document.fonts.ready'));
  useEffect(() => {
    let live = true;
    (async () => {
      try {
        await document.fonts.ready;
        await Promise.all(Object.values(FIT_META).map((meta) =>
          document.fonts.load(fontSpec(meta), FONT_LOAD_PROBE)));
      } catch {
        /* a failed load leaves fitGuard in its skip mode for the
         * affected face — the deterministic engine stays the gate */
      }
      fontsReadyFlag = true;
      if (live) continueRender(handle);
    })();
    return () => { live = false; };
  }, [handle]);
}

function fitGuard(el: El, letterSpacingPx = 0) {
  if (!el.fontKey || !el.fontSize || !el.text) return;
  const meta = FIT_META[el.fontKey];
  if (!meta) return;
  if (!fontsReadyFlag) return; // never measure or cache before fonts are ready
  /* Glyph-true load gate (library v2.5, the BLOCK-2 skip path):
   * a face counts as loaded only for the glyphs THIS element's
   * text actually uses — the probe is the element's own text.
   * Through v2.4 the check ran only for strings of <= 4 unique
   * characters (the fallback-blind spot, hardening (a)) and the
   * face-load preload used one fixed probe string holding almost
   * none of a typical label's lowercase glyphs; a long label could
   * then be measured against a face whose subsets for its glyphs
   * were not loaded, throw inside layout-utils, and have that
   * failure CACHED as a permanent skip for the whole chunk — the
   * two clipped E9 NumberCard labels sailed through. Now every
   * element is checked against its own glyphs; an unproven face
   * kicks the load for that exact text and skips THIS pass
   * without caching anything. */
  let loaded = false;
  try {
    loaded = document.fonts.check(fontSpec(meta, el.fontSize), el.text);
  } catch {
    loaded = false;
  }
  if (!loaded) {
    try {
      void document.fonts.load(fontSpec(meta, el.fontSize), el.text);
    } catch { /* skip this pass */ }
    return;
  }
  const lines = Math.max(1, Math.round(el.bbox.h / (el.fontSize * LINE_HEIGHT[el.fontKey])));
  const key = [el.text, el.fontKey, el.fontSize, Math.round(el.bbox.w), lines, letterSpacingPx].join('|');
  if (!fitCache.has(key)) {
    let got: number | null = null;
    try {
      const common: any = {
        fontFamily: meta.family, fontWeight: meta.weight, validateFontIsLoaded: true,
        letterSpacing: letterSpacingPx ? `${letterSpacingPx}px` : undefined,
        additionalStyles: meta.style ? { fontStyle: meta.style } : undefined,
      };
      const r = lines <= 1
        ? luFitText({ text: el.text, withinWidth: el.bbox.w, ...common })
        : fitTextOnNLines({ text: el.text, maxLines: lines, maxBoxWidth: el.bbox.w, maxFontSize: el.fontSize + 60, ...common });
      got = r.fontSize;
    } catch {
      got = null; // measurement unavailable this pass: skip WITHOUT
      // caching — a cached null was a permanent skip (v2.5 fix)
    }
    if (got !== null) fitCache.set(key, got);
  }
  const got = fitCache.get(key);
  if (got !== null && got !== undefined && got < el.fontSize - 0.5) {
    throw new Error(`FIT FAIL: "${el.text}" placed at ${el.fontSize}px in a ${Math.round(el.bbox.w)}px box, browser fit says ${got.toFixed(1)}px`);
  }
}

const TextEl: React.FC<{ el: El; color?: string; align?: string; letterSpacing?: number; shadow?: boolean }> =
  ({ el, color = INK, align = 'left', letterSpacing = 0, shadow = false }) => {
    const frame = useCurrentFrame();
    if (!el.fontKey || !el.fontSize) return null;
    fitGuard(el, letterSpacing);
    /* Single-line elements render nowrap (library v2.5, BLOCK-2):
     * a label laid out for exactly one line must never wrap its
     * last word onto a second line that overflow:hidden then clips
     * invisibly — E9's "the Fed's gold count" rendered as "the
     * Fed's gold". On one line, an over-wide text stays visible as
     * overflow and fitGuard's single-line measurement (plus the
     * render-level text check) can catch it; multi-line elements
     * keep pre-wrap. */
    const elLines = Math.max(1, Math.round(el.bbox.h / (el.fontSize * LINE_HEIGHT[el.fontKey])));
    /* Blueprint Error E1 render (2026-12-24): two clip classes
     * remained. (1) A single-line box sized to advance widths cut
     * the italic overhang and the trailing CSS tracking
     * ("Deepwater Horizo"); layout now widens those boxes, and a
     * single-line element no longer clips at all — overflow stays
     * VISIBLE, as the v2.5 note above always intended, so any
     * residual over-width shows instead of silently eating glyphs.
     * (2) A multi-line box let the BROWSER re-wrap the text, so its
     * break could differ from layout's and the extra line was
     * clipped by the box height ("AT 9:47 A"). When layout recorded
     * its lines, they are painted verbatim (white-space: pre), so
     * the break on screen is the break layout measured. */
    const laid = (el as any).lines as string[] | undefined;
    const body = laid && laid.length ? laid.join('\n') : el.text;
    return (
      <div style={{
        ...box(el), ...FONT_CSS[el.fontKey], fontSize: el.fontSize, color,
        lineHeight: `${el.fontSize * LINE_HEIGHT[el.fontKey]}px`,
        letterSpacing, textAlign: align as any, opacity: elOpacity(frame, el),
        textShadow: shadow ? '0 2px 10px rgba(0,0,0,0.85)' : undefined,
        whiteSpace: laid && laid.length ? 'pre' : (elLines <= 1 ? 'nowrap' : 'pre-wrap'),
        overflow: elLines <= 1 ? 'visible' : 'hidden',
      }}>{body}</div>
    );
  };

const PlateEl: React.FC<{ el: El; radius?: number }> = ({ el, radius = 3 }) => {
  const frame = useCurrentFrame();
  const { height } = useVideoConfig();
  // Frosted text-backing plates (format v1.7, pilot iteration -07):
  // the layout engine flags text-backing plates (statement / caption /
  // card / value) frosted; the plate turns translucent and the
  // background blurs beneath it, so the image ghosts through instead
  // of a solid black slab. Blur scales with the render height so the
  // treatment is identical at sample and full-res scales. Chart
  // plates and the credit plate are never flagged.
  if ((el as any).frosted) {
    const blur = Math.max(2, Math.round(12 * (height / 1080)));
    return (
      <div style={{
        ...box(el), background: PLATE_BG_FROSTED, borderRadius: radius,
        backdropFilter: `blur(${blur}px) saturate(0.85) brightness(0.94)`,
        WebkitBackdropFilter: `blur(${blur}px) saturate(0.85) brightness(0.94)`,
        boxShadow: '0 6px 30px rgba(0,0,0,0.45)', opacity: elOpacity(frame, el),
      }} />
    );
  }
  return (
    <div style={{
      ...box(el), background: PLATE_BG, borderRadius: radius,
      boxShadow: '0 6px 30px rgba(0,0,0,0.45)', opacity: elOpacity(frame, el),
    }} />
  );
};

// Baked backdrop camera (src/camera.mjs backdropTable: half
// critically-damped spring, half linear): the motion history is a
// precomputed table, so the drift is frame-deterministic.
// Only background layers ever move — text is never transformed.
// Camera path (pilot iteration -05): the layout engine records the
// backdrop camera on the element (props.camera in the shot data, else
// the historical seed drift); render exactly that path, so the
// manifest's camera is the camera on screen. Shared by PhotoBg and
// the MapShot layer (format v2.0): ONE code path computes the camera
// for every moving backdrop, so a layer glued to a backdrop can
// never drift from it.
function useBackdropCamera(shot: ShotData, kind: string) {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  // Backdrop drift (2026-12-24): 0.5*spring + 0.5*linear, baked
  // (camera.mjs backdropTable) — the photo keeps moving until the
  // cut instead of stalling in the last 2-3 s. Same endpoints.
  const table = useMemo(() => backdropTable(shot.duration_s), [shot.duration_s]);
  const p = springAt(table, frame / fps, shot.duration_s);
  const cam = useMemo(() => {
    try {
      const l = layoutShot(shot as any, { width, height, fps }) as { elements: El[] };
      return (l.elements.find((e) => e.kind === kind) as any)?.camera as
        { scaleFrom: number; scaleTo: number; txFrom: number; txTo: number; tyFrom?: number; tyTo?: number } | undefined;
    } catch { return undefined; }
  }, [shot, width, height, fps, kind]);
  if (cam) {
    return { scale: lerp(cam.scaleFrom, cam.scaleTo, p), tx: lerp(cam.txFrom, cam.txTo, p), ty: lerp(cam.tyFrom ?? 0, cam.tyTo ?? 0, p) };
  }
  // Fallback (2026-12-24): when no layout camera could be read, the
  // renderer takes the SAME default move layout records — the
  // eight-move cinematic rotation in camera.mjs (pans left/right/
  // up/down, push-in/pull-out with drift, diagonal zoom+pan), every
  // move bounded inside the cover scale so no black edge can show.
  // The old fallback was a zoom in/out with ty 0 only.
  const d = defaultCamera(shot.shot_id);
  return {
    scale: lerp(d.scaleFrom, d.scaleTo, p),
    tx: lerp(d.txFrom, d.txTo, p),
    ty: lerp(d.tyFrom, d.tyTo, p),
  };
}

const PhotoBg: React.FC<{ shot: ShotData; dim?: number }> = ({ shot, dim = 1 }) => {
  const { scale, tx, ty } = useBackdropCamera(shot, 'photo');
  const ev = useEventPhoto(shot);
  if (!shot.asset) return null;
  if ((shot.props as any)?.fit === 'contain') return <DiagramBg shot={shot} dim={dim} scale={scale} tx={tx} ty={ty} />;
  if (ev) return <EventPhotoBg shot={shot} dim={dim} ev={ev} />;
  // Focal point (root-fix build, 2026-11-23): props.focal {x, y}
  // in [0, 1] image coordinates becomes the cover crop's
  // object-position, so a portrait's face can be held in frame by
  // data instead of by swapping the asset (the E1 Fisher case).
  // layout.mjs validates the range and records the focal on the
  // photo element; absent, the crop stays centre-locked as before.
  const focal = (shot.props as any)?.focal as { x: number; y: number } | undefined;
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: BP_NAVY }}>
      <Img src={staticFile(`img/${shot.asset.file}`)} style={{
        width: '100%', height: '100%', objectFit: 'cover',
        objectPosition: focal ? `${focal.x * 100}% ${focal.y * 100}%` : undefined,
        transform: `translate(${tx}%, ${ty}%) scale(${scale})`,
        filter: GRADE_FILTER.replace('0.97', String(0.97 * dim)),
      }} />
    </AbsoluteFill>
  );
};

// MapShot layer (format v2.0, flaw F5): the map image and everything
// drawn ON the map (the route) live inside ONE div carrying the
// backdrop camera transform, so the route is glued to the map by
// construction. Before v2.0 the route was a sibling overlay in raw
// screen coordinates — and the map underneath it moved on the legacy
// seed drift, its camera not even recorded — so the line visibly
// slid against the map whenever the camera moved.
const MapLayer: React.FC<{ shot: ShotData; children?: React.ReactNode }> = ({ shot, children }) => {
  const { scale, tx, ty } = useBackdropCamera(shot, 'map');
  if (!shot.asset) return null;
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: BP_NAVY }}>
      <div style={{ position: 'absolute', inset: 0, transform: `translate(${tx}%, ${ty}%) scale(${scale})` }}>
        <Img src={staticFile(`img/${shot.asset.file}`)} style={{
          width: '100%', height: '100%', objectFit: 'cover',
          filter: GRADE_FILTER.replace('0.97', String(0.97 * 0.92)),
        }} />
        {children}
      </div>
    </AbsoluteFill>
  );
};

// Blueprint Error matte (2026-12-24): deep navy with a fine
// engineering grid and a soft centre lift — the channel's own
// ground for the end card and the diagram sheet. MatteBg below is
// its lifted sibling for the text-only graphic cards.
const BlueprintMatte: React.FC = () => (
  <AbsoluteFill style={{
    backgroundColor: BP_NAVY,
    backgroundImage: [
      `radial-gradient(ellipse at 50% 42%, rgba(24,50,79,0.85) 0%, rgba(16,36,60,0.55) 45%, transparent 75%)`,
      'repeating-linear-gradient(0deg, rgba(248,250,252,0.07) 0 1px, transparent 1px 240px)',
      'repeating-linear-gradient(90deg, rgba(248,250,252,0.07) 0 1px, transparent 1px 240px)',
      'repeating-linear-gradient(0deg, rgba(248,250,252,0.035) 0 1px, transparent 1px 48px)',
      'repeating-linear-gradient(90deg, rgba(248,250,252,0.035) 0 1px, transparent 1px 48px)',
      `radial-gradient(ellipse at 50% 45%, ${BP_RAISED} 0%, ${BP_SURFACE} 55%, ${BP_NAVY} 100%)`,
    ].join(', '),
  }} />
);

// Diagram framing (props.fit 'contain', 2026-12-24): the WHOLE
// diagram is shown — no cover crop at the left/right edges — as an
// ivory sheet on the blueprint matte. The sheet sits in the frame's
// upper area and the bottom band (caption + credit) is reserved, so
// a caption never lands on the diagram's centre. The sheet hugs the
// image (max-width/max-height, aspect kept), so a PDF figure's own
// white margins read as the sheet's border instead of raw white
// bars against the frame edge. The backdrop camera moves the sheet
// on the same recorded path; at its widest (scale 1.12, ±2.2%) the
// sheet stays inside the frame.
const DiagramBg: React.FC<{ shot: ShotData; dim: number; scale: number; tx: number; ty: number }> =
  ({ shot, dim, scale, tx, ty }) => (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <BlueprintMatte />
      <div style={{
        position: 'absolute', left: '9%', right: '9%', top: '6%', bottom: '17%',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        transform: `translate(${tx}%, ${ty}%) scale(${scale})`,
      }}>
        <Img src={staticFile(`img/${shot!.asset!.file}`)} style={{
          maxWidth: '100%', maxHeight: '100%', width: 'auto', height: 'auto',
          objectFit: 'contain', boxSizing: 'border-box',
          background: BP_INK, padding: 10, borderRadius: 3,
          outline: '2px solid rgba(245,158,11,0.55)', outlineOffset: 6,
          boxShadow: '0 18px 60px rgba(0,0,0,0.55)',
          filter: GRADE_FILTER.replace('0.97', String(0.97 * dim)),
        }} />
      </div>
    </AbsoluteFill>
  );

// Card matte (2026-12-24, Blueprint Error unification): the ground
// for every graphic card with no photo asset — NumberCard(2),
// QuoteCard, KineticStatement (hero diagrams included), and every
// chart template (TimelineChart2 etc.). Deep navy with the subtle
// blueprint grid and a centre lift kept bright enough that a
// text-only card never reads as a black screen (check_render C:
// mean luma above gates.blackscreen_mean_max). It replaces the
// Time And Ledger warm brown/gold matte. Amber and ivory stay
// accents on top; none is mixed into the ground.
const MatteBg: React.FC = () => (
  <AbsoluteFill style={{
    backgroundColor: BP_NAVY,
    backgroundImage: [
      'radial-gradient(ellipse at 50% 40%, rgba(34,68,104,0.85) 0%, rgba(20,44,72,0.55) 45%, transparent 75%)',
      'repeating-linear-gradient(0deg, rgba(248,250,252,0.06) 0 1px, transparent 1px 240px)',
      'repeating-linear-gradient(90deg, rgba(248,250,252,0.06) 0 1px, transparent 1px 240px)',
      'repeating-linear-gradient(0deg, rgba(248,250,252,0.03) 0 1px, transparent 1px 48px)',
      'repeating-linear-gradient(90deg, rgba(248,250,252,0.03) 0 1px, transparent 1px 48px)',
      `radial-gradient(ellipse at 50% 44%, #24486E 0%, ${BP_SURFACE} 55%, ${BP_NAVY} 100%)`,
    ].join(', '),
  }} />
);

// QuoteCard standard backdrop (root-fix build, 2026-11-23): the
// banked atmosphere image the layout engine picked for this shot
// (element kind 'backdrop', its file recorded in the manifest),
// rendered still and dimmed under the quote — the treatment the
// owner's banked set was made for. No camera: the backdrop is
// atmosphere, not evidence.
const BackdropBg: React.FC<{ file: string; dim?: number }> = ({ file, dim = 0.8 }) => (
  <AbsoluteFill style={{ overflow: 'hidden', background: BP_NAVY }}>
    <Img src={staticFile(`img/${file}`)} style={{
      width: '100%', height: '100%', objectFit: 'cover',
      filter: GRADE_FILTER.replace('0.97', String(0.97 * dim)),
    }} />
  </AbsoluteFill>
);

// Bottom-left credit (owner style ruling, pilot iteration -02;
// geometry corrected in iteration -03): a gold VERTICAL bar at the
// left edge of the credit text, both inside the plate the layout
// engine boxed. The rule geometry rides on the element (el.rule) so
// the render draws exactly what the manifest describes. The plate is
// near-opaque: at 0.72 alpha it washed out over bright document pages
// (the -02 B6_C2 credit) even where the boxes did not overlap.
const CreditEl: React.FC<{ el: El }> = ({ el }) => {
  const frame = useCurrentFrame();
  // LetterSpacing at the layout's scale (recorded on the element);
  // the 0.6 fallback is the pre-fix 1080 value for old manifests.
  const ls = (el as any).letterSpacing ?? 0.6;
  fitGuard(el, ls);
  const rule = (el as any).rule as { w: number; h: number; gap: number; padX: number; padY: number } | undefined;
  return (
    <div style={{
      ...box(el), background: 'rgba(10,11,13,0.92)', borderRadius: 2,
      display: 'flex', flexDirection: 'row', alignItems: 'center',
      padding: rule ? `${rule.padY}px ${rule.padX}px` : undefined,
      boxSizing: 'border-box',
      opacity: elOpacity(frame, el, 6, 4),
    }}>
      {rule ? <div style={{ width: rule.w, height: rule.h, background: BP_AMBER, flexShrink: 0 }} /> : null}
      <div style={{
        ...FONT_CSS.garamond400, fontSize: el.fontSize, color: MUTED, letterSpacing: ls,
        whiteSpace: 'nowrap', marginLeft: rule ? rule.gap : 0,
      }}>{el.text}</div>
    </div>
  );
};

function useLayout(shot: ShotData) {
  const { width, height, fps } = useVideoConfig();
  return useMemo(
    () => layoutShot(shot as any, { width, height, fps }) as { elements: El[] },
    [shot, width, height, fps],
  );
}

function pick(elements: El[], kind: string, role?: string) {
  return elements.find((e) => e.kind === kind && (role === undefined || e.role === role));
}
function pickAll(elements: El[], kind: string) {
  return elements.filter((e) => e.kind === kind);
}

/* ------------------------------- templates ------------------------------- */

export const PhotoFull: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const caption = pick(elements, 'text', 'caption');
  const plate = elements.find((e) => e.id.endsWith(':caption-plate'));
  const credit = pick(elements, 'credit');
  return (
    <AbsoluteFill>
      <PhotoBg shot={shot} />
      {plate ? <PlateEl el={plate} radius={6} /> : null}
      {caption ? <TextEl el={caption} color={BP_AMBER} align="center" letterSpacing={caption.fontSize ? caption.fontSize * 0.1 : 0} /> : null}
      <EventLayer elements={elements} />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const PhotoCard: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const plate = elements.find((e) => e.id.endsWith(':card-plate'));
  const title = pick(elements, 'text', 'card-title');
  const sub = pick(elements, 'text', 'card-subline');
  const credit = pick(elements, 'credit');
  // Text is never transformed (the E1 shaking-card class): the card fades
  // in via PlateEl/TextEl opacity only; the spring camera moves the photo.
  return (
    <AbsoluteFill>
      <PhotoBg shot={shot} />
      {plate ? <PlateEl el={plate} /> : null}
      {title ? <TextEl el={title} shadow /> : null}
      {sub ? <TextEl el={sub} color={MUTED} shadow /> : null}
      <EventLayer elements={elements} />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const DocPage: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const doc = pick(elements, 'doc');
  const band = pick(elements, 'band');
  const caption = pick(elements, 'text', 'caption');
  const plate = elements.find((e) => e.id.endsWith(':caption-plate'));
  const credit = pick(elements, 'credit');
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const zoom = (doc as any)?.zoom as { z: number; cx: number; cy: number; land_s?: number } | undefined;
  // CAMERA VARIETY (post-E8 fix build, owner amendment 2026-11-24):
  // when the layout recorded a cam record (props.camera_move), the
  // camera interpolates z AND centre from cam.from to cam.to over
  // [0, cam.land_s] with the same baked spring, then holds — a
  // straight generalization of the push-in below. For push-in the
  // cam endpoints ARE the legacy endpoints (from = base view z=1
  // about the view centre, to = doc.zoom), so a push-in via cam
  // renders identically to the legacy path; without cam the legacy
  // path runs unchanged.
  const cam = (doc as any)?.cam as {
    move: string;
    from: { z: number; cx: number; cy: number };
    to: { z: number; cx: number; cy: number };
    land_s?: number;
  } | undefined;
  // LAND AND HOLD (iteration -06): the push-in runs the baked spring
  // over the layout-recorded landing window [0, zoom.land_s], NOT
  // the whole shot — at land_s the spring sits at 1 and the final
  // state holds for its reading time before the shot ends. (Before
  // -06 the spring ran over the full shot duration, so the page
  // reached full size only in the last frames and cut away unread.)
  const zoomDur = cam?.land_s ?? zoom?.land_s ?? shot.duration_s;
  const table = useMemo(() => springTable(zoomDur), [zoomDur]);
  const p = springAt(table, frame / fps, zoomDur);
  // BAND DRAW-ON (iteration -06; source record v2.11 Class I):
  // the highlight is DRAWN across the spoken lines left-to-right
  // over its recorded window (the band element's draw {from, to}),
  // following the same baked spring — a clip sweep, never a
  // complete rectangle fading in. The band rides inside the doc
  // div, so the draw tracks the zoom. It paints from the band
  // ELEMENT (its per-line segments, derived from the page's
  // measured ink by layout) — never from shot props: the paint
  // and the manifest are the same record by construction.
  const draw = (band as any)?.draw as { from: number; to: number } | undefined;
  const drawDur = draw ? Math.max(0.1, draw.to - draw.from) : 0;
  const drawTable = useMemo(
    () => (draw ? springTable(drawDur) : null),
    [draw, drawDur],
  );
  const drawP = draw ? springAt(drawTable, frame / fps - draw.from, drawDur) : 1;
  // Push-in (iteration -02; centre rule in iteration -04; visible
  // zoom restored in iteration -05): when the layout recorded a
  // zoom (target = props.focus, else the highlight band), the camera
  // (image layer only — the band rides inside the same wrapper) pushes in,
  // following the same baked spring as every other camera move. The
  // end state is computed by the layout engine and recorded as
  // doc.zoom, so the zoom that renders is the zoom the manifest
  // describes. Since iteration -04 the pivot is the document VIEW's
  // own centre — (zoom.cx, zoom.cy) IS that centre and never moves —
  // so the push-in lands on the document's centre by construction;
  // the data aims it via props.crop (the presented excerpt), never
  // by re-aiming the zoom at an off-center rect.
  // CAMERA AFFINE (doc-shake fix, 2026-12-07): the camera is kept as
  // one affine in doc-view coordinates — a doc-local point q lands
  // at (db.x + camBx + camScale * q.x, db.y + camBy + camScale * q.y)
  // on screen — so the identical motion can be re-expressed on any
  // element whose box sits at the doc box (see the render below).
  // The legacy no-target drift (scale about the view centre) is the
  // same affine with b = centre * (1 - scale).
  let camScale = 1 + 0.05 * p;
  let camBx = doc ? (doc.bbox.w / 2) * (1 - camScale) : 0;
  let camBy = doc ? (doc.bbox.h / 2) * (1 - camScale) : 0;
  const crop = (doc as any)?.crop as { x0: number; y0: number; x1: number; y1: number } | undefined;
  // Iteration -05: the zoom target may be the highlight band (no
  // focus prop) — the transform keys on the recorded zoom alone.
  if (doc && cam) {
    // Camera-variety path: from-state replaces the implicit legacy
    // start (base view, z=1 about the view centre). z and the
    // landed doc centre both lerp from -> to with progress p.
    const db = doc.bbox;
    const ox = db.w / 2;
    const oy = db.h / 2;
    const zp = cam.from.z + (cam.to.z - cam.from.z) * p;
    const cxp = cam.from.cx + (cam.to.cx - cam.from.cx) * p;
    const cyp = cam.from.cy + (cam.to.cy - cam.from.cy) * p;
    const tx = cxp - db.x - ox * zp;
    const ty = cyp - db.y - oy * zp;
    camScale = zp;
    camBx = tx;
    camBy = ty;
  } else if (doc && zoom) {
    const db = doc.bbox;
    const ox = db.w / 2;
    const oy = db.h / 2;
    const fcx = db.x + ox;
    const fcy = db.y + oy;
    const zp = 1 + (zoom.z - 1) * p;
    const cxp = fcx + (zoom.cx - fcx) * p;
    const cyp = fcy + (zoom.cy - fcy) * p;
    const tx = cxp - db.x - ox * zp;
    const ty = cyp - db.y - oy * zp;
    camScale = zp;
    camBx = tx;
    camBy = ty;
  }
  // DOC-SHAKE FIX (2026-12-07): the camera used to be a CSS
  // transform on the wrapper div around the page image. On heavily
  // downscaled scans (portrait pages shown at ~0.40x native) the
  // rendered frames alternate between two resampling states of the
  // downscaled image — a ±0.6–1.2 px 15 Hz square wave through the
  // whole hold, worst on the side of the page farthest from the
  // transform origin (owner report; measured on the E15 and E14
  // films — the investigation is recorded with the E15 Gate 5
  // notes). The states are per-render-page raster states of the
  // transformed layer: a single-page render of the identical shot
  // is bit-stable, and moving the transform onto the Img or
  // pre-scaling the asset does NOT remove the alternation (both
  // measured). What removes it is taking the image off the
  // transformed-layer path entirely: the camera is now expressed
  // as LAYOUT geometry — the wrapper is placed and sized by the
  // affine (left/top = db + b, width/height = db * scale) and the
  // image is painted into that box in normal flow, so every render
  // page paints the identical sampling. The affine is the same, so
  // every document point lands exactly where it landed before; the
  // band rides inside the wrapper in doc-view percentages exactly
  // as before (its one px-sized detail, the segment border, is
  // scaled by camScale to keep its on-screen weight).
  const dbv = doc?.bbox;
  const wrapBox = dbv ? {
    position: 'absolute' as const,
    left: dbv.x + camBx, top: dbv.y + camBy,
    width: dbv.w * camScale, height: dbv.h * camScale,
  } : undefined;
  return (
    // Blueprint Error surround (2026-12-24): the page sits on the
    // channel navy, not the legacy warm-black (check_render's
    // docpage content floor excludes this matte colour from ink).
    <AbsoluteFill style={{ background: BP_NAVY }}>
      {doc && shot.asset ? (
        <div style={{
          ...wrapBox,
          // The shadow used to ride the transform, which scaled its
          // offset and blur by the camera scale; the layout form
          // scales them explicitly so the shadow on screen is the
          // same at every point of the move.
          boxShadow: `0 ${10 * camScale}px ${60 * camScale}px rgba(0,0,0,0.6)`, overflow: 'hidden',
        }}>
          <Img src={staticFile(`img/${shot.asset.file}`)} style={crop ? {
            // Excerpt crop (iteration -04): the full page is scaled so
            // the recorded crop rect exactly fills the doc view; the
            // band (positioned in view coordinates) rides on top.
            position: 'absolute', maxWidth: 'none',
            width: `${100 / (crop.x1 - crop.x0)}%`, height: `${100 / (crop.y1 - crop.y0)}%`,
            left: `${(-crop.x0 / (crop.x1 - crop.x0)) * 100}%`, top: `${(-crop.y0 / (crop.y1 - crop.y0)) * 100}%`,
            objectFit: 'fill', filter: GRADE_FILTER,
          } : {
            width: '100%', height: '100%', objectFit: 'fill', filter: GRADE_FILTER,
          }} />
          {band && doc ? (
            <div style={{
              position: 'absolute',
              left: `${((band.bbox.x - doc.bbox.x) / doc.bbox.w) * 100}%`,
              top: `${((band.bbox.y - doc.bbox.y) / doc.bbox.h) * 100}%`,
              width: `${(band.bbox.w / doc.bbox.w) * 100}%`,
              height: `${(band.bbox.h / doc.bbox.h) * 100}%`,
              opacity: elOpacity(frame, band, 8, 5),
              clipPath: draw ? `inset(0 ${(1 - drawP) * 100}% 0 0)` : undefined,
            }}>
              {((band as any).lines as Array<{ x: number; y: number; w: number; h: number }>).map((seg, i) => (
                <div key={i} style={{
                  position: 'absolute',
                  left: `${((seg.x - band.bbox.x) / band.bbox.w) * 100}%`,
                  top: `${((seg.y - band.bbox.y) / band.bbox.h) * 100}%`,
                  width: `${(seg.w / band.bbox.w) * 100}%`,
                  height: `${(seg.h / band.bbox.h) * 100}%`,
                  background: 'rgba(245,158,11,0.30)',
                  border: `${camScale * Math.max(2, doc.bbox.h * 0.004)}px solid rgba(245,158,11,0.95)`,
                  boxSizing: 'border-box',
                }} />
              ))}
            </div>
          ) : null}
        </div>
      ) : null}
      {doc && shot.asset ? <DiagramLift shot={shot} doc={doc} elements={elements} /> : null}
      {plate ? <PlateEl el={plate} radius={6} /> : null}
      {caption ? <TextEl el={caption} color={BP_AMBER} align="center" letterSpacing={caption.fontSize ? caption.fontSize * 0.1 : 0} /> : null}
      <EventLayer elements={elements} />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const MapShot: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const plate = elements.find((e) => e.id.endsWith(':label-plate'));
  const label = pick(elements, 'text', 'label');
  const pathEl = pick(elements, 'path');
  const credit = pick(elements, 'credit');
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const pathTable = useMemo(() => {
    if (!pathEl) return null;
    return springTable(Math.max(0.1, (pathEl.frames.to - pathEl.frames.from) / fps));
  }, [pathEl, fps]);
  const pts: [number, number][] = (shot.props.path?.points ?? []).map(
    ([x, y]: [number, number]) => [x * width, y * height] as [number, number],
  );
  let pathNode: React.ReactNode = null;
  if (pathEl && pts.length > 1) {
    const total = pts.reduce((a, pt, i) => (i === 0 ? 0 : a + Math.hypot(pt[0] - pts[i - 1][0], pt[1] - pts[i - 1][1])), 0);
    // The traveling coin follows the baked spring: it decelerates into its
    // destination instead of arriving at constant speed.
    const winS = Math.max(0.1, (pathEl.frames.to - pathEl.frames.from) / fps);
    const prog = pathTable ? springAt(pathTable, (frame - pathEl.frames.from) / fps, winS) : 0;
    let walked = 0;
    let dot = pts[pts.length - 1];
    for (let i = 1; i < pts.length; i++) {
      const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      if (walked + seg >= prog * total) {
        const t = seg === 0 ? 0 : (prog * total - walked) / seg;
        dot = [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
        break;
      }
      walked += seg;
    }
    const d = `M ${pts.map((pt) => pt.join(' ')).join(' L ')}`;
    const pulseFrac = ((frame % 36) + 36) % 36 / 36;
    // Series motif: a gold coin travels the route; each documented point
    // glows as the coin passes it.
    // Route visibility (format v2.0, flaw F5): the old line was a
    // 2.6 px gold core inside a translucent gold halo — over a busy
    // antique map it washed out. The route now wears a dark casing
    // (10 px, near-opaque) under a 4 px gold core, the cartographic
    // convention for a route that must read over any terrain.
    pathNode = (
      <svg style={{ position: 'absolute', inset: 0 }} width={width} height={height}>
        <path d={d} fill="none" stroke="rgba(13,11,8,0.88)" strokeWidth={10} strokeLinecap="round"
          strokeDasharray={total} strokeDashoffset={total * (1 - prog)} />
        <path d={d} fill="none" stroke={BP_AMBER} strokeWidth={4} strokeLinecap="round"
          strokeDasharray={total} strokeDashoffset={total * (1 - prog)} />
        {pts.map((pt, i) => (
          <circle key={i} cx={pt[0]} cy={pt[1]} r={4.5} fill={BP_AMBER} opacity={0.95} stroke="rgba(13,11,8,0.88)" strokeWidth={1.6} />
        ))}
        <circle cx={dot[0]} cy={dot[1]} r={15 + pulseFrac * 15} fill="none"
          stroke="rgba(245,158,11,0.55)" strokeWidth={2} opacity={0.55 * (1 - pulseFrac)} />
        <g>
          <circle cx={dot[0]} cy={dot[1]} r={13} fill={BP_AMBER} stroke="#92400E" strokeWidth={2} />
          <circle cx={dot[0]} cy={dot[1]} r={8.6} fill="none" stroke="rgba(120,53,15,0.85)" strokeWidth={1.6} />
          <polygon
            points="0,-4.6 1.2,-1.2 4.6,0 1.2,1.2 0,4.6 -1.2,1.2 -4.6,0 -1.2,-1.2"
            transform={`translate(${dot[0]} ${dot[1]})`}
            fill="#92400E"
          />
        </g>
      </svg>
    );
  }
  return (
    <AbsoluteFill>
      <MapLayer shot={shot}>{pathNode}</MapLayer>
      {plate ? <PlateEl el={plate} /> : null}
      {label ? <TextEl el={label} color={BP_AMBER} letterSpacing={label.fontSize ? label.fontSize * 0.08 : 0} /> : null}
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const NumberCard: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  // Per-element plates (post-E8 fix build): the value and the
  // label each carry their own plate element, hugging that
  // element and timed to its onset — render every plate the
  // layout emitted, never a single union slab.
  const plates = elements.filter((e) => e.kind === 'plate');
  const value = pick(elements, 'text', 'value');
  const label = pick(elements, 'text', 'value-label');
  const credit = pick(elements, 'credit');
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  let valueText = value?.text ?? '';
  const v = shot.props.value;
  if (value) fitGuard(value);
  if (value && v?.anchors) {
    // Anchored count (owner 2026-12-15: numbers ANIMATE):
    // smoothstep count between the real anchored values,
    // landing exactly on each anchor at its narration beat,
    // final value held. Same math as format.mjs
    // anchoredCountValue — a held 0 jumping to final is the
    // defect this replaces.
    const m = /^(\D*)([\d,]+(?:\.\d+)?)(.*)$/.exec(v.text);
    if (m) {
      const t = frame / fps;
      const A = v.anchors as { value: number; at: number }[];
      let val = A[A.length - 1].value;
      if (t <= A[0].at) val = A[0].value;
      else for (let i = 1; i < A.length; i++) {
        if (t < A[i].at) {
          const span = A[i].at - A[i - 1].at;
          const x = span > 0 ? (t - A[i - 1].at) / span : 1;
          const e = x * x * (3 - 2 * x);
          val = A[i - 1].value + (A[i].value - A[i - 1].value) * e;
          break;
        }
      }
      valueText = formatDeclaredCount(m[1], val, m[3], m[2]);
    }
  }
  // A free count (v.count, no anchors) reveals its FINAL value
  // only — valueText stays the declared text; counting up
  // through invented intermediates is deleted.
  return (
    <AbsoluteFill>
      {shot.asset ? <PhotoBg shot={shot} dim={0.72} /> : <MatteBg />}
      {plates.map((p) => <PlateEl key={p.id} el={p} radius={8} />)}
      {value ? (
        <div style={{
          ...box(value), ...FONT_CSS.playfair900, fontSize: value.fontSize, color: BP_AMBER,
          lineHeight: `${(value.fontSize ?? 100) * LINE_HEIGHT.playfair900}px`,
          textAlign: 'center', opacity: elOpacity(frame, value),
        }}>{valueText}</div>
      ) : null}
      {label ? <TextEl el={label} color={INK} align="center" letterSpacing={label.fontSize ? label.fontSize * 0.06 : 0} /> : null}
      <EventLayer elements={elements} platesDrawn />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

const ChipEl: React.FC<{ el: El }> = ({ el }) => {
  const frame = useCurrentFrame();
  return (
    <div style={{
      ...box(el), overflow: 'hidden', borderRadius: 4, background: BP_NAVY,
      outline: `2px solid ${BP_AMBER}`, boxShadow: '0 12px 36px rgba(0,0,0,0.5)',
      opacity: elOpacity(frame, el, 6, 4),
    }}>
      <Img src={staticFile(`img/${(el as any).file}`)} style={{
        width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 0%',
        filter: GRADE_FILTER,
      }} />
    </div>
  );
};

const ExcerptLine: React.FC<{ el: El }> = ({ el }) => {
  const frame = useCurrentFrame();
  const r = (el as any).rule as { x: number; w: number } | undefined;
  // Text-locked spans (storytelling registry, 2027-01-01): the quoted
  // characters carry the marker, swept on the shared spring; a line
  // without spans renders exactly as before (legacy integer highlight).
  const spans = (el as any).spans as { start: number; end: number }[] | undefined;
  let body: React.ReactNode;
  if (spans && spans.length && el.fontKey && el.fontSize) {
    fitGuard(el, 0);
    body = (
      <TextLockedHighlight
        text={el.text || ''}
        spans={spans}
        frames={el.frames}
        color={el.highlight ? INK : MUTED}
        sweep={progressAt(frame, el.frames.from + SPRING.reveal, SPRING.sweep, EASE.spring)}
        style={{
          ...box(el), ...FONT_CSS[el.fontKey], fontSize: el.fontSize,
          lineHeight: `${el.fontSize * LINE_HEIGHT[el.fontKey]}px`,
          opacity: elOpacity(frame, el), overflow: 'visible',
        }}
      />
    );
  } else {
    body = <TextEl el={el} color={el.highlight ? INK : MUTED} />;
  }
  return (
    <>
      {el.highlight && r ? (
        <div style={{
          position: 'absolute', left: r.x, top: el.bbox.y, width: r.w, height: el.bbox.h,
          background: BP_AMBER, opacity: elOpacity(frame, el, 6, 4),
        }} />
      ) : null}
      {body}
    </>
  );
};

export const QuoteCard: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  // Per-element plates (post-E8 fix build): quote and attribution
  // each carry their own plate element — render them all.
  const plates = elements.filter((e) => e.kind === 'plate');
  const backdrop = elements.find((e) => e.kind === 'backdrop');
  const quote = pick(elements, 'text', 'quote');
  const attr = pick(elements, 'text', 'attribution');
  const credit = pick(elements, 'credit');
  // Source-scan chip (RULES S23 amendment 2026-12-30): the scan
  // small, as provenance, with its citation — never the reading.
  const chip = elements.find((e) => e.kind === 'chip');
  const cite = pick(elements, 'text', 'chip-citation');
  // Source excerpt (e10 delta fix 7, amends S23's chip): the
  // passage typeset readable on its own plate, the quoted line
  // highlighted (700 weight, INK, amber rule), context MUTED,
  // citation kept beneath.
  const excerptLines = elements.filter((e) => e.kind === 'text' && e.role === 'excerpt');
  const excerptCite = pick(elements, 'text', 'excerpt-citation');
  return (
    <AbsoluteFill>
      {shot.asset ? <PhotoBg shot={shot} dim={0.8} />
        : backdrop?.file ? <BackdropBg file={backdrop.file} dim={0.8} />
        : <MatteBg />}
      {plates.map((p) => <PlateEl key={p.id} el={p} radius={8} />)}
      {quote ? <TextEl el={quote} color={INK} /> : null}
      {attr ? <TextEl el={attr} color={BP_AMBER} align="right" letterSpacing={attr.fontSize ? attr.fontSize * 0.08 : 0} /> : null}
      {chip ? <ChipEl el={chip} /> : null}
      {cite ? <TextEl el={cite} color={MUTED} align="right" /> : null}
      {excerptLines.map((e) => <ExcerptLine key={e.id} el={e} />)}
      {excerptCite ? <TextEl el={excerptCite} color={MUTED} align="right" /> : null}
      <EventLayer elements={elements} />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const KineticStatement: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  // Per-line plates + per-line text elements (library fix,
  // 2026-11-23): the layout emits one plate and one text element per
  // wrapped line, each entering with its own line's first word, so
  // no plate area ever sits empty ahead of its text.
  const plates = elements.filter((e) => e.kind === 'plate' && e.id.includes(':statement-plate'));
  const lineEls = elements
    .filter((e) => e.kind === 'text' && e.role === 'statement')
    .sort((a, b) => ((a as any).lineIndex ?? 0) - ((b as any).lineIndex ?? 0));
  const credit = pick(elements, 'credit');
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const groups: { text: string; at: number }[] = shot.props.statement?.groups ?? [];
  const wordList: { text: string; at: number }[] | undefined = shot.props.statement?.words;
  for (const el of lineEls) fitGuard(el);
  const fullText = shot.props.statement?.text ?? lineEls.map((e) => e.text).join(' ');
  const words = fullText.split(/\s+/).filter(Boolean);
  const groupOf: number[] = [];
  if (!wordList && groups.length) {
    let gi = 0;
    let acc = '';
    for (const w of words) {
      acc = acc ? `${acc} ${w}` : w;
      groupOf.push(gi);
      if (acc === groups[gi]?.text) { gi = Math.min(gi + 1, groups.length - 1); acc = ''; }
    }
  }
  const wordSpan = (host: El, w: string, i: number, lastInLine: boolean) => {
    const g = groups.length ? groups[groupOf[i]] : null;
    let at: number;
    if (wordList) {
      const entry = wordList[i];
      if (!entry) {
        // No silent fallback (iteration -03): layout.mjs already
        // throws on a token/entry mismatch; a missing entry here is
        // the B6_C3 'not.' bug and must fail the render, not render
        // the word from frame 0.
        throw new Error(`${shot.shot_id}: statement.words has no entry for rendered token ${i} (${JSON.stringify(w)})`);
      }
      at = Math.round(entry.at * fps);
    } else {
      at = g ? Math.round(g.at * fps) : host.frames.from + Math.round((host.frames.to - host.frames.from) * (words.length <= 1 ? 0 : i / (words.length - 1)));
    }
    const o = interpolate(frame, [at, at + 7], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    const outO = interpolate(frame, [host.frames.to - 5, host.frames.to], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    return <span key={i} style={{ opacity: o * outO, marginRight: lastInLine ? 0 : '0.32em' }}>{w}</span>;
  };
  let tokOffset = 0;
  const lineNodes = lineEls.map((el) => {
    const toks = (el.text ?? '').split(/\s+/).filter(Boolean);
    const off = tokOffset;
    tokOffset += toks.length;
    return (
      <div key={el.id} style={{
        ...box(el),
        ...FONT_CSS.playfair700, fontSize: el.fontSize, color: INK,
        lineHeight: `${(el.fontSize ?? 50) * LINE_HEIGHT.playfair700}px`,
        textShadow: '0 2px 12px rgba(0,0,0,0.8)',
        textAlign: ((el as any).align ?? 'center') as any,
        whiteSpace: 'nowrap',
      }}>
        {toks.map((w, k) => wordSpan(el, w, off + k, k === toks.length - 1))}
      </div>
    );
  });
  return (
    <AbsoluteFill>
      {shot.asset ? <PhotoBg shot={shot} dim={0.8} /> : <MatteBg />}
      {plates.map((p) => <PlateEl key={p.id} el={p} radius={8} />)}
      {lineNodes}
      <EventLayer elements={elements} />
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const EndCard: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const kicker = pick(elements, 'text', 'kicker');
  const title = pick(elements, 'text', 'endcard-title');
  const sub = pick(elements, 'text', 'endcard-subline');
  return (
    <AbsoluteFill>
      {/* Blueprint Error palette (2026-12-24): the end card no longer
          inherits the Time And Ledger warm brown-gold matte. */}
      <BlueprintMatte />
      {kicker ? <TextEl el={kicker} color={BP_AMBER} align="center" letterSpacing={(kicker as any).letterSpacing ?? 6} /> : null}
      {title ? <TextEl el={title} color={BP_INK} align="center" /> : null}
      {sub ? <TextEl el={sub} color={BP_MUTED} align="center" /> : null}
    </AbsoluteFill>
  );
};

/* ---------------- chart templates (format v1.4) ----------------
 * Ported from the vendored Remocn registry. The components render
 * EXACTLY the geometry payload layout.mjs computed (points, rects,
 * paths, label boxes) — no local layout, no local data. Animation is
 * a draw-on: progress u follows the baked spring step response over
 * the chart's recorded draw window; at u = 1 the frame is the
 * complete static chart (static-first contract). */

const ChartLabel: React.FC<{ l: any }> = ({ l }) => (
  <div style={{
    position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h,
    ...FONT_CSS[l.fontKey], fontSize: l.size, color: l.color,
    lineHeight: `${l.h}px`, textAlign: l.align, whiteSpace: 'nowrap',
  }}>{l.text}</div>
);

const ChartEl: React.FC<{ el: El }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { width, height, fps: heroFps } = useVideoConfig();
  const anyEl = el as any;
  const g = anyEl.geometry;
  const d = anyEl.drawFrames ?? el.frames;
  const raw = d.to > d.from ? (frame - d.from) / (d.to - d.from) : 1;
  const u = springProgress(Math.min(1, Math.max(0, raw)));
  const baseO = elOpacity(frame, el);
  const fade = Math.min(1, Math.max(0, (u - 0.55) / 0.45)) * baseO;
  if (!g) return null;
  const stag = (i: number, n = 0.07) => Math.min(1, Math.max(0, u * (1 + n * 6) - i * n));
  let svg: React.ReactNode = null;
  // AnimatedLineChart (v2.12): its front state, computed in its
  // case below and read by the label painter (a value callout
  // appears when the draw front passes its point — never before).
  let alcFront: any = null;
  // UnitGrid2 (fix-design v2 M13): the active state index,
  // computed in its case below and read by the label painter
  // (exactly one state's count label is visible at a time).
  let ug2Active = -1;
  // HeroObject (2026-12-30): per-beat progress at shot-local
  // time, read by the label painter (a stage / entry label shows
  // from its own beat).
  let heroState: any = null;
  switch (anyEl.chartKind) {
    case 'MoneyFlow': {
      const clipW = el.bbox.x + u * el.bbox.w;
      svg = (
        <g>
          <defs>
            <clipPath id={`${el.id}-clip`}><rect x={el.bbox.x} y={0} width={Math.max(0, clipW - el.bbox.x)} height={height} /></clipPath>
          </defs>
          <g clipPath={`url(#${el.id}-clip)`}>
            {g.bands.map((b: any, i: number) => (
              <polygon key={i} points={b.pts.map((p: number[]) => p.join(',')).join(' ')} fill={b.color} opacity={0.72} stroke="rgba(10,11,14,0.9)" strokeWidth={3} />
            ))}
          </g>
          {g.nodes.map((n: any, i: number) => (
            <rect key={i} x={n.x} y={n.y} width={n.w} height={n.h} fill={n.color} opacity={stag(i, 0.05)} />
          ))}
        </g>
      );
      break;
    }
    case 'MoneyFlow2': {
      // MoneyFlow2 (fix-design v2 M1/M4): every band paints on
      // its OWN binding window (win, frames) — no chart-window
      // stagger; the band's length encodes its value and ends
      // in a terminus tick; a hairline connector joins the
      // terminus to the target node. Unbound elements
      // (win: null) ride the chart window progress u.
      const winP = (w: any) => (w ? Math.min(1, Math.max(0, (frame - w.from) / Math.max(1, w.to - w.from))) : u);
      svg = (
        <g>
          <defs>
            {g.bands.map((b: any, i: number) => {
              const minX = Math.min(...b.pts.map((p: number[]) => p[0]));
              return (
                <clipPath key={i} id={`${el.id}-b${i}-clip`}>
                  <rect x={minX} y={0} width={Math.max(0, winP(b.win) * (b.termX - minX))} height={height} />
                </clipPath>
              );
            })}
          </defs>
          {g.connectors.map((c: any, i: number) => (
            <line key={`c${i}`} x1={c.x0} y1={c.y0} x2={c.x1} y2={c.y1} stroke="rgba(184,176,160,0.55)" strokeWidth={2} opacity={0.4 * winP(c.win)} />
          ))}
          {g.bands.map((b: any, i: number) => (
            <g key={i} clipPath={`url(#${el.id}-b${i}-clip)`}>
              <polygon points={b.pts.map((p: number[]) => p.join(',')).join(' ')} fill={b.color} opacity={0.72} stroke="rgba(10,11,14,0.9)" strokeWidth={3} />
            </g>
          ))}
          {g.termini.map((t: any, i: number) => (
            <line key={`t${i}`} x1={t.x} y1={t.y} x2={t.x} y2={t.y + t.h} stroke={g.bands[i].color} strokeWidth={5} opacity={Math.min(1, Math.max(0, (winP(t.win) - 0.85) / 0.15))} />
          ))}
          {g.nodes.map((n: any, i: number) => (
            <rect key={i} x={n.x} y={n.y} width={n.w} height={n.h * winP(n.win)} fill={n.color} />
          ))}
        </g>
      );
      break;
    }
    case 'BarChart': {
      svg = (
        <g>
          <line x1={g.baseline.x0} y1={g.baseline.y} x2={g.baseline.x1} y2={g.baseline.y} stroke="rgba(184,176,160,0.4)" strokeWidth={2} />
          {g.rects.map((r: any, i: number) => {
            const p = springProgress(stag(i, 0.05));
            return <rect key={i} x={r.x} y={g.baseline.y - r.h * p} width={r.w} height={r.h * p} fill={r.color} />;
          })}
        </g>
      );
      break;
    }
    case 'LineChart': {
      const pts = g.line as number[][];
      let dot = pts[pts.length - 1];
      let walked = 0;
      const target = u * g.length;
      for (let i = 1; i < pts.length; i++) {
        const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
        if (walked + seg >= target) {
          const t = seg === 0 ? 0 : (target - walked) / seg;
          dot = [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
          break;
        }
        walked += seg;
      }
      svg = (
        <g>
          <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={BP_AMBER} strokeWidth={3.5}
            strokeDasharray={g.length} strokeDashoffset={g.length * (1 - u)} strokeLinejoin="round" strokeLinecap="round" />
          {pts.map((p, i) => (
            <circle key={i} cx={p[0]} cy={p[1]} r={MARKER_GEOMETRY.pointDiscR} fill={BP_AMBER} opacity={u >= i / (pts.length - 1) - 0.02 ? 1 : 0.15} />
          ))}
          <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointRingR} fill="none" stroke={BP_AMBER} strokeWidth={MARKER_GEOMETRY.endpointRingStroke} opacity={0.8} />
          <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointDotR} fill={BP_AMBER} />
        </g>
      );
      break;
    }
    case 'AnimatedLineChart': {
      // HONEST MOTION (the template's contract): the front sweeps
      // DATA-x at a constant rate — raw linear progress, NOT the
      // spring the family uses (a spring walks arc length and
      // eases; both misstate the data). frontAt is the builder
      // module's one reveal implementation: the renderer paints
      // exactly what it returns, the gates sample the same call.
      const lin = Math.min(1, Math.max(0, raw));
      const front = frontAt(g, lin);
      alcFront = front;
      const plot = g.plot;
      svg = (
        <g>
          {(g.ticks as any[]).map((t: any, i: number) => (
            <line key={`gr${i}`} x1={plot.x} y1={t.y} x2={plot.x + plot.w} y2={t.y}
              stroke="rgba(184,176,160,0.18)" strokeWidth={1} />
          ))}
          <line x1={plot.x} y1={g.axisBaseY} x2={plot.x + plot.w} y2={g.axisBaseY}
            stroke="rgba(184,176,160,0.4)" strokeWidth={2} />
          {g.zeroY !== null && g.zeroY !== undefined && Math.abs(g.zeroY - g.axisBaseY) > 0.5 ? (
            <line x1={plot.x} y1={g.zeroY} x2={plot.x + plot.w} y2={g.zeroY}
              stroke="rgba(184,176,160,0.4)" strokeWidth={1} strokeDasharray="4 5" />
          ) : null}
          {(g.ticks as any[]).map((t: any, i: number) => (
            <text key={`tk${i}`} x={plot.x - 10} y={t.y + g.tickSize * 0.35} textAnchor="end"
              fontFamily="EB Garamond" fontSize={g.tickSize} fill={MUTED}>{t.text}</text>
          ))}
          {front.drawnSegments.map((sg: any, i: number) => (
            <line key={`sg${i}`} x1={sg.pts[0][0]} y1={sg.pts[0][1]} x2={sg.pts[1][0]} y2={sg.pts[1][1]}
              stroke={sg.broken ? MUTED : BP_AMBER} strokeWidth={3.5} strokeLinecap="round"
              strokeDasharray={sg.broken ? '7 6' : undefined} />
          ))}
          {(g.points as any[]).filter((p: any) => !p.gap).map((p: any) => (
            <circle key={`pt${p.i}`} cx={p.cx} cy={p.cy} r={MARKER_GEOMETRY.pointDiscR} fill={BP_AMBER}
              opacity={front.visiblePoints.includes(p.i) ? 1 : 0.15} />
          ))}
          {front.dot ? (
            <g>
              <circle cx={front.dot[0]} cy={front.dot[1]} r={MARKER_GEOMETRY.endpointRingR} fill="none"
                stroke={BP_AMBER} strokeWidth={MARKER_GEOMETRY.endpointRingStroke} opacity={0.8} />
              <circle cx={front.dot[0]} cy={front.dot[1]} r={MARKER_GEOMETRY.endpointDotR} fill={BP_AMBER} />
            </g>
          ) : null}
          {(g.notes as any[]).filter((n: any) => front.visibleNotes.includes(n.segmentTo)).map((n: any, i: number) => (
            <text key={`nt${i}`} x={n.x + n.w / 2} y={n.y} textAnchor="middle" dominantBaseline="hanging"
              fontFamily="EB Garamond" fontStyle="italic" fontSize={n.size} fill={MUTED}>{n.text}</text>
          ))}
        </g>
      );
      break;
    }
    case 'DualLineChart': {
      svg = (
        <g>
          {(g.series as any[]).map((ser: any, si: number) => {
            const pts = ser.line as number[][];
            let dot = pts[pts.length - 1];
            let walked = 0;
            const target = u * ser.length;
            for (let i = 1; i < pts.length; i++) {
              const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
              if (walked + seg >= target) {
                const t = seg === 0 ? 0 : (target - walked) / seg;
                dot = [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
                break;
              }
              walked += seg;
            }
            return (
              <g key={si}>
                <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={ser.color} strokeWidth={3.5}
                  strokeDasharray={ser.length} strokeDashoffset={ser.length * (1 - u)} strokeLinejoin="round" strokeLinecap="round" />
                {pts.map((p, i) => (
                  <circle key={i} cx={p[0]} cy={p[1]} r={MARKER_GEOMETRY.pointDiscR} fill={ser.color} opacity={u >= i / (pts.length - 1) - 0.02 ? 1 : 0.15} />
                ))}
                <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointRingR} fill="none" stroke={ser.color} strokeWidth={MARKER_GEOMETRY.endpointRingStroke} opacity={0.8} />
                <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointDotR} fill={ser.color} />
              </g>
            );
          })}
        </g>
      );
      break;
    }
    case 'DualLineChart2': {
      // DualLineChart2 (fix-design v2 M5): each series draws
      // on its OWN binding window when bound (win, frames),
      // else on the chart window — the two series are no
      // longer locked to one shared draw.
      const serU = (ser: any) => (ser.win
        ? springProgress(Math.min(1, Math.max(0, (frame - ser.win.from) / Math.max(1, ser.win.to - ser.win.from))))
        : u);
      svg = (
        <g>
          {(g.series as any[]).map((ser: any, si: number) => {
            const su = serU(ser);
            const pts = ser.line as number[][];
            let dot = pts[pts.length - 1];
            let walked = 0;
            const target = su * ser.length;
            for (let i = 1; i < pts.length; i++) {
              const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
              if (walked + seg >= target) {
                const t = seg === 0 ? 0 : (target - walked) / seg;
                dot = [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
                break;
              }
              walked += seg;
            }
            return (
              <g key={si}>
                <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={ser.color} strokeWidth={3.5}
                  strokeDasharray={ser.length} strokeDashoffset={ser.length * (1 - su)} strokeLinejoin="round" strokeLinecap="round" />
                {pts.map((p, i) => (
                  <circle key={i} cx={p[0]} cy={p[1]} r={MARKER_GEOMETRY.pointDiscR} fill={ser.color} opacity={su >= i / (pts.length - 1) - 0.02 ? 1 : 0.15} />
                ))}
                <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointRingR} fill="none" stroke={ser.color} strokeWidth={MARKER_GEOMETRY.endpointRingStroke} opacity={0.8} />
                <circle cx={dot[0]} cy={dot[1]} r={MARKER_GEOMETRY.endpointDotR} fill={ser.color} />
              </g>
            );
          })}
        </g>
      );
      break;
    }
    case 'WaterfallChart': {
      svg = (
        <g>
          <line x1={el.bbox.x} y1={g.zeroY} x2={el.bbox.x + el.bbox.w} y2={g.zeroY} stroke="rgba(184,176,160,0.4)" strokeWidth={2} />
          {g.connectors.map((c: any, i: number) => (
            <line key={i} x1={c.x0} y1={c.y0} x2={c.x1} y2={c.y1} stroke="rgba(184,176,160,0.55)" strokeWidth={1.6} strokeDasharray="5 5" opacity={u} />
          ))}
          {g.rects.map((r: any, i: number) => {
            const p = springProgress(stag(i, 0.05));
            return <rect key={i} x={r.x} y={g.zeroY + (r.y - g.zeroY) * p} width={r.w} height={r.h * p} fill={r.color} />;
          })}
        </g>
      );
      break;
    }
    case 'WaterfallChart2': {
      // WaterfallChart2 (fix-design v2 S4): each connector's
      // opacity is its OWN column's growth progress — a
      // bridge never stands complete in front of a column
      // that has not grown (the original faded every bridge
      // in on the global window).
      svg = (
        <g>
          <line x1={el.bbox.x} y1={g.zeroY} x2={el.bbox.x + el.bbox.w} y2={g.zeroY} stroke="rgba(184,176,160,0.4)" strokeWidth={2} />
          {g.connectors.map((c: any, i: number) => (
            <line key={i} x1={c.x0} y1={c.y0} x2={c.x1} y2={c.y1} stroke="rgba(184,176,160,0.55)" strokeWidth={1.6} strokeDasharray="5 5" opacity={springProgress(stag(c.col ?? i + 1, 0.05))} />
          ))}
          {g.rects.map((r: any, i: number) => {
            const p = springProgress(stag(i, 0.05));
            return <rect key={i} x={r.x} y={g.zeroY + (r.y - g.zeroY) * p} width={r.w} height={r.h * p} fill={r.color} />;
          })}
        </g>
      );
      break;
    }
    case 'SlopeChart': {
      svg = (
        <g>
          <line x1={g.axis.x1} y1={g.axis.y0} x2={g.axis.x1} y2={g.axis.y1} stroke="rgba(184,176,160,0.3)" strokeWidth={1.5} />
          <line x1={g.axis.x2} y1={g.axis.y0} x2={g.axis.x2} y2={g.axis.y1} stroke="rgba(184,176,160,0.3)" strokeWidth={1.5} />
          {g.lines.map((ln: any, i: number) => {
            const len = Math.hypot(ln.x2 - ln.x1, ln.y2 - ln.y1);
            return (
              <g key={i}>
                <line x1={ln.x1} y1={ln.y1} x2={ln.x2} y2={ln.y2} stroke={ln.color} strokeWidth={ln.w}
                  strokeDasharray={len} strokeDashoffset={len * (1 - u)} strokeLinecap="round" />
                <circle cx={ln.x1} cy={ln.y1} r={MARKER_GEOMETRY.slopeDotR} fill={ln.color} opacity={u > 0.05 ? 1 : 0} />
                <circle cx={ln.x2} cy={ln.y2} r={MARKER_GEOMETRY.slopeDotR} fill={ln.color} opacity={u > 0.9 ? 1 : 0} />
              </g>
            );
          })}
        </g>
      );
      break;
    }
    case 'SlopeChart2': {
      // SlopeChart2 (fix-design v2 M14): the original's paint
      // plus leaders from coincident dots to their labels,
      // fading in with the endpoint labels (u 0.55 -> 1).
      const leaderOp = Math.min(1, Math.max(0, (u - 0.55) / 0.45));
      svg = (
        <g>
          <line x1={g.axis.x1} y1={g.axis.y0} x2={g.axis.x1} y2={g.axis.y1} stroke="rgba(184,176,160,0.3)" strokeWidth={1.5} />
          <line x1={g.axis.x2} y1={g.axis.y0} x2={g.axis.x2} y2={g.axis.y1} stroke="rgba(184,176,160,0.3)" strokeWidth={1.5} />
          {(g.leaders ?? []).map((ld: any, i: number) => (
            <line key={`ld${i}`} x1={ld.x1} y1={ld.y1} x2={ld.x2} y2={ld.y2}
              stroke="rgba(245,158,11,0.75)" strokeWidth={1.5} opacity={leaderOp} />
          ))}
          {g.lines.map((ln: any, i: number) => {
            const len = Math.hypot(ln.x2 - ln.x1, ln.y2 - ln.y1);
            return (
              <g key={i}>
                <line x1={ln.x1} y1={ln.y1} x2={ln.x2} y2={ln.y2} stroke={ln.color} strokeWidth={ln.w}
                  strokeDasharray={len} strokeDashoffset={len * (1 - u)} strokeLinecap="round" />
                <circle cx={ln.x1} cy={ln.y1} r={MARKER_GEOMETRY.slopeDotR} fill={ln.color} opacity={u > 0.05 ? 1 : 0} />
                <circle cx={ln.x2} cy={ln.y2} r={MARKER_GEOMETRY.slopeDotR} fill={ln.color} opacity={u > 0.9 ? 1 : 0} />
              </g>
            );
          })}
        </g>
      );
      break;
    }
    case 'HeroObject': {
      // The hero object plays its beats on shot-local time (each
      // stage / entry on its own declared second), not on the
      // family's spring: heroStateAt is the builder module's one
      // progression, the same call any gate samples.
      const t = frame / heroFps;
      const st = heroStateAt(g, t);
      heroState = st;
      const pts = (a: number[][]) => a.map((p) => p.join(',')).join(' ');
      if (g.kind === 'cross_section') {
        const ph = st.phase;
        const ang = g.dropDeg * ph.failure;
        const drop = g.dropY * ph.failure;
        const hx = g.hinge[0];
        const hy = g.hinge[1];
        const crackLen = Math.max(0, Math.min(1, ph.crack));
        const nC = g.crack.length;
        const shown = Math.max(1, Math.round(crackLen * (nC - 1)));
        const crackPts = g.crack.slice(0, shown + 1);
        const member = (
          <g>
            <polygon points={pts(g.top)} fill="rgba(201,170,115,0.30)" stroke="rgba(242,236,225,0.55)" strokeWidth={2} />
            <polygon points={pts(g.front)} fill="#24262c" stroke="rgba(242,236,225,0.75)" strokeWidth={2.5} />
            {g.flangeLines.map((l: any, i: number) => (
              <line key={`fl${i}`} x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2} stroke="rgba(242,236,225,0.35)" strokeWidth={1.5} />
            ))}
            <polygon points={pts(g.endFace)} fill="rgba(10,11,14,0.55)" stroke="rgba(242,236,225,0.45)" strokeWidth={1.5} />
            <polygon points={pts(g.profile.outline)} fill={GOLD} opacity={0.85} />
            {g.profile.hole ? <polygon points={pts(g.profile.hole)} fill="rgba(10,11,14,0.9)" /> : null}
            <ellipse cx={g.stress.cx} cy={g.stress.cy} rx={g.stress.rx} ry={g.stress.ry}
              fill="url(#hero-stress)" opacity={Math.max(ph.stress, ph.crack * 0.8, ph.failure)} />
          </g>
        );
        svg = (
          <g>
            <defs>
              <radialGradient id="hero-stress">
                <stop offset="0%" stopColor="#b0563f" stopOpacity={0.9} />
                <stop offset="55%" stopColor="#b0563f" stopOpacity={0.35} />
                <stop offset="100%" stopColor="#b0563f" stopOpacity={0} />
              </radialGradient>
              <clipPath id={`${el.id}-near`}><rect x={0} y={0} width={g.splitX} height={height} /></clipPath>
              <clipPath id={`${el.id}-far`}><rect x={g.splitX} y={0} width={width} height={height} /></clipPath>
              <clipPath id={`${el.id}-face`}><polygon points={pts(g.front)} /></clipPath>
            </defs>
            {g.supports.map((sp: any, i: number) => (
              <polygon key={`sp${i}`} points={pts(sp)} fill="rgba(184,176,160,0.55)" />
            ))}
            <g clipPath={`url(#${el.id}-near)`} transform={`rotate(${-ang * 0.35} ${hx} ${hy})`}>{member}</g>
            <g clipPath={`url(#${el.id}-far)`} transform={`translate(0 ${drop}) rotate(${ang} ${hx} ${hy})`}>{member}</g>
            {ph.crack > 0 ? (
              <polyline points={pts(crackPts)} fill="none" stroke="#0a0b0e" strokeWidth={4.5}
                strokeLinejoin="miter" clipPath={`url(#${el.id}-face)`} opacity={1 - ph.failure * 0.6} />
            ) : null}
            {g.arrows.map((a: any, i: number) => {
              const p = Math.max(0, Math.min(1, ph.load * 1.4 - i * 0.08));
              const y1 = a.y0 + (a.y1 - a.y0) * p;
              return p > 0 ? (
                <g key={`ar${i}`} opacity={p * (1 - 0.6 * ph.failure)}>
                  <line x1={a.x} y1={a.y0} x2={a.x} y2={y1 - a.head * 0.6} stroke={GOLD} strokeWidth={4} />
                  <polygon points={`${a.x - a.head / 2},${y1 - a.head} ${a.x + a.head / 2},${y1 - a.head} ${a.x},${y1}`} fill={GOLD} />
                </g>
              ) : null;
            })}
            <line x1={g.rail.x1} y1={g.rail.y} x2={g.rail.x2} y2={g.rail.y} stroke="rgba(184,176,160,0.35)" strokeWidth={3} />
            {g.dots.map((d: any, i: number) => {
              const p = st.beats[i] ?? 0;
              const prev = i > 0 ? g.dots[i - 1] : null;
              return (
                <g key={`dt${i}`}>
                  {prev ? <line x1={prev.cx} y1={g.rail.y} x2={prev.cx + (d.cx - prev.cx) * Math.min(1, p * 3)} y2={g.rail.y} stroke={GOLD} strokeWidth={3} opacity={p > 0 ? 1 : 0} /> : null}
                  <circle cx={d.cx} cy={d.cy} r={d.r} fill={p > 0 ? (d.phase === 'failure' ? '#b0563f' : GOLD) : 'rgba(10,11,14,0.9)'}
                    stroke={GOLD} strokeWidth={2} />
                </g>
              );
            })}
          </g>
        );
      } else {
        svg = (
          <g>
            {g.edges.map((e: any, i: number) => (
              <polygon key={`ed${i}`} points={pts(e)} fill="rgba(184,176,160,0.22)" stroke="rgba(184,176,160,0.35)" strokeWidth={1} />
            ))}
            <rect x={g.page.x} y={g.page.y} width={g.page.w} height={g.page.h} fill="rgba(242,236,225,0.07)"
              stroke="rgba(201,170,115,0.55)" strokeWidth={2} rx={4} />
            <line x1={g.page.x + 12} y1={g.ruleY} x2={g.page.x + g.page.w - 12} y2={g.ruleY} stroke={GOLD} strokeWidth={2} opacity={0.8} />
            <line x1={g.leftX} y1={g.page.y + 10} x2={g.leftX} y2={g.page.y + g.page.h - 10} stroke="rgba(184,176,160,0.35)" strokeWidth={1.5} />
            {g.cols.slice(1).map((c: any, i: number) => (
              <line key={`cl${i}`} x1={c.x} y1={g.page.y + 10} x2={c.x} y2={g.page.y + g.page.h - 10} stroke="rgba(184,176,160,0.22)" strokeWidth={1} />
            ))}
            {g.rows.map((r: any, i: number) => (
              <line key={`rw${i}`} x1={g.page.x + 12} y1={r.rule} x2={g.page.x + (g.page.w - 24) * Math.min(1, (st.beats[i] ?? 0) * 2) + 12} y2={r.rule}
                stroke="rgba(184,176,160,0.30)" strokeWidth={1} />
            ))}
            {g.flows.map((f: any, i: number) => {
              const p = st.beats[i] ?? 0;
              if (p <= 0) return null;
              const dot = flowPoint(f, p);
              return (
                <g key={`fw${i}`}>
                  <path d={f.d} fill="none" stroke="#5f8a7d" strokeWidth={4} strokeLinecap="round"
                    strokeDasharray={1000} strokeDashoffset={1000 * (1 - p)} pathLength={1000} />
                  <circle cx={f.tick.x} cy={f.tick.y} r={6} fill="#b0563f" />
                  <circle cx={dot[0]} cy={dot[1]} r={p < 1 ? 8 : 6} fill={GOLD} />
                </g>
              );
            })}
          </g>
        );
      }
      break;
    }
    case 'AreaCompare': {
      svg = (
        <g>
          {g.squares.map((sq: any, i: number) => (
            <rect key={i} x={sq.x} y={sq.y} width={sq.w} height={sq.h} fill={sq.color}
              opacity={0.92} style={{ transform: `scaleY(${springProgress(stag(i, 0.1))})`, transformBox: 'fill-box', transformOrigin: 'bottom' }} />
          ))}
        </g>
      );
      break;
    }
    case 'ShareDonut': {
      svg = (
        <g>
          {g.paths.map((p: any, i: number) => (
            <path key={i} d={p.d} fill={p.color} opacity={p.opacity * stag(i, 0.09)} />
          ))}
        </g>
      );
      break;
    }
    case 'ShareDonut2': {
      // ShareDonut2 (fix-design v2 M9): each segment paints on
      // its OWN binding window when bound (win, frames) — no
      // index stagger; unbound segments ride the chart window.
      const winP = (w: any) => (w ? Math.min(1, Math.max(0, (frame - w.from) / Math.max(1, w.to - w.from))) : u);
      svg = (
        <g>
          {g.paths.map((p: any, i: number) => (
            <path key={i} d={p.d} fill={p.color} opacity={p.opacity * winP(p.win)} />
          ))}
        </g>
      );
      break;
    }
    case 'TimeBreakdown': {
      svg = (
        <g>
          {g.rows.map((row: any, ri: number) => row.rects.map((r: any, i: number) => (
            <rect key={`${ri}-${i}`} x={r.x} y={r.y} width={r.w} height={r.h} fill={r.color}
              style={{ transform: `scaleX(${springProgress(stag(ri * 3 + i, 0.04))})`, transformBox: 'fill-box', transformOrigin: 'left' }} />
          )))}
        </g>
      );
      break;
    }
    case 'TimeBreakdown2': {
      // TimeBreakdown2 (fix-design v2 A9 + M16): unbound rows
      // paint as ONE connected sweep — a single front crosses
      // the row and each segment's local progress derives
      // from the front, so the painted stack is always one
      // connected interval (the original's per-rect stagger
      // left the M17 fragments). Bound segments paint on
      // their own windows. Zero markers are outline stubs in
      // the segment's colour.
      svg = (
        <g>
          {g.rows.map((row: any, ri: number) => {
            const totalW = row.rects.reduce((a: number, r: any) => a + r.w, 0);
            let cum = 0;
            const rects = row.rects.map((r: any, i: number) => {
              let p: number;
              if (r.win) {
                p = Math.min(1, Math.max(0, (frame - r.win.from) / Math.max(1, r.win.to - r.win.from)));
              } else {
                const front = u * totalW;
                p = r.w > 0 ? Math.min(1, Math.max(0, (front - cum) / r.w)) : 0;
              }
              cum += r.w;
              return (
                <rect key={i} x={r.x} y={r.y} width={r.w} height={r.h} fill={r.color}
                  style={{ transform: `scaleX(${p})`, transformBox: 'fill-box', transformOrigin: 'left', opacity: 0.92 }} />
              );
            });
            return (
              <g key={ri}>
                {rects}
                {(row.markers ?? []).map((mk: any, i: number) => (
                  <rect key={`m${i}`} x={mk.x} y={mk.y} width={mk.w} height={mk.h} fill="none"
                    stroke={mk.color} strokeWidth={1.5} opacity={u} />
                ))}
              </g>
            );
          })}
        </g>
      );
      break;
    }
    case 'UnitGrid': {
      const totalCells = g.cells.length;
      svg = (
        <g>
          {g.cells.map((c: any, i: number) => {
            const lit = u >= ((i + 1) / totalCells) * 0.85;
            return (
              <rect key={i} x={c.x} y={c.y} width={c.w} height={c.h} rx={2}
                fill={c.on && lit ? BP_AMBER : 'rgba(245,158,11,0.10)'}
                stroke="rgba(184,176,160,0.45)" strokeWidth={1} />
            );
          })}
        </g>
      );
      break;
    }
    case 'UnitGrid2': {
      // UnitGrid2 (fix-design v2 M13): the grid's lit count
      // walks state to state. Each state lights (or unlights)
      // toward its own highlighted count across its own
      // window; between windows the last reached state holds.
      // The legacy single state (win: null) keeps the
      // original's sequential lighting over the chart window.
      const states = g.states ?? [];
      const legacy = states.length === 1 && !states[0].win;
      let litCount = 0;
      if (legacy) {
        ug2Active = 0;
        litCount = states[0].highlighted;
      } else {
        states.forEach((st: any, i: number) => {
          if (st.win && frame >= st.win.from) {
            ug2Active = i;
            const p = Math.min(1, Math.max(0, (frame - st.win.from) / Math.max(1, st.win.to - st.win.from)));
            const prev = i === 0 ? 0 : states[i - 1].highlighted;
            litCount = Math.round(prev + (st.highlighted - prev) * p);
          }
        });
      }
      const totalCells = g.cells.length;
      svg = (
        <g>
          {g.cells.map((c: any, i: number) => {
            const lit = legacy ? (u >= ((i + 1) / totalCells) * 0.85 && i < litCount) : i < litCount;
            return (
              <rect key={i} x={c.x} y={c.y} width={c.w} height={c.h} rx={2}
                fill={lit ? BP_AMBER : 'rgba(245,158,11,0.10)'}
                stroke="rgba(184,176,160,0.45)" strokeWidth={1} />
            );
          })}
        </g>
      );
      break;
    }
    case 'TimelineChart':
    case 'TimelineChart2': {
      // Round 3: a bound element paints on its OWN window
      // (win, frames from layout) — bar grows, milestone
      // diamond and its leader arrive, on the spoken beat.
      // Unbound elements keep the legacy chart-window
      // stagger exactly. The span wash rides the first
      // bound bar's window so it never precedes its subject.
      const elU = (el: any, i: number, n: number) => (el.win
        ? Math.min(1, Math.max(0, (frame - el.win.from) / Math.max(1, el.win.to - el.win.from)))
        : stag(i, n));
      const spanWin = (g.bars ?? []).find((b: any) => b.win);
      const spanU = spanWin ? elU(spanWin, 0, 0.08) : 1;
      svg = (
        <g>
          <line x1={g.axis.x0} y1={g.axis.y} x2={g.axis.x1} y2={g.axis.y} stroke="rgba(184,176,160,0.5)" strokeWidth={2} />
          {g.ticks.map((t: any, i: number) => (
            <line key={i} x1={t.x} y1={g.axis.y - 6} x2={t.x} y2={g.axis.y + 6} stroke="rgba(184,176,160,0.5)" strokeWidth={2} />
          ))}
          {(g.leaders ?? []).map((ld: any, i: number) => (
            <line key={`ld${i}`} x1={ld.x0} y1={ld.y0} x2={ld.x1} y2={ld.y1}
              stroke={BP_AMBER} strokeWidth={2.5} opacity={elU(ld, i, 0.1)} />
          ))}
          {g.milestones.map((m: any, i: number) => {
            const mu = elU(m, i, 0.1);
            const half = (m.r ?? 7) * (0.4 + 0.6 * springProgress(mu));
            return (
              <rect key={i} x={m.x - half} y={m.y - half} width={half * 2} height={half * 2} fill={BP_AMBER}
                style={{ transform: 'rotate(45deg)', transformBox: 'fill-box', transformOrigin: 'center' }} opacity={mu} />
            );
          })}
          {/* Inner plot background (span wash): TimelineChart2 takes the
              Blueprint Error navy surface (2026-12-24) — the 16% amber
              wash over the dark plate read as the last warm-brown ground.
              The amber outline stays as the accent. The original
              TimelineChart (protected golden) is unchanged. */}
          {g.span && <rect x={g.span.x} y={g.span.y} width={g.span.w} height={g.span.h}
            fill={anyEl.chartKind === 'TimelineChart2' ? BP_SURFACE : 'rgba(245,158,11,0.16)'}
            stroke="rgba(245,158,11,0.45)" strokeWidth={2} opacity={spanU} />}
          {g.bars.map((b: any, i: number) => (
            <rect key={i} x={b.x} y={b.y} width={b.w} height={b.h} fill={b.color}
              stroke={b.stroke ?? 'none'} strokeWidth={b.stroke ? 2 : 0}
              style={{ transform: `scaleX(${springProgress(elU(b, i, 0.08))})`, transformBox: 'fill-box', transformOrigin: 'left' }} />
          ))}
        </g>
      );
      break;
    }
    default:
      return null;
  }
  const allLabels = [...(g.labels ?? []), ...(g.callouts ?? [])];
  return (
    <>
      <svg style={{ position: 'absolute', inset: 0, opacity: baseO }} width={width} height={height}>{svg}</svg>
      {allLabels.map((l: any, i: number) => {
        // AnimatedLineChart: a value callout appears when the
        // draw front passes its point (alcFront), at full opacity
        // — the family's spring fade does not apply to it.
        let op = fade;
        if (alcFront && l.role === 'value-callout') {
          op = alcFront.visibleCallouts.includes(l.point) ? baseO : 0;
        }
        // Lab template-fix mechanism (fix-design v2 A2): a
        // label the layout stamped with a mechanism window
        // (mechWin, frames) is a child of its element — it
        // fades in over its own anchor-bound window and the
        // shared 0.55 fade does not apply to it. Unstamped
        // labels keep the legacy fade exactly (golden proof).
        if (l.mechWin) {
          const w = l.mechWin;
          const p = w.to > w.from ? Math.min(1, Math.max(0, (frame - w.from) / (w.to - w.from))) : (frame >= w.from ? 1 : 0);
          op = p * baseO;
        }
        // DualLineChart2 (fix-design v2 M5): a callout is a
        // child of its point — it appears as its series' draw
        // front passes the point's length fraction, on the
        // series' own binding window when bound. The ramp
        // itself is chart.mjs dl2LabelOpacity — the one
        // implementation, whose window completes by the end
        // of the draw (a front-1 label's natural window
        // [1, 1.05] was never entered and the label never
        // painted: item G).
        if (anyEl.chartKind === 'DualLineChart2' && l.dl2) {
          const ser = (g.series ?? [])[l.dl2.si];
          const w = ser?.win;
          const prog = w ? Math.min(1, Math.max(0, (frame - w.from) / Math.max(1, w.to - w.from))) : u;
          op = baseO * dl2LabelOpacity(prog, l.dl2.frontFrac);
        }
        // UnitGrid2 (fix-design v2 M13): exactly one state's
        // count label is visible — the active state's. The
        // state's own mechWin fade (when bound) still applies
        // on top of the gate.
        if (heroState && l.heroBeat !== undefined) {
          op = baseO * Math.min(1, (heroState.beats[l.heroBeat] ?? 0) * 3);
        }
        if (anyEl.chartKind === 'UnitGrid2' && l.stateIdx !== undefined) {
          op = l.stateIdx === ug2Active ? op : 0;
        }
        return (
          <div key={i} style={{ opacity: op }}><ChartLabel l={l} /></div>
        );
      })}
      {(g.legendRows ?? []).map((r: any, i: number) => {
        const size = r.chip ?? 26;
        return (
          <div key={i} style={{
            position: 'absolute', left: r.x, top: r.y - size / 2, width: size, height: size,
            background: r.color, borderRadius: 2, opacity: fade,
          }} />
        );
      })}
    </>
  );
};

const ChartShot: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const plate = elements.find((e) => e.id.endsWith(':chart-plate'));
  const chart = elements.find((e) => e.kind === 'chart');
  const title = pick(elements, 'text', 'chart-title');
  const caption = pick(elements, 'text', 'chart-caption');
  const credit = pick(elements, 'credit');
  return (
    <AbsoluteFill>
      {shot.asset ? <PhotoBg shot={shot} dim={0.5} /> : <MatteBg />}
      {plate ? <PlateEl el={plate} radius={8} /> : null}
      {chart ? <ChartEl el={chart} /> : null}
      {title ? <TextEl el={title} color={BP_AMBER} align="center" /> : null}
      {caption ? <TextEl el={caption} color={MUTED} align="center" /> : null}
      {credit ? <CreditEl el={credit} /> : null}
    </AbsoluteFill>
  );
};

export const MoneyFlow: React.FC<{ shot: ShotData }> = ChartShot;
export const MoneyFlow2: React.FC<{ shot: ShotData }> = ChartShot;
export const BarChart: React.FC<{ shot: ShotData }> = ChartShot;
export const LineChart: React.FC<{ shot: ShotData }> = ChartShot;
export const DualLineChart: React.FC<{ shot: ShotData }> = ChartShot;
export const DualLineChart2: React.FC<{ shot: ShotData }> = ChartShot;
export const AnimatedLineChart: React.FC<{ shot: ShotData }> = ChartShot;
export const HeroObject: React.FC<{ shot: ShotData }> = ChartShot;
export const WaterfallChart: React.FC<{ shot: ShotData }> = ChartShot;
export const WaterfallChart2: React.FC<{ shot: ShotData }> = ChartShot;
export const SlopeChart: React.FC<{ shot: ShotData }> = ChartShot;
export const SlopeChart2: React.FC<{ shot: ShotData }> = ChartShot;
export const AreaCompare: React.FC<{ shot: ShotData }> = ChartShot;
export const ShareDonut: React.FC<{ shot: ShotData }> = ChartShot;
export const ShareDonut2: React.FC<{ shot: ShotData }> = ChartShot;
export const TimeBreakdown: React.FC<{ shot: ShotData }> = ChartShot;
export const TimeBreakdown2: React.FC<{ shot: ShotData }> = ChartShot;
export const UnitGrid: React.FC<{ shot: ShotData }> = ChartShot;
export const UnitGrid2: React.FC<{ shot: ShotData }> = ChartShot;
export const TimelineChart: React.FC<{ shot: ShotData }> = ChartShot;
export const TimelineChart2: React.FC<{ shot: ShotData }> = ChartShot;

// NumberCard2 (R8-F4 root fix, DECISIONS 2026-12-04): the
// successor differs from NumberCard only in how the layout
// sizes the value box (to the count's widest enumerated
// string); the render is the same component — it draws the
// count's current string centred in whatever box the layout
// emitted. Declared here, with the other successor aliases,
// BEFORE the TEMPLATES map that references it (a const
// referenced by the map must not sit in its temporal dead
// zone — the first placement after the map threw
// "Cannot access 'NumberCard2' before initialization" at
// render time; the successor suite now checks the order).
export const NumberCard2: React.FC<{ shot: ShotData }> = NumberCard;

// Storytelling shot templates (owner 2027-01-01). The components
// (src/templates/storytelling/) paint from the geometry layoutShot
// recorded on the shot's 'story' element — the boxes layout judged.
// A portrait/avatar is a pool file name under img/ (staticFile); the
// host's grade wrapper carries the grain, so the template's own film
// grain is off unless the shot sets grainOpacity.
const storyImg = (f?: string) => (!f ? undefined : /^(https?:|data:|\/)/.test(f) ? f : staticFile(`img/${f}`));
export const DossierCastGrid: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const el = elements.find((e) => e.kind === 'story') as any;
  const p = shot.props ?? {};
  return (
    <DossierCastGridView
      {...p}
      members={(p.members ?? []).map((m: any) => ({ ...m, photoSrc: storyImg(m.photoSrc) }))}
      grainOpacity={p.grainOpacity ?? 0}
      geometry={el.geometry}
    />
  );
};
export const PrimaryArtifactCard: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const { elements } = useLayout(shot);
  const el = elements.find((e) => e.kind === 'story') as any;
  const p = shot.props ?? {};
  return <PrimaryArtifactCardView {...p} avatarSrc={storyImg(p.avatarSrc)} grainOpacity={p.grainOpacity ?? 0} geometry={el.geometry} />;
};
// Second storytelling set (owner 2027-01-01): self-painting, no image
// props (the map's geography is embedded vector data).
const storyGeometryOf = (shot: ShotData) => (useLayout(shot).elements.find((e) => e.kind === 'story') as any).geometry;
export const FlowNetworkDiagram: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const geometry = storyGeometryOf(shot);
  const p = shot.props ?? {};
  return <FlowNetworkDiagramView {...p} grainOpacity={p.grainOpacity ?? 0} geometry={geometry} />;
};
export const MapLocationZoom: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const geometry = storyGeometryOf(shot);
  const p = shot.props ?? {};
  return <MapLocationZoomView {...p} grainOpacity={p.grainOpacity ?? 0} geometry={geometry} />;
};
export const CodeSpecTerminal: React.FC<{ shot: ShotData }> = ({ shot }) => {
  const geometry = storyGeometryOf(shot);
  const p = shot.props ?? {};
  return <CodeSpecTerminalView {...p} grainOpacity={p.grainOpacity ?? 0} geometry={geometry} />;
};

export const TEMPLATES: Record<string, React.FC<{ shot: ShotData }>> = {
  PhotoFull, PhotoCard, DocPage, MapShot, NumberCard, NumberCard2, QuoteCard, KineticStatement, EndCard,
  MoneyFlow, MoneyFlow2, BarChart, LineChart, DualLineChart, DualLineChart2, AnimatedLineChart, HeroObject, WaterfallChart, WaterfallChart2, SlopeChart, SlopeChart2, AreaCompare,
  ShareDonut, ShareDonut2, TimeBreakdown, TimeBreakdown2, UnitGrid, UnitGrid2, TimelineChart, TimelineChart2,
  DossierCastGrid, PrimaryArtifactCard, FlowNetworkDiagram, MapLocationZoom, CodeSpecTerminal,
};

/* ---------------- scene-as-event paint (motion prototype) ----------------
 * Every component below paints EXACTLY the event elements layout.mjs
 * emitted (icons, diagram nodes/edges, the lifted line, compare bars) and
 * returns null when the layout emitted none — a shot without event props
 * renders the identical DOM it rendered before. Motion follows the
 * library's baked spring; text is never transformed (it fades in where the
 * layout placed it); only image layers and vector strokes move. */

function useEventPhoto(shot: ShotData) {
  const { width, height, fps } = useVideoConfig();
  return useMemo(() => {
    const p = shot.props ?? {};
    if (!p.parallax && !p.camera_path) return null;
    const l = layoutShot(shot as any, { width, height, fps }) as { elements: any[] };
    const ph = l.elements.find((e) => e.kind === 'photo');
    if (!ph || (!ph.parallax && !ph.campath)) return null;
    return { parallax: ph.parallax as any, campath: ph.campath as any, focal: ph.focal as any };
  }, [shot, width, height, fps]);
}

const EventPhotoBg: React.FC<{ shot: ShotData; dim: number; ev: any }> = ({ shot, dim, ev }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const t = frame / fps;
  const objectPosition = ev.focal ? `${ev.focal.x * 100}% ${ev.focal.y * 100}%` : undefined;
  const grade = GRADE_FILTER.replace('0.97', String(0.97 * dim));
  const bpx = (b: number) => Math.max(0, b * (height / 1080));
  if (ev.parallax) {
    const cam = cameraPathAt(ev.parallax.keys, t);
    return (
      <AbsoluteFill style={{ overflow: 'hidden', background: BP_NAVY }}>
        {ev.parallax.layers.map((ly: { file: string; depth: number }) => {
          const c = parallaxLayer(cam, ly.depth);
          // Rack focus: the camera path's blur defocuses the far layer only.
          const blur = ly.depth === 0 && cam.blur > 0 ? ` blur(${bpx(cam.blur).toFixed(2)}px)` : '';
          return (
            <Img key={ly.file} src={staticFile(`img/${ly.file}`)} style={{
              position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition,
              transform: `translate(${c.x}%, ${c.y}%) scale(${c.scale})`,
              filter: grade + blur,
            }} />
          );
        })}
      </AbsoluteFill>
    );
  }
  const c = cameraPathAt(ev.campath.keys, t);
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: BP_NAVY }}>
      <Img src={staticFile(`img/${shot.asset!.file}`)} style={{
        width: '100%', height: '100%', objectFit: 'cover', objectPosition,
        transform: `translate(${c.x}%, ${c.y}%) scale(${c.scale})`,
        filter: grade + (c.blur > 0 ? ` blur(${bpx(c.blur).toFixed(2)}px)` : ''),
      }} />
    </AbsoluteFill>
  );
};

function windowP(fps: number, frame: number, w: { from: number; to: number }) {
  const span = Math.max(1 / fps, w.to - w.from);
  return springProgress((frame / fps - w.from) / span);
}

const IconEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const paths: string[] = ICONS[el.name as keyof typeof ICONS] ?? [];
  const n = paths.length;
  const t = frame / fps;
  const span = el.draw.to - el.draw.from;
  const k = 100 / el.bbox.w; // stroke in screen px -> viewBox units
  return (
    <svg style={{ position: 'absolute', left: el.bbox.x, top: el.bbox.y, opacity: elOpacity(frame, el, 3, 5) }}
      width={el.bbox.w} height={el.bbox.h} viewBox="0 0 100 100">
      {paths.map((d, i) => {
        // Strokes draw one after another across the icon's draw window.
        const a = el.draw.from + (span * i) / (n + 1);
        const b = a + (span * 2) / (n + 1);
        const p = springProgress((t - a) / Math.max(0.01, b - a));
        return (
          <g key={i}>
            <path d={d} fill="none" stroke="rgba(13,11,8,0.85)" strokeWidth={(el.stroke * 2.4) * k} strokeLinecap="round" strokeLinejoin="round"
              pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
            <path d={d} fill="none" stroke={el.polarity === 'negative' ? STATUS_NEGATIVE : el.polarity === 'positive' ? STATUS_POSITIVE : BP_AMBER} strokeWidth={el.stroke * k} strokeLinecap="round" strokeLinejoin="round"
              pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
          </g>
        );
      })}
    </svg>
  );
};

// Hero diagram paint (E21 premium extension): glass nodes, bezier
// edges with glow + a travelling pulse, frayed edges dashed/dim,
// qualitative dials. Paints exactly the elements layout.mjs
// emitted; text is never transformed (fades only), only strokes
// and the needle move.
const DiagramPanelEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { height } = useVideoConfig();
  const sc = height / 1080;
  return (
    <div style={{
      ...box(el), borderRadius: 22 * sc, boxSizing: 'border-box',
      background: 'linear-gradient(165deg, rgba(16,36,60,0.50) 0%, rgba(11,25,44,0.66) 100%)',
      border: `${Math.max(1, 1.5 * sc)}px solid rgba(245,158,11,0.30)`,
      boxShadow: '0 24px 70px rgba(0,0,0,0.45), inset 0 1px 0 rgba(248,250,252,0.14)',
      backdropFilter: `blur(${Math.max(2, Math.round(6 * sc))}px) saturate(1.05) brightness(0.92)`,
      WebkitBackdropFilter: `blur(${Math.max(2, Math.round(6 * sc))}px) saturate(1.05) brightness(0.92)`,
      opacity: elOpacity(frame, el, 10, 5),
    }} />
  );
};

const HeroNodeEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { fps, height, width } = useVideoConfig();
  const sc = height / 1080;
  const o = elOpacity(frame, el, 9, 5);
  const dial = el.dial as { cx: number; cy: number; r: number; angle: number } | undefined;
  let dialNode: React.ReactNode = null;
  if (dial) {
    const t = frame / fps;
    const start = el.frames.from / fps;
    const p = springProgress((t - start) / 1.1);
    const a0 = Math.PI; // arc from 180deg (left) over the top to 0deg
    const arcPt = (deg: number, r: number) => [
      dial.cx + r * Math.cos((deg * Math.PI) / 180),
      dial.cy - r * Math.sin((deg * Math.PI) / 180),
    ];
    const arcPath = (fromDeg: number, toDeg: number, r: number) => {
      const [x0, y0] = arcPt(fromDeg, r);
      const [x1, y1] = arcPt(toDeg, r);
      return `M ${x0} ${y0} A ${r} ${r} 0 0 1 ${x1} ${y1}`;
    };
    // Needle rests at a qualitative angle (no number is asserted);
    // it sweeps there on the baked spring as the node lands.
    const needleDeg = 90 - (-80 + (dial.angle + 80) * p);
    const [nx, ny] = arcPt(needleDeg, dial.r * 0.82);
    const sweepTo = 180 - 180 * p * ((dial.angle + 90) / 180);
    dialNode = (
      <svg style={{ position: 'absolute', inset: 0, opacity: o }} width={width} height={height}>
        <path d={arcPath(180, 0, dial.r)} fill="none" stroke="rgba(245,158,11,0.28)"
          strokeWidth={Math.max(2, 7 * sc)} strokeLinecap="round" />
        <path d={arcPath(180, Math.max(0, sweepTo), dial.r)} fill="none" stroke={BP_AMBER}
          strokeWidth={Math.max(2, 7 * sc)} strokeLinecap="round" />
        {[180, 135, 90, 45, 0].map((deg) => {
          const [x0, y0] = arcPt(deg, dial.r + 12 * sc);
          const [x1, y1] = arcPt(deg, dial.r + 24 * sc);
          return <line key={deg} x1={x0} y1={y0} x2={x1} y2={y1}
            stroke="rgba(242,236,225,0.55)" strokeWidth={Math.max(1, 2.5 * sc)} strokeLinecap="round" />;
        })}
        <line x1={dial.cx} y1={dial.cy} x2={nx} y2={ny} stroke={INK}
          strokeWidth={Math.max(2, 5 * sc)} strokeLinecap="round" />
        <circle cx={dial.cx} cy={dial.cy} r={11 * sc} fill={BP_AMBER} stroke="#92400E" strokeWidth={2 * sc} />
        <circle cx={dial.cx} cy={dial.cy} r={4.5 * sc} fill={BP_NAVY} />
      </svg>
    );
  }
  return (
    <>
      <div style={{
        ...box(el), borderRadius: 18 * sc, boxSizing: 'border-box',
        background: 'linear-gradient(160deg, rgba(24,50,79,0.88) 0%, rgba(16,36,60,0.80) 58%, rgba(11,25,44,0.86) 100%)',
        border: `${Math.max(1, 1.6 * sc)}px solid rgba(245,158,11,0.78)`,
        boxShadow: '0 18px 48px rgba(0,0,0,0.55), inset 0 1px 0 rgba(248,250,252,0.28), inset 0 -18px 34px rgba(0,0,0,0.35)',
        backdropFilter: `blur(${Math.max(2, Math.round(10 * sc))}px) saturate(1.08)`,
        WebkitBackdropFilter: `blur(${Math.max(2, Math.round(10 * sc))}px) saturate(1.08)`,
        opacity: o,
      }} />
      {dialNode}
    </>
  );
};

function cubicPoint(path: any, u: number): [number, number] {
  const v = 1 - u;
  return [
    v * v * v * path.p0[0] + 3 * v * v * u * path.c1[0] + 3 * v * u * u * path.c2[0] + u * u * u * path.p1[0],
    v * v * v * path.p0[1] + 3 * v * v * u * path.c1[1] + 3 * v * u * u * path.c2[1] + u * u * u * path.p1[1],
  ];
}

const HeroEdgeEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const sc = height / 1080;
  const t = frame / fps;
  const p = windowP(fps, frame, el.draw);
  const { p0, c1, c2, p1 } = el.path;
  const d = `M ${p0[0]} ${p0[1]} C ${c1[0]} ${c1[1]}, ${c2[0]} ${c2[1]}, ${p1[0]} ${p1[1]}`;
  const frayed = el.fray && t >= el.fray.at;
  const frayP = el.fray ? springProgress((t - el.fray.at) / 0.8) : 0;
  const baseO = elOpacity(frame, el, 2, 5) * (frayed ? 1 - 0.55 * frayP : 1);
  // Arrowhead on the curve's end tangent.
  const ang = Math.atan2(p1[1] - c2[1], p1[0] - c2[0]);
  const head = 22 * sc;
  const headPts = [0, 2.55, -2.55].map((da) => {
    const a = ang + da;
    const r = da === 0 ? 0 : head;
    return `${p1[0] + r * Math.cos(a)},${p1[1] + r * Math.sin(a)}`;
  }).join(' ');
  // Travelling pulse: a gold coin-dot rides the curve as it draws
  // and arrives with the arrowhead — one traversal, then rest.
  // A looping pulse was still mid-edge at the cut, so the diagram
  // read as unfinished (owner-found E21_08 FOLLOW THE PAYMENT).
  const pulseT = t - (el.draw.from + 0.1);
  const pulseU = pulseT > 0 && !frayed
    ? pulseT / Math.max(0.2, el.draw.to - el.draw.from - 0.1) : -1;
  const pulse = pulseU >= 0 && pulseU <= 1 ? cubicPoint(el.path, pulseU) : null;
  const gid = `edge-grad-${String(el.id).replace(/[^a-zA-Z0-9]/g, '-')}`;
  return (
    <svg style={{ position: 'absolute', inset: 0, opacity: baseO }} width={width} height={height}>
      <defs>
        <linearGradient id={gid} x1={p0[0]} y1={p0[1]} x2={p1[0]} y2={p1[1]} gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#B45309" />
          <stop offset="55%" stopColor={BP_AMBER} />
          <stop offset="100%" stopColor="#FCD34D" />
        </linearGradient>
      </defs>
      <path d={d} fill="none" stroke="rgba(245,158,11,0.20)" strokeWidth={el.stroke * 4.2}
        strokeLinecap="round" pathLength={1}
        strokeDasharray={frayed ? '0.04 0.03' : 1} strokeDashoffset={frayed ? -t * 0.015 : 1 - p} />
      <path d={d} fill="none" stroke="rgba(13,11,8,0.85)" strokeWidth={el.stroke * 2.4}
        strokeLinecap="round" pathLength={1}
        strokeDasharray={frayed ? '0.04 0.03' : 1} strokeDashoffset={frayed ? -t * 0.015 : 1 - p} />
      <path d={d} fill="none" stroke={`url(#${gid})`} strokeWidth={el.stroke}
        strokeLinecap="round" pathLength={1}
        strokeDasharray={frayed ? '0.04 0.03' : 1} strokeDashoffset={frayed ? -t * 0.015 : 1 - p} />
      {p > 0.92 ? <polygon points={headPts} fill={frayed ? 'rgba(245,158,11,0.6)' : BP_AMBER}
        stroke="rgba(13,11,8,0.85)" strokeWidth={1.6 * sc} strokeLinejoin="round" /> : null}
      {pulse ? (
        <g>
          <circle cx={pulse[0]} cy={pulse[1]} r={17 * sc} fill="rgba(245,158,11,0.22)" />
          <circle cx={pulse[0]} cy={pulse[1]} r={8.5 * sc} fill="#FCD34D" stroke="#92400E" strokeWidth={1.8 * sc} />
        </g>
      ) : null}
    </svg>
  );
};

const DiagramNodeEl: React.FC<{ el: any }> = ({ el }) => {
  if (el.hero) return <HeroNodeEl el={el} />;
  const frame = useCurrentFrame();
  fitGuard({ ...el, bbox: el.textBox });
  const o = elOpacity(frame, el, 8, 5);
  return (
    <>
      <div style={{ ...box(el), background: PLATE_BG, borderRadius: 8, border: `2px solid ${BP_AMBER}`, boxSizing: 'border-box', boxShadow: '0 6px 30px rgba(0,0,0,0.45)', opacity: o }} />
      <div style={{
        position: 'absolute', left: el.textBox.x, top: el.textBox.y, width: el.textBox.w, height: el.textBox.h,
        ...FONT_CSS[el.fontKey], fontSize: el.fontSize, color: INK, whiteSpace: 'nowrap',
        lineHeight: `${el.fontSize * LINE_HEIGHT[el.fontKey]}px`, textAlign: 'center', opacity: o,
      }}>{el.text}</div>
    </>
  );
};

const DiagramEdgeEl: React.FC<{ el: any }> = ({ el }) => {
  if (el.hero) return <HeroEdgeEl el={el} />;
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const p = windowP(fps, frame, el.draw);
  const { x1, y1, x2 } = el.line;
  const head = Math.min(18, (x2 - x1) * 0.3);
  const d = `M ${x1} ${y1} L ${x2} ${y1} M ${x2 - head} ${y1 - head * 0.6} L ${x2} ${y1} L ${x2 - head} ${y1 + head * 0.6}`;
  return (
    <svg style={{ position: 'absolute', inset: 0, opacity: elOpacity(frame, el, 2, 5) }} width={width} height={height}>
      <path d={d} fill="none" stroke="rgba(13,11,8,0.85)" strokeWidth={el.stroke * 2.6} strokeLinecap="round" strokeLinejoin="round"
        pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
      <path d={d} fill="none" stroke={BP_AMBER} strokeWidth={el.stroke} strokeLinecap="round" strokeLinejoin="round"
        pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
    </svg>
  );
};

const CompareBarEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = windowP(fps, frame, el.grow);
  const b = el.bbox;
  const st: React.CSSProperties = el.mode === 'areas'
    ? { left: b.x + (b.w * (1 - p)) / 2, top: b.y + b.h * (1 - p), width: b.w * p, height: b.h * p }
    : { left: b.x, top: b.y + b.h * (1 - p), width: b.w, height: b.h * p };
  return (
    <div style={{
      position: 'absolute', ...st, opacity: elOpacity(frame, el, 2, 5),
      background: el.emphasis ? BP_AMBER : 'rgba(245,158,11,0.45)', border: `2px solid ${BP_AMBER}`, boxSizing: 'border-box', borderRadius: 2,
    }} />
  );
};

const CountTextEl: React.FC<{ el: any }> = ({ el }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  fitGuard(el);
  const c = el.count;
  // Final value only (owner 2026-12-14): the bar grows, the
  // number never counts through invented intermediates.
  const text = `${c.pre}${formatCountValue(c.value, c.decimals)}${c.post}`;
  return (
    <div style={{
      ...box(el), ...FONT_CSS[el.fontKey], fontSize: el.fontSize, color: BP_AMBER, whiteSpace: 'nowrap',
      lineHeight: `${el.fontSize * LINE_HEIGHT[el.fontKey]}px`, textAlign: 'center', opacity: elOpacity(frame, el),
    }}>{text}</div>
  );
};

const EVENT_TEXT_ROLES_PAINT = new Set(['compare-label', 'compare-delta', 'diagram-title', 'diagram-node-title', 'diagram-node-sub', 'diagram-node-value']);

const EventLayer: React.FC<{ elements: El[]; platesDrawn?: boolean }> = ({ elements, platesDrawn = false }) => {
  const ev = (elements as any[]).filter((e) => e.kind === 'icon' || e.kind === 'diagram-node' || e.kind === 'diagram-edge'
    || e.kind === 'compare-bar' || (e.kind === 'text' && (EVENT_TEXT_ROLES_PAINT.has(e.role) || e.role === 'compare-value')));
  if (ev.length === 0) return null;
  // Icon plates are event elements of their own; a template that already
  // paints every plate (NumberCard) passes platesDrawn.
  const plates: any[] = []; // floating-icon plates are deleted with props.icons
  const panel = (elements as any[]).find((e) => e.kind === 'plate' && e.heroPanel);
  return (
    <>
      {panel ? <DiagramPanelEl el={panel} /> : null}
      {plates.map((p) => <PlateEl key={p.id} el={p} radius={8} />)}
      {ev.map((e) => {
        if (e.kind === 'icon') return <IconEl key={e.id} el={e} />;
        if (e.kind === 'diagram-edge') return <DiagramEdgeEl key={e.id} el={e} />;
        if (e.kind === 'diagram-node') return <DiagramNodeEl key={e.id} el={e} />;
        if (e.kind === 'compare-bar') return <CompareBarEl key={e.id} el={e} />;
        if (e.role === 'compare-value') return <CountTextEl key={e.id} el={e} />;
        const color = e.role === 'compare-delta' || e.role === 'diagram-title' || e.role === 'diagram-node-value'
          ? BP_AMBER : e.role === 'diagram-node-sub' ? MUTED : INK;
        return <TextEl key={e.id} el={e} color={color} align="center" letterSpacing={e.letterSpacing ?? 0} shadow={false} />;
      })}
    </>
  );
};

// The lifted line (DocPage diagram mode): the page dims and an image clone
// of the highlighted band rises from where it lies on the landed page to the
// diagram row, then dissolves as the first node fades in.
const DiagramLift: React.FC<{ shot: ShotData; doc: El; elements: El[] }> = ({ shot, doc, elements }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const lift = (elements as any[]).find((e) => e.kind === 'diagram-lift');
  if (!lift) return null;
  const t = frame / fps;
  const dimP = springProgress((t - lift.dim.from) / Math.max(0.01, lift.dim.to - lift.dim.from));
  const mp = windowP(fps, frame, lift.move);
  const f = lift.from;
  const g = lift.bbox;
  const cur = { x: f.x + (g.x - f.x) * mp, y: f.y + (g.y - f.y) * mp, w: f.w + (g.w - f.w) * mp, h: f.h + (g.h - f.h) * mp };
  const k = cur.w / f.w;
  const v = lift.view;
  const db = doc.bbox;
  const wrapL = v.cx - (v.z * db.w) / 2;
  const wrapT = v.cy - (v.z * db.h) / 2;
  const crop = (doc as any).crop as { x0: number; y0: number; x1: number; y1: number } | undefined;
  const inFrom = lift.frames.from;
  const visible = frame >= inFrom && frame < lift.frames.to;
  const fadeOut = interpolate(frame, [lift.frames.to - Math.round(0.45 * fps), lift.frames.to], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <>
      {t >= lift.dim.from ? <AbsoluteFill style={{ background: BP_NAVY, opacity: lift.dim.level * dimP }} /> : null}
      {visible ? (
        <div style={{
          position: 'absolute', left: cur.x, top: cur.y, width: cur.w, height: cur.h, overflow: 'hidden', opacity: fadeOut,
          boxShadow: `0 ${8 * k}px ${40 * k}px rgba(0,0,0,0.7)`, outline: `2px solid rgba(245,158,11,${0.9 * mp})`,
        }}>
          <div style={{ position: 'absolute', left: (wrapL - f.x) * k, top: (wrapT - f.y) * k, width: db.w * v.z * k, height: db.h * v.z * k }}>
            <Img src={staticFile(`img/${shot.asset!.file}`)} style={crop ? {
              position: 'absolute', maxWidth: 'none',
              width: `${100 / (crop.x1 - crop.x0)}%`, height: `${100 / (crop.y1 - crop.y0)}%`,
              left: `${(-crop.x0 / (crop.x1 - crop.x0)) * 100}%`, top: `${(-crop.y0 / (crop.y1 - crop.y0)) * 100}%`,
              objectFit: 'fill', filter: GRADE_FILTER,
            } : { width: '100%', height: '100%', objectFit: 'fill', filter: GRADE_FILTER }} />
          </div>
        </div>
      ) : null}
    </>
  );
};

// FrozenSequence (motion prototype): plays a shotlist slice with
// shotlist-driven transitions. A shot's transition_in {kind, dur_s, dir}
// runs over the FIRST dur_s of that shot (its beats keep their timing);
// the outgoing shot is held dur_s past its end underneath — its text has
// already faded at its own `out`, so text never cross-fades onto text
// (the E6 B2_C9 class): layout-side, validateSequence refuses an incoming
// text element that starts inside the transition window.
export const FrozenSequence: React.FC<{ shots: ShotData[] }> = ({ shots }) => {
  useFontsReady();
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  // Render-time enforcement: a transition that would put incoming text
  // inside its window throws (LimitError), exactly like a layout limit.
  useMemo(() => validateTransitions(shots as any, { width, height, fps }), [shots, width, height, fps]);
  const t0 = (shots[0] as any).start ?? 0;
  return (
    <AbsoluteFill style={{ background: BP_NAVY }}>
      {shots.map((sh: any, i) => {
        const C = TEMPLATES[sh.template];
        if (!C) throw new Error(`unknown template ${sh.template}`);
        const from = Math.round(((sh.start ?? 0) - t0) * fps);
        const next: any = shots[i + 1];
        const hold = next?.transition_in ? Math.round(next.transition_in.dur_s * fps) : 0;
        const dur = Math.round(sh.duration_s * fps) + hold;
        const tr = sh.transition_in;
        let style: React.CSSProperties = {};
        let edge: number | undefined;
        if (tr && frame >= from && frame < from + Math.round(tr.dur_s * fps)) {
          const u = (frame - from) / Math.max(1, Math.round(tr.dur_s * fps));
          const st = transitionStyles(tr.kind, u, tr.dir, width);
          style = st.in;
          edge = (st as any).edge;
        }
        if (next?.transition_in) {
          const nf = Math.round(((next.start ?? 0) - t0) * fps);
          const nd = Math.round(next.transition_in.dur_s * fps);
          if (frame >= nf && frame < nf + nd) {
            style = { ...style, ...transitionStyles(next.transition_in.kind, (frame - nf) / Math.max(1, nd), next.transition_in.dir, width).out };
          }
        }
        return (
          <Sequence key={sh.shot_id} from={from} durationInFrames={dur} layout="none">
            <AbsoluteFill style={style}><C shot={sh} /></AbsoluteFill>
            {edge !== undefined ? <div style={{ position: 'absolute', top: 0, bottom: 0, left: edge - 2, width: 4, background: BP_AMBER, opacity: 0.85 }} /> : null}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

export const FrozenShot: React.FC<{ shot: ShotData }> = ({ shot }) => {
  useFontsReady();
  const C = TEMPLATES[shot.template];
  if (!C) throw new Error(`unknown template ${shot.template}`);
  return <C shot={shot} />;
};
