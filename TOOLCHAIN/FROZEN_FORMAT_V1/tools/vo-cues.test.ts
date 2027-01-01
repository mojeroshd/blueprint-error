// Word-level VO cue sheet tests (PR storytelling-guardrails, owner
// order 2027-01-01 07:36 EST): src/templates/storytelling/schemas/
// vo-cues.ts — schema, deterministic resolver onto each of the five
// templates' real props, and every refusal / warning it promises. The
// resolved props are then laid out by the real layout engine.
//
// Run (CI, Node 24):  node TOOLCHAIN/FROZEN_FORMAT_V1/tools/vo-cues.test.ts --node-modules <tree>
// Node 22:            node --experimental-strip-types ... (same args)
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { LIB, SRC, ST, goldenShots, importTs, nodeModules, reporter } from './story_test_harness.mjs';

const NM: string = nodeModules();
const { check, done } = reporter('vo-cues.test');
const { mod: V } = await importTs(NM, path.join(ST, 'schemas', 'vo-cues.ts'));
const LAY = await import(pathToFileURL(path.join(SRC, 'layout.mjs')).href);
const { env, shots } = goldenShots();
const G = (t: string) => JSON.parse(JSON.stringify(shots.find((s: any) => s.template === t)));
void LIB;

// 30 fps: a word at sceneStart + 2000 ms is frame 60 - 2 = 58.
const words = (ms: number[], conf: number[] = []) => ms.map((m, i) => ({ text: `w${i}`, startMs: m, endMs: m + 250, conf: conf[i] ?? 0.95 }));
const refuse = (fn: () => unknown, re: RegExp) => {
  try { fn(); return `no refusal`; } catch (e: any) { return re.test(String(e?.message)) && e?.name === 'VoCueError' ? '' : String(e?.message); }
};
const lays = (shot: any) => { try { LAY.layoutShot(shot, env); return ''; } catch (e: any) { return String(e?.message); } };

check('wordFrame: (startMs - sceneStartMs) * fps / 1000 + offset', V.wordFrame(12000, 10000, 30, -2) === 58 && V.wordFrame(10000, 10000, 30, -2) === -2);
check('defaults: offsetFrames -2, min conf 0.6, min spotlight gap 18 f', V.VO_CUE_OFFSET_FRAMES === -2 && V.VO_MIN_CONF === 0.6 && V.VO_MIN_CUE_GAP_FRAMES === 18);

// --- DossierCastGrid: spotlight[] {fromFrame, index}
{
  const shot = G('DossierCastGrid');
  const sheet = { template: 'DossierCastGrid', sceneStartMs: 10000, durationInFrames: shot.duration_s * 30,
    words: words([10500, 12000, 13400, 15000]),
    cues: [{ anchor: 'a', word: 1, expect: 'W1', target: { kind: 'spotlight', index: 0 } }, { anchor: 'b', word: 3, target: { kind: 'spotlight', index: 2 } }] };
  const r = V.resolveVoCues(sheet, shot.props);
  check('dossier: cues land on spotlight[] fromFrame (lead 2 f)', JSON.stringify(r.props.spotlight) === '[{"fromFrame":58,"index":0},{"fromFrame":148,"index":2}]', JSON.stringify(r.props.spotlight));
  check('dossier: input props are not mutated', JSON.stringify(shot.props) === JSON.stringify(G('DossierCastGrid').props));
  check('dossier: deterministic (same sheet -> same props)', JSON.stringify(V.resolveVoCues(sheet, shot.props)) === JSON.stringify(r));
  const s2 = { ...shot, props: r.props };
  check('dossier: resolved props lay out', lays(s2) === '', lays(s2));
  check('dossier: a member index outside the cast refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: 'x', word: 1, target: { kind: 'spotlight', index: 9 } }] }, shot.props), /not in the cast/) === '');
  check('dossier: cues < 18 f apart refuse', refuse(() => V.resolveVoCues({ ...sheet, words: words([10500, 12000, 12400, 15000]), cues: [sheet.cues[0], { anchor: 'c', word: 2, target: { kind: 'spotlight', index: 1 } }] }, shot.props), /need >= 18 frames/) === '');
  check('dossier: a low-confidence word warns (not refuses)', V.resolveVoCues({ ...sheet, words: words([10500, 12000, 13400, 15000], [0.9, 0.5]) }, shot.props).warnings.some((w: string) => /confidence 0.5/.test(w)));
  check('dossier: a shifted alignment (expect mismatch) refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ ...sheet.cues[0], expect: 'nope' }] }, shot.props), /alignment has shifted/) === '');
  check('dossier: duplicate anchors refuse', refuse(() => V.resolveVoCues({ ...sheet, cues: [sheet.cues[0], { ...sheet.cues[1], anchor: 'a' }] }, shot.props), /not unique/) === '');
  check('dossier: non-monotonic cue frames refuse', refuse(() => V.resolveVoCues({ ...sheet, cues: [sheet.cues[1], { ...sheet.cues[0], anchor: 'z' }] }, shot.props), /strictly increase/) === '');
  check('dossier: a word before the shot refuses (alignment bounds)', refuse(() => V.resolveVoCues({ ...sheet, words: words([9000, 12000, 13400, 15000]), cues: [{ anchor: 'e', word: 0, target: { kind: 'spotlight', index: 0 } }] }, shot.props), /before the shot starts/) === '');
  check('dossier: a word after the shot refuses (alignment bounds)', refuse(() => V.resolveVoCues({ ...sheet, words: words([10500, 12000, 13400, 99000]), cues: [{ anchor: 'l', word: 3, target: { kind: 'spotlight', index: 0 } }] }, shot.props), /outside the shot/) === '');
  check('dossier: backwards word timestamps refuse', refuse(() => V.resolveVoCues({ ...sheet, words: words([10500, 12000, 11000, 15000]) }, shot.props), /must run forward/) === '');
  check('dossier: a word index past the alignment refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: 'q', word: 40, target: { kind: 'spotlight', index: 0 } }] }, shot.props), /not in the alignment/) === '');
  check('dossier: a target kind of another template refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: 'q', word: 1, target: { kind: 'edge', edge: 0 } }] }, shot.props), /does not drive DossierCastGrid/) === '');
  check('schema: a malformed sheet refuses with a readable zod path', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: '', word: -1, target: { kind: 'nope' } }] }, shot.props), /cues\.0\./) === '');
  check('schema: an unknown template refuses', refuse(() => V.resolveVoCues({ ...sheet, template: 'QuoteCard' }, shot.props), /template/) === '');
  check('dossier: a word inside the first 2 frames lands on frame 0', V.resolveVoCues({ ...sheet, words: words([10020, 12000, 13400, 15000]), cues: [{ anchor: 'f', word: 0, target: { kind: 'spotlight', index: 0 } }] }, shot.props).props.spotlight[0].fromFrame === 0);
}

// --- PrimaryArtifactCard: highlightStartFrame
{
  const shot = G('PrimaryArtifactCard');
  const sheet = { template: 'PrimaryArtifactCard', sceneStartMs: 0, durationInFrames: shot.duration_s * 30, words: words([400, 1500]), cues: [{ anchor: 'hl', word: 1, target: { kind: 'highlight' } }] };
  const r = V.resolveVoCues(sheet, shot.props);
  check('artifact: the cue sets highlightStartFrame', r.props.highlightStartFrame === 43, String(r.props.highlightStartFrame));
  check('artifact: resolved props lay out', lays({ ...shot, props: r.props }) === '', lays({ ...shot, props: r.props }));
  check('artifact: two highlight cues refuse', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: 'a', word: 0, target: { kind: 'highlight' } }, { anchor: 'b', word: 1, target: { kind: 'highlight' } }] }, shot.props), /exactly one highlight cue/) === '');
}

// --- FlowNetworkDiagram: spotlight[] + edgeStarts[]
{
  const shot = G('FlowNetworkDiagram');
  const m = shot.props.edges.length;
  const ms = Array.from({ length: m }, (_, k) => 800 + k * 1400);
  const sheet = { template: 'FlowNetworkDiagram', sceneStartMs: 0, durationInFrames: shot.duration_s * 30, words: words(ms),
    cues: ms.map((_, k) => ({ anchor: `edge-${k}`, word: k, target: { kind: 'edge', edge: k } })) };
  const r = V.resolveVoCues(sheet, shot.props);
  check('flow: edge cues fill edgeStarts[] (one per edge)', Array.isArray(r.props.edgeStarts) && r.props.edgeStarts.length === m && r.props.edgeStarts[0] === 22, JSON.stringify(r.props.edgeStarts));
  check('flow: resolved props lay out', lays({ ...shot, props: r.props }) === '', lays({ ...shot, props: r.props }));
  check('flow: a partial edge cue set refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: sheet.cues.slice(0, 1) }, shot.props), /cover every edge exactly once/) === '');
  const id = shot.props.nodes[1].id;
  const r2 = V.resolveVoCues({ ...sheet, words: words([900, 3000]), cues: [{ anchor: 'n', word: 1, target: { kind: 'node', nodeId: id } }] }, shot.props);
  check('flow: node cues fill spotlight[] {fromFrame, nodeId}', JSON.stringify(r2.props.spotlight) === JSON.stringify([{ fromFrame: 88, nodeId: id }]));
  check('flow: an unknown node refuses', refuse(() => V.resolveVoCues({ ...sheet, words: words([900, 3000]), cues: [{ anchor: 'n', word: 1, target: { kind: 'node', nodeId: 'ghost' } }] }, shot.props), /not in the diagram/) === '');
}

// --- MapLocationZoom: arriveFrames[]
{
  const shot = G('MapLocationZoom');
  const n = shot.props.stops.length;
  const tf = shot.props.travelFrames ?? 60;
  const hold = shot.props.holdFrames ?? 75;
  // The default cadence's own arrivals (intro + travel + k * (travel + hold)),
  // spoken 2 frames later so the -2 lead lands them exactly.
  const ms = Array.from({ length: n }, (_, k) => Math.round((((shot.props.introFrames ?? 24) + tf + k * (tf + hold) + 2) / 30) * 1000));
  const sheet = { template: 'MapLocationZoom', sceneStartMs: 0, durationInFrames: shot.duration_s * 30, words: words(ms),
    cues: ms.map((_, k) => ({ anchor: `stop-${k}`, word: k, target: { kind: 'arrive', stop: k } })) };
  const r = V.resolveVoCues(sheet, shot.props);
  check('map: arrive cues fill arriveFrames[] (one per stop)', Array.isArray(r.props.arriveFrames) && r.props.arriveFrames.length === n, JSON.stringify(r.props.arriveFrames));
  check('map: resolved props lay out', lays({ ...shot, props: r.props }) === '', lays({ ...shot, props: r.props }));
  const SG = await import(pathToFileURL(path.join(ST, 'story-geometry.mjs')).href);
  const tl = SG.mapTimeline(r.props);
  check('map: the camera lands on each stop at its cued frame', tl.segs.every((sg: any, i: number) => sg.arrive === r.props.arriveFrames[i]));
  if (n > 1) {
    const tight = { ...sheet, words: words([ms[0], ms[0] + Math.round(((tf + 5) / 30) * 1000), ...ms.slice(2)]) };
    check('map: a stop held < 18 f before the next flight refuses', refuse(() => V.resolveVoCues(tight, shot.props), /held/) === '');
  }
  check('map: cued arrivals equal the default cadence -> identical timeline', JSON.stringify(SG.mapTimeline(r.props).segs.map((x: any) => x.arrive)) === JSON.stringify(SG.mapTimeline(shot.props).segs.map((x: any) => x.arrive)));
  if (n > 1) check('map: a missing stop cue refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: sheet.cues.slice(0, n - 1) }, shot.props), /cover every stop/) === '');
}

// --- CodeSpecTerminal: highlights[].fromFrame
{
  const shot = G('CodeSpecTerminal');
  const sheet = { template: 'CodeSpecTerminal', sceneStartMs: 5000, durationInFrames: shot.duration_s * 30, words: words([5400, 7100, 10300]),
    cues: [{ anchor: 'len', word: 1, target: { kind: 'code', highlight: 0 } }, { anchor: 'ptr', word: 2, target: { kind: 'code', highlight: 1 } }] };
  const src = JSON.parse(JSON.stringify(shot.props)); delete src.highlights[0].toFrame;
  const r = V.resolveVoCues(sheet, src);
  check('code: cues set highlights[k].fromFrame', r.props.highlights[0].fromFrame === 61 && r.props.highlights[1].fromFrame === 157, JSON.stringify(r.props.highlights.map((h: any) => h.fromFrame)));
  check('code: resolved props lay out', lays({ ...shot, props: r.props }) === '', lays({ ...shot, props: r.props }));
  check('code: a kept toFrame that the cue overruns refuses cleanly', refuse(() => V.resolveVoCues({ ...sheet, words: words([5400, 10300, 11000]), cues: [{ anchor: 'len', word: 2, target: { kind: 'code', highlight: 0 } }] }, shot.props), /toFrame|strictly increasing/) === '');
  check('code: a cue for a highlight that does not exist refuses', refuse(() => V.resolveVoCues({ ...sheet, cues: [{ anchor: 'x', word: 1, target: { kind: 'code', highlight: 5 } }] }, src), /not in props.highlights/) === '');
  const quick = V.resolveVoCues({ ...sheet, words: words([5400, 7100, 7900]) }, src);
  check('code: an annotation moved on before it can be read warns (dwell)', quick.warnings.some((w: string) => /need ~\d+ to read/.test(w)), JSON.stringify(quick.warnings));
}

done();
