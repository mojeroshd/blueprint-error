#!/usr/bin/env node
/** Executed proof for the scene-as-event layer (docs/SCENE-AS-EVENT.md).
 * Fixture: E21 Petrodollar loop. Writes proof.json + SVG frames to out dir.
 * Usage: node tools/scene_as_event_proof.mjs [outdir]
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  planSequence, renderSceneSvg, compareNumbers, iconStateAt,
  parallaxTransform, cameraStateAt, TEMPLATES, REQUIRED_PROPS,
} from "../src/scene-as-event.mjs";
import { CONTRACTS } from "../src/contracts.mjs";

const out = process.argv[2] || "out";
fs.mkdirSync(out, { recursive: true });
const checks = [];
const check = (id, ok, detail = null) => checks.push({ id, ok: !!ok, detail });

const shots = [
  { shot_id: "E21_S1", template: "DocPage", start: 0, end: 5, duration_s: 5,
    narration: "In 1974 oil was priced in dollars.",
    props: { docAspect: 0.75, camera_move: "pan-v", depth_layers: 3 } },
  { shot_id: "E21_S2", template: "MoneyFlow2", start: 5, end: 12, duration_s: 7,
    narration: "The loop: oil, dollars, Treasuries, security.",
    props: { title: "The petrodollar loop", kicker: "1974",
      document: [
        "# The petrodollar loop",
        "- Oil priced in dollars -> Saudi Arabia earns dollars",
        "- Saudi Arabia earns dollars -> buys U.S. Treasury bonds",
        "- buys U.S. Treasury bonds -> America guarantees security",
      ].join("\n"),
      source: { label: "E21 claim ledger" },
      icons: ["money", "document", "network"] } },
  { shot_id: "E21_S3", template: "NumberCard2", start: 12, end: 17, duration_s: 5,
    narration: "A barrel went from $2.90 to $11.65.",
    props: { value: 11.65, title: "Price of a barrel", kicker: "1973-74",
      compare: { a: 2.9, b: 11.65, unit: "USD", label_a: "1973", label_b: "1974" },
      icons: ["arrow_up"] } },
  { shot_id: "E21_S4", template: "PhotoFull", start: 17, end: 22, duration_s: 5,
    narration: "Gas lines, 1974.",
    props: { title: "Gas lines, 1974", depth_layers: 4, camera_move: "push-in" } },
  { shot_id: "E21_S5", template: "KineticStatement", start: 22, end: 26, duration_s: 4,
    narration: "If one link frays, who stops getting paid?",
    props: { statement: "If one link frays, who stops getting paid?" } },
];

const { scenes, audit } = planSequence({ shots, rotate_doc_moves: true });

// contracts are the single source of truth, not a local copy
check("contracts.templates_match", JSON.stringify([...TEMPLATES].sort()) ===
  JSON.stringify(Object.keys(CONTRACTS.templates).sort()));
check("contracts.required_props_match", Object.entries(CONTRACTS.templates)
  .every(([k, v]) => JSON.stringify(REQUIRED_PROPS[k]) === JSON.stringify(v.required_props || [])));

check("sequence.scenes", scenes.length === 5, scenes.length);
check("sequence.audit_clean", audit.violations.length === 0, audit.violations);
for (const s of scenes) check(`guard.${s.scene_id}`, s.guard.violations.length === 0, s.guard.violations);

const diagram = scenes[1].diagram;
check("diagram.nodes", diagram.graph.nodes.length === 4, diagram.graph.nodes.map((n) => n.label));
check("diagram.edges", diagram.graph.edges.length === 3);
check("diagram.flow_payload", diagram.flow.flow.nodes.length === 4 && diagram.flow.flow.links.length === 3);
check("transition.match_cut", scenes[1].transition.type === "match-cut", scenes[1].transition);
check("camera.doc_move", scenes[0].camera.mode === "pan-v", scenes[0].camera.mode);
check("camera.land_hold", scenes.every((s) => s.camera.land_s >= 0.6 && s.camera.hold_s >= 0.55),
  scenes.map((s) => [s.camera.land_s, s.camera.hold_s]));

const cmp = compareNumbers({ a: 2.9, b: 11.65, unit: "USD" });
check("numbers.delta_computed", Math.abs(cmp.delta - 8.75) < 1e-9, cmp.display);
check("numbers.pct_computed", Math.abs(cmp.pct * 100 - 301.7) < 0.2 && cmp.display.b === "$11.65", cmp.display);
check("numbers.zero_baseline", compareNumbers({ a: 0, b: 5, unit: "USD" }).pct === null);

// icons draw to completion inside their scene
let iconsDone = 0;
for (const s of scenes) for (const icon of s.icons) {
  if (iconStateAt(icon, s.t1 - 0.01).dash === 0) iconsDone++;
}
check("icons.drawn", iconsDone === 4, iconsDone);

// parallax: deeper plate moves more, text depth stays 0
const cam = cameraStateAt(scenes[3], 20);
const near = parallaxTransform(0.75, cam), far = parallaxTransform(0.25, cam);
check("parallax.depth_order", Math.abs(near.tx) >= Math.abs(far.tx) && near.s >= far.s, { near, far });
check("parallax.text_flat", scenes.every((s) => s.layers
  .filter((l) => l.role === "text" || l.role === "number").every((l) => l.depth === 0)));

// sampled frames: audit holds and SVG renders at every sample
let frames = 0, minGap = Infinity;
for (const s of scenes) {
  for (let t = s.t0; t < s.t1; t += 1 / 30) {
    const svg = renderSceneSvg(s, t);
    if (!svg.startsWith("<svg")) check(`render.${s.scene_id}`, false, t);
    frames++;
  }
  const fg = s.layers.filter((l) => l.role !== "plate" && l.role !== "panel");
  for (let i = 0; i < fg.length; i++) for (let j = i + 1; j < fg.length; j++) {
    const a = fg[i].box, b = fg[j].box;
    const dx = Math.max(b.x - (a.x + a.w), a.x - (b.x + b.w));
    const dy = Math.max(b.y - (a.y + a.h), a.y - (b.y + b.h));
    minGap = Math.min(minGap, Math.max(dx, dy));
  }
}
check("frames.sampled", frames >= 700, frames);
check("frames.min_gap", minGap >= 0, Math.round(minGap));

// stills for visual review: mid-scene of each shot
for (const s of scenes) {
  fs.writeFileSync(path.join(out, `${s.scene_id}.svg`),
    renderSceneSvg(s, (s.t0 + s.t1) / 2));
}

const passed = checks.filter((c) => c.ok).length;
const report = { suite: "scene-as-event proof", fixture: "E21 petrodollar loop",
  passed, total: checks.length, frames, min_gap_px: Math.round(minGap), checks };
fs.writeFileSync(path.join(out, "proof.json"), JSON.stringify(report, null, 2));
for (const c of checks) console.log(`${c.ok ? "PASS" : "FAIL"}  ${c.id}`);
console.log(`\n${passed}/${checks.length} checks, ${frames} sampled frames, min foreground gap ${Math.round(minGap)}px`);
process.exit(passed === checks.length ? 0 : 1);
