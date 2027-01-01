// STORYTELLING REGISTRY — word-level VO cue sheet (owner order
// 2027-01-01 07:36 EST, PR storytelling-guardrails).
//
// A cue sheet binds a storytelling shot's beats to the narrator's words:
// each cue names one word of the word-level alignment (its `startMs`)
// and one beat of the template. resolveVoCues() turns the sheet into the
// template's own frame props, deterministically (pure: no clock, no
// randomness, no I/O):
//
//   frame = round((word.startMs - sceneStartMs) * fps / 1000) + offsetFrames
//
// offsetFrames defaults to -2: the picture lands two frames before the
// stressed word (the eye leads the ear). The beats it fills, by the
// merged templates' own prop names (no rename):
//
//   DossierCastGrid      spotlight[] {fromFrame, index}      kind 'spotlight'
//   PrimaryArtifactCard  highlightStartFrame                 kind 'highlight'
//   FlowNetworkDiagram   spotlight[] {fromFrame, nodeId}     kind 'node'
//                        edgeStarts[] (one per edge)         kind 'edge'
//   MapLocationZoom      arriveFrames[] (one per stop)       kind 'arrive'
//   CodeSpecTerminal     highlights[k].fromFrame             kind 'code'
//
// Checks (errors refuse the whole sheet with one readable message; the
// warnings come back to the caller): the sheet parses (zod); anchors are
// unique; each cue's word exists (and matches `expect` when given); word
// timestamps run forward; every frame sits inside the shot (alignment
// bounds); cue frames strictly increase in sheet order; spotlight-like
// cues (spotlight / node / code) sit >= 18 frames apart; edge and arrive
// cues cover every edge / stop exactly once; the resolved props pass the
// template's own timing rules (story-geometry.mjs). Warnings: a word
// aligned with confidence < 0.6, and a beat that moves on before its
// words can be read (motion.ts dwell).
import { z } from 'zod';
import { STORY_MIN_HOLD_FRAMES, flowEdgeStartsError, mapArriveFramesError } from '../story-geometry.mjs';
import { dwell } from '../motion';

export const VO_CUE_OFFSET_FRAMES = -2;
export const VO_MIN_CONF = 0.6;
/** Minimum gap between spotlight-like cues (frames). */
export const VO_MIN_CUE_GAP_FRAMES = STORY_MIN_HOLD_FRAMES;

export const VO_TEMPLATES = ['DossierCastGrid', 'PrimaryArtifactCard', 'FlowNetworkDiagram', 'MapLocationZoom', 'CodeSpecTerminal'] as const;

export const voWordSchema = z.object({
  text: z.string().min(1),
  startMs: z.number().min(0),
  endMs: z.number().min(0).optional(),
  /** Aligner confidence 0..1 (warned below 0.6). */
  conf: z.number().min(0).max(1).optional(),
});

export const voCueTargetSchema = z.discriminatedUnion('kind', [
  z.object({ kind: z.literal('spotlight'), index: z.number().int().min(0).nullable() }),
  z.object({ kind: z.literal('highlight') }),
  z.object({ kind: z.literal('node'), nodeId: z.string().min(1).nullable() }),
  z.object({ kind: z.literal('edge'), edge: z.number().int().min(0) }),
  z.object({ kind: z.literal('arrive'), stop: z.number().int().min(0) }),
  z.object({ kind: z.literal('code'), highlight: z.number().int().min(0) }),
]);

export const voCueSchema = z.object({
  /** Unique name of the beat ("spot-sbf", "edge-2"). */
  anchor: z.string().min(1),
  /** Index into `words`. */
  word: z.number().int().min(0),
  /** The word expected at that index (case / punctuation folded) —
   * guards against a shifted alignment. */
  expect: z.string().min(1).optional(),
  target: voCueTargetSchema,
});

export const voCueSheetSchema = z.object({
  template: z.enum(VO_TEMPLATES),
  fps: z.number().int().positive().default(30),
  /** Where the shot starts on the narration clock. */
  sceneStartMs: z.number().min(0),
  durationInFrames: z.number().int().positive(),
  offsetFrames: z.number().int().min(-6).max(0).default(VO_CUE_OFFSET_FRAMES),
  words: z.array(voWordSchema).min(1),
  cues: z.array(voCueSchema).min(1),
});

export type VoWord = z.infer<typeof voWordSchema>;
export type VoCue = z.infer<typeof voCueSchema>;
export type VoCueSheet = z.input<typeof voCueSheetSchema>;
export type VoCueFrame = { anchor: string; kind: string; frame: number; word: string; startMs: number };
export type VoCueResult = { props: Record<string, any>; frames: VoCueFrame[]; warnings: string[] };

export class VoCueError extends Error {
  issues: string[];
  constructor(issues: string[]) {
    super(`VO cue sheet refused:\n- ${issues.join('\n- ')}`);
    this.name = 'VoCueError';
    this.issues = issues;
  }
}

const KINDS: Record<string, string[]> = {
  DossierCastGrid: ['spotlight'],
  PrimaryArtifactCard: ['highlight'],
  FlowNetworkDiagram: ['node', 'edge'],
  MapLocationZoom: ['arrive'],
  CodeSpecTerminal: ['code'],
};
const SPOTLIGHT_LIKE = new Set(['spotlight', 'node', 'code']);

const fold = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
const wordsIn = (...t: Array<string | undefined | null>) => t.filter(Boolean).join(' ').split(/\s+/).filter(Boolean).length;

/** Readable zod issues: `cues.1.target.kind: Invalid input`. */
export function formatZodIssues(err: z.ZodError): string[] {
  return err.issues.map((i) => `${i.path.length ? i.path.join('.') : '(sheet)'}: ${i.message}`);
}

/** The frame of one word on the shot clock (before bounds checks). */
export function wordFrame(startMs: number, sceneStartMs: number, fps: number, offsetFrames: number): number {
  return Math.round(((startMs - sceneStartMs) * fps) / 1000) + offsetFrames;
}

/** Resolve a cue sheet onto a template's props. Throws VoCueError with
 * every problem found; returns new props (the input is not mutated),
 * the resolved frame of every cue, and warnings. */
export function resolveVoCues(sheetIn: VoCueSheet, props: Record<string, any>): VoCueResult {
  const parsed = voCueSheetSchema.safeParse(sheetIn);
  if (!parsed.success) throw new VoCueError(formatZodIssues(parsed.error));
  const sheet = parsed.data;
  const errors: string[] = [];
  const warnings: string[] = [];
  const out: Record<string, any> = JSON.parse(JSON.stringify(props ?? {}));
  const allowed = KINDS[sheet.template];

  for (let i = 1; i < sheet.words.length; i++) {
    if (sheet.words[i].startMs < sheet.words[i - 1].startMs) errors.push(`words[${i}] starts at ${sheet.words[i].startMs} ms, before words[${i - 1}] (${sheet.words[i - 1].startMs} ms) — the alignment must run forward`);
  }
  const seen = new Set<string>();
  const frames: VoCueFrame[] = [];
  sheet.cues.forEach((c, k) => {
    if (seen.has(c.anchor)) errors.push(`cues[${k}] anchor "${c.anchor}" is not unique`);
    seen.add(c.anchor);
    if (!allowed.includes(c.target.kind)) {
      errors.push(`cues[${k}] (${c.anchor}) target kind "${c.target.kind}" does not drive ${sheet.template} (allowed: ${allowed.join(', ')})`);
      return;
    }
    const w = sheet.words[c.word];
    if (!w) { errors.push(`cues[${k}] (${c.anchor}) word ${c.word} is not in the alignment (0..${sheet.words.length - 1})`); return; }
    if (c.expect !== undefined && fold(c.expect) !== fold(w.text)) errors.push(`cues[${k}] (${c.anchor}) expects "${c.expect}" but word ${c.word} is "${w.text}" — the alignment has shifted`);
    if (w.conf !== undefined && w.conf < VO_MIN_CONF) warnings.push(`cues[${k}] (${c.anchor}) word "${w.text}" aligned with confidence ${w.conf} (< ${VO_MIN_CONF}) — check it by ear`);
    if (w.startMs < sheet.sceneStartMs) { errors.push(`cues[${k}] (${c.anchor}) word "${w.text}" at ${w.startMs} ms is before the shot starts (${sheet.sceneStartMs} ms)`); return; }
    let f = wordFrame(w.startMs, sheet.sceneStartMs, sheet.fps, sheet.offsetFrames);
    if (f < 0) f = 0; // a word inside the first |offset| frames lands on frame 0
    if (f >= sheet.durationInFrames) { errors.push(`cues[${k}] (${c.anchor}) word "${w.text}" resolves to frame ${f}, outside the shot [0, ${sheet.durationInFrames})`); return; }
    frames.push({ anchor: c.anchor, kind: c.target.kind, frame: f, word: w.text, startMs: w.startMs });
  });
  for (let i = 1; i < frames.length; i++) {
    if (frames[i].frame <= frames[i - 1].frame) errors.push(`cue "${frames[i].anchor}" (frame ${frames[i].frame}) does not come after "${frames[i - 1].anchor}" (frame ${frames[i - 1].frame}) — cue frames must strictly increase`);
  }
  const spots = frames.filter((f) => SPOTLIGHT_LIKE.has(f.kind));
  for (let i = 1; i < spots.length; i++) {
    const gap = spots[i].frame - spots[i - 1].frame;
    if (gap > 0 && gap < VO_MIN_CUE_GAP_FRAMES) errors.push(`cue "${spots[i].anchor}" is ${gap} frames after "${spots[i - 1].anchor}" — spotlight cues need >= ${VO_MIN_CUE_GAP_FRAMES} frames between them`);
  }
  if (errors.length) throw new VoCueError(errors);

  const byAnchor = new Map(frames.map((f) => [f.anchor, f.frame]));
  const cueFrame = (c: VoCue) => byAnchor.get(c.anchor) as number;
  const cuesOf = (kind: string) => sheet.cues.filter((c) => c.target.kind === kind);

  if (sheet.template === 'DossierCastGrid') {
    const n = (out.members ?? []).length;
    out.spotlight = cuesOf('spotlight').map((c: any) => {
      if (c.target.index !== null && c.target.index >= n) errors.push(`cue "${c.anchor}" spotlights member ${c.target.index}, not in the cast (0..${n - 1})`);
      return { fromFrame: cueFrame(c), index: c.target.index };
    });
    delete out.activeIndex;
  } else if (sheet.template === 'PrimaryArtifactCard') {
    const hs = cuesOf('highlight');
    if (hs.length !== 1) errors.push(`PrimaryArtifactCard takes exactly one highlight cue (got ${hs.length})`);
    else if (!out.highlightPhrase) errors.push('PrimaryArtifactCard highlight cue given but props.highlightPhrase is empty');
    else {
      out.highlightStartFrame = cueFrame(hs[0]);
      const end = out.highlightStartFrame + (out.highlightDurationFrames ?? 30);
      if (end > sheet.durationInFrames) errors.push(`PrimaryArtifactCard highlight would end at frame ${end}, after the shot (${sheet.durationInFrames})`);
    }
  } else if (sheet.template === 'FlowNetworkDiagram') {
    const ids = new Set((out.nodes ?? []).map((nd: any) => nd.id));
    const nodes = cuesOf('node');
    if (nodes.length) {
      out.spotlight = nodes.map((c: any) => {
        if (c.target.nodeId !== null && !ids.has(c.target.nodeId)) errors.push(`cue "${c.anchor}" spotlights node "${c.target.nodeId}", not in the diagram`);
        return { fromFrame: cueFrame(c), nodeId: c.target.nodeId };
      });
    }
    const edges = cuesOf('edge');
    if (edges.length) {
      const m = (out.edges ?? []).length;
      const starts: number[] = new Array(m).fill(-1);
      edges.forEach((c: any) => {
        if (c.target.edge >= m) errors.push(`cue "${c.anchor}" starts edge ${c.target.edge}, not in the diagram (0..${m - 1})`);
        else if (starts[c.target.edge] >= 0) errors.push(`edge ${c.target.edge} is cued twice`);
        else starts[c.target.edge] = cueFrame(c);
      });
      if (starts.some((v) => v < 0)) errors.push(`edge cues must cover every edge exactly once (${m} edges, ${edges.length} cues)`);
      else {
        out.edgeStarts = starts;
        const e = flowEdgeStartsError(out);
        if (e) errors.push(`FlowNetworkDiagram ${e}`);
        const last = starts[m - 1] + (out.drawFrames ?? 26);
        if (last >= sheet.durationInFrames) errors.push(`FlowNetworkDiagram last edge would finish drawing at frame ${last}, not inside the shot (${sheet.durationInFrames})`);
      }
    }
  } else if (sheet.template === 'MapLocationZoom') {
    const stops = out.stops ?? [];
    const arr: number[] = new Array(stops.length).fill(-1);
    cuesOf('arrive').forEach((c: any) => {
      if (c.target.stop >= stops.length) errors.push(`cue "${c.anchor}" arrives at stop ${c.target.stop}, not on the map (0..${stops.length - 1})`);
      else if (arr[c.target.stop] >= 0) errors.push(`stop ${c.target.stop} is cued twice`);
      else arr[c.target.stop] = cueFrame(c);
    });
    if (arr.some((v) => v < 0)) errors.push(`arrive cues must cover every stop exactly once (${stops.length} stops)`);
    else {
      out.arriveFrames = arr;
      const e = mapArriveFramesError(out, STORY_MIN_HOLD_FRAMES);
      if (e) errors.push(`MapLocationZoom ${e}`);
      const lastHold = stops[stops.length - 1]?.holdFrames ?? out.holdFrames ?? 75;
      if (arr[arr.length - 1] + lastHold > sheet.durationInFrames) errors.push(`MapLocationZoom last stop would hold until frame ${arr[arr.length - 1] + lastHold}, after the shot (${sheet.durationInFrames})`);
      for (let i = 0; i + 1 < stops.length; i++) {
        const need = dwell(wordsIn(stops[i].name, stops[i].date, stops[i].caption));
        const held = arr[i + 1] - (out.travelFrames ?? 60) - arr[i];
        if (held < need) warnings.push(`stop ${i} card is held ${held} frames; its ${wordsIn(stops[i].name, stops[i].date, stops[i].caption)} words need ~${need} to read`);
      }
    }
  } else if (sheet.template === 'CodeSpecTerminal') {
    const hls = out.highlights ?? [];
    const done = new Set<number>();
    cuesOf('code').forEach((c: any) => {
      const k = c.target.highlight;
      if (k >= hls.length) { errors.push(`cue "${c.anchor}" drives highlight ${k}, not in props.highlights (0..${hls.length - 1})`); return; }
      if (done.has(k)) { errors.push(`highlight ${k} is cued twice`); return; }
      done.add(k);
      hls[k].fromFrame = cueFrame(c);
    });
    for (let k = 0; k < hls.length; k++) {
      if (k > 0 && hls[k].fromFrame <= hls[k - 1].fromFrame) errors.push(`CodeSpecTerminal highlights must run in strictly increasing fromFrame order (highlight ${k} at ${hls[k].fromFrame})`);
      const to = hls[k].toFrame;
      if (to !== undefined && to !== null) {
        if (to <= hls[k].fromFrame) errors.push(`CodeSpecTerminal highlight ${k} toFrame ${to} is not after its cued fromFrame ${hls[k].fromFrame} — drop toFrame or move the cue`);
        if (hls[k + 1] && to > hls[k + 1].fromFrame) errors.push(`CodeSpecTerminal highlight ${k} toFrame ${to} runs past highlight ${k + 1} (frame ${hls[k + 1].fromFrame})`);
      }
      const a = hls[k].annotation;
      if (a && hls[k + 1]) {
        const need = dwell(wordsIn(a.label, a.title, a.body));
        const gap = hls[k + 1].fromFrame - hls[k].fromFrame;
        if (gap < need) warnings.push(`highlight ${k} annotation is up ${gap} frames; its ${wordsIn(a.label, a.title, a.body)} words need ~${need} to read`);
      }
    }
  }
  if (errors.length) throw new VoCueError(errors);
  return { props: out, frames, warnings };
}
