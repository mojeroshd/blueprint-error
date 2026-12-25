// Frozen Format v1 — baked critically-damped spring camera.
// Pattern: Barty-Bart/motion-graphics "explainer-engaging" (steered into this
// build 2026-11-21): camera motion follows a critically damped spring step
// response (omega ~= 6), with the motion history BAKED at fine steps
// (240 steps/second) so every frame is a table lookup — deterministic,
// no per-frame integration, no state. The camera moves BACKGROUND layers
// only (photo / map); text layers are never transformed (the E1 shaking-card
// failure class is excluded by construction).
export const SPRING_OMEGA = 6;
export const BAKE_HZ = 240;

const rawSpring = (u) => {
  const w = SPRING_OMEGA;
  return 1 - (1 + w * u) * Math.exp(-w * u);
};
const RAW_END = rawSpring(1);

// Normalized step response: 0 at u=0, exactly 1 at u=1, zero start velocity,
// near-zero end velocity (critically damped character).
export function springProgress(u) {
  const c = Math.min(1, Math.max(0, u));
  return rawSpring(c) / RAW_END;
}

// Bake the motion history for a shot of durationS seconds at BAKE_HZ.
// Returns a Float64Array of progress values, one per bake step.
export function springTable(durationS) {
  const steps = Math.max(2, Math.round(durationS * BAKE_HZ) + 1);
  const table = new Float64Array(steps);
  for (let i = 0; i < steps; i++) {
    table[i] = springProgress(i / (steps - 1));
  }
  return table;
}

// BACKDROP DRIFT CURVE (Blueprint Error, 2026-12-24). The pure
// spring above reaches ~98% of its travel by u ~= 0.78, so a photo or
// map backdrop running it over the WHOLE shot sat visibly still for
// the last 2-3 s before the cut. Backdrops now run a 50/50 blend of
// the spring and a linear ramp: the start keeps the spring's ease-in
// (half the velocity of a linear start), and the photo keeps moving
// at >= half the linear rate right up to the cut. Endpoints are
// unchanged (0 at u=0, exactly 1 at u=1), and the blend of two
// monotone progresses in [0, 1] is monotone in [0, 1], so every
// end-state record (scaleFrom/To, tx/ty) and the |t| <= 50*(s-1)
// no-black-edge bound hold exactly as before. DocPage land-and-hold
// zooms, band draw-ons and the map route keep the PURE spring.
// Mirrored in tools/face_overlap.py backdrop_progress (photo chain)
// and tools/check_render.py section I (map registration).
export const BACKDROP_SPRING_WEIGHT = 0.5;

export function backdropProgress(u) {
  const c = Math.min(1, Math.max(0, u));
  return BACKDROP_SPRING_WEIGHT * springProgress(c) + (1 - BACKDROP_SPRING_WEIGHT) * c;
}

// Bake the backdrop drift for a shot of durationS seconds at BAKE_HZ
// (same step grid as springTable; look up with springAt).
export function backdropTable(durationS) {
  const steps = Math.max(2, Math.round(durationS * BAKE_HZ) + 1);
  const table = new Float64Array(steps);
  for (let i = 0; i < steps; i++) {
    table[i] = backdropProgress(i / (steps - 1));
  }
  return table;
}

// Progress at local time tS (seconds) from a baked table.
export function springAt(table, tS, durationS) {
  if (!table || table.length < 2 || durationS <= 0) return 1;
  const idx = Math.min(
    table.length - 1,
    Math.max(0, Math.round((tS / durationS) * (table.length - 1))),
  );
  return table[idx];
}

export function lerp(a, b, p) {
  return a + (b - a) * p;
}

// DEFAULT BACKDROP CAMERA ROTATION (Blueprint Error, 2026-12-24).
// The historical default was a two-way seed parity: zoom in or zoom
// out with a ±1.2% horizontal drift and ty 0, so every un-directed
// photo read as the same push. A shot with no props.camera now takes
// one of eight cinematic moves, rotated by the shot-id char sum (so
// neighbouring shots differ): slow pans left / right / up / down
// (each with the 0.11 scale travel the photo-motion floor requires),
// push-in and pull-out with a directional drift, and a diagonal
// zoom+pan. ONE table: layout.mjs cameraFor records the move on the
// element, the renderer's fallback reads the same table, and
// tools/validate_shotlist.py mirrors it for the face-framing check.
//
// NO BLACK EDGES, by construction: the backdrop is a cover-filled
// frame box under translate(tx%, ty%) scale(s) about its centre, so
// its edge stays outside the frame iff |t| <= 50 * (s - 1) on each
// axis. Scale and offset both move along the same progress p, so |t|
// (convex) stays under the bound (linear) everywhere iff it does at
// both ends; every preset keeps a 20% margin (CAMERA_EDGE_MARGIN)
// and the module asserts it at load. Every preset also clears the
// photo-motion floor (scale travel >= 0.10, path >= 0.14).
// HEADROOM: vertical moves keep ty >= 0 at both ends (the image only
// ever travels DOWN from centre, revealing more of its top), so a
// face near the top of a portrait is never pushed past the top edge
// further than the historical ty-0 default — the eye-framing gate
// (E20_90 class) judges these paths unchanged.
export const CAMERA_EDGE_MARGIN = 0.8;
export const DEFAULT_CAMERA_PRESETS = Object.freeze([
  { name: 'push-in-drift-right', scaleFrom: 1.06, scaleTo: 1.20, txFrom: -2.0, txTo: 6.0, tyFrom: 0, tyTo: 0 },
  { name: 'slow-pan-left', scaleFrom: 1.13, scaleTo: 1.24, txFrom: 4.5, txTo: -6.0, tyFrom: 0, tyTo: 0 },
  { name: 'pull-out-tilt-down', scaleFrom: 1.22, scaleTo: 1.08, txFrom: 0, txTo: 0, tyFrom: 6.0, tyTo: 0 },
  { name: 'slow-pan-right', scaleFrom: 1.24, scaleTo: 1.13, txFrom: -6.0, txTo: 4.5, tyFrom: 0, tyTo: 0 },
  { name: 'push-in-tilt-up', scaleFrom: 1.06, scaleTo: 1.20, txFrom: 0, txTo: 0, tyFrom: 0, tyTo: 6.0 },
  { name: 'slow-pan-up', scaleFrom: 1.13, scaleTo: 1.24, txFrom: 0, txTo: 0, tyFrom: 0, tyTo: 7.0 },
  { name: 'push-in-diagonal', scaleFrom: 1.06, scaleTo: 1.20, txFrom: 2.0, txTo: -5.0, tyFrom: 0, tyTo: 4.0 },
  { name: 'pull-out-pan-left', scaleFrom: 1.20, scaleTo: 1.06, txFrom: 6.0, txTo: -2.0, tyFrom: 0, tyTo: 0 },
]);

export function cameraEdgeSafe(cam, margin = CAMERA_EDGE_MARGIN) {
  const ends = [
    [cam.scaleFrom, cam.txFrom ?? 0, cam.tyFrom ?? 0],
    [cam.scaleTo, cam.txTo ?? 0, cam.tyTo ?? 0],
  ];
  return ends.every(([s, tx, ty]) => {
    const bound = 50 * (s - 1) * margin;
    return Math.abs(tx) <= bound + 1e-9 && Math.abs(ty) <= bound + 1e-9;
  });
}

for (const p of DEFAULT_CAMERA_PRESETS) {
  const travel = Math.abs(p.scaleTo - p.scaleFrom);
  const path = travel + Math.abs(p.txTo - p.txFrom) / 100 + Math.abs(p.tyTo - p.tyFrom) / 100;
  if (!cameraEdgeSafe(p) || travel < 0.10 || path < 0.14 || p.tyFrom < 0 || p.tyTo < 0) {
    throw new Error(`camera preset ${p.name} violates the edge bound or the photo-motion floor`);
  }
}

export function shotSeed(shotId) {
  return [...String(shotId)].reduce((a, ch) => a + ch.charCodeAt(0), 0);
}

// The default move for a shot with no props.camera.
export function defaultCamera(shotId) {
  const p = DEFAULT_CAMERA_PRESETS[shotSeed(shotId) % DEFAULT_CAMERA_PRESETS.length];
  return { scaleFrom: p.scaleFrom, scaleTo: p.scaleTo, txFrom: p.txFrom, txTo: p.txTo, tyFrom: p.tyFrom, tyTo: p.tyTo };
}
