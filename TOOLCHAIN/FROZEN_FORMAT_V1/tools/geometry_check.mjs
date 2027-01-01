#!/usr/bin/env node
// FROZEN FORMAT — geometry before pixels (stability build,
// 2026-11-24; shora #4 item 4).
//
// Runs the SAME layout engine the templates render with
// (src/layout.mjs, via the manifest builder's path) and asserts
// the RESOLVED geometry, without rendering a single frame:
//
//   * every element's bbox sits inside the frame;
//   * TEXT FITS: every single-line text/credit element's
//     recorded width covers the deterministic measured width of
//     its text at its recorded size (multi-line elements are
//     fitText's own construction at layout time; the single-line
//     assertion is the one a resolved record can prove);
//   * THE CROP CONTAINS THE FOCAL: for every cover-cropped
//     photo/map element carrying a focal point, the focal's
//     screen position under the cover crop + the recorded
//     camera stays inside the frame at BOTH ends of the move
//     (the analytic model tools/validate_shotlist.py uses for
//     face boxes, applied to the focal point itself — a focal
//     the camera pushes out of frame is a headless portrait
//     the data declared safe);
//   * THE BAND LANDS IN FRAME: for a banded DocPage, the band's
//     end-state rect under the recorded zoom sits inside the
//     frame's safe margins (the F1 property, proven from the
//     record instead of from pixels).
//   * THE PATH'S REAL BBOX (post-E8 fix build, R6-F10 geometry
//     half): the layout record carries a path element's bbox as
//     the FULL FRAME regardless of its points, so the generic
//     in-frame assertion above can never see a route drawn off
//     the map. For a path element the real bbox is resolved from
//     its recorded points (map space, mapped through the map
//     element's bbox) and must sit inside the frame extended by
//     the contract-declared margin (contracts.json MapShot
//     path_points_margin, in frame fractions).
//
// A layout throw is a geometry failure (exit 1): the layout
// engine IS the first geometry check. Image dimensions come
// from --assets-dir (JPEG/PNG headers read directly); a shot
// whose asset size is unknown skips only the focal assertion
// for that shot, with the skip printed — the validator's
// focal/face audits remain the data-layer gate.
//
// Usage: node tools/geometry_check.mjs <shotlist.json>
//        [--assets-dir DIR] [width] [height] [fps]
// Exit 0 when every assertion holds; 1 with every failure listed.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const { layoutShotList, measureText } = await import(join(here, '..', 'src', 'layout.mjs'));
const { LIMITS } = await import(join(here, '..', 'src', 'limits.mjs'));
const { CONTRACTS } = await import(join(here, '..', 'src', 'contracts.mjs'));
const PATH_MARGIN = ((CONTRACTS.templates || {}).MapShot || {}).path_points_margin ?? 0;
const { FONT_METRICS } = await import(join(here, '..', 'src', 'font-metrics.mjs'));

const args = process.argv.slice(2);
const assetsDir = args.includes('--assets-dir')
  ? args[args.indexOf('--assets-dir') + 1] : null;
const positional = args.filter((a, i) => a !== '--assets-dir' && args[i - 1] !== '--assets-dir');
const [shotlistPath, w = '1920', h = '1080', fps = '30'] = positional;
const shotlist = JSON.parse(readFileSync(shotlistPath, 'utf8'));
const env = { width: Number(w), height: Number(h), fps: Number(fps) };
const W = env.width;
const H = env.height;
const G = LIMITS.global;
const failures = [];
const skips = [];

function imageSize(path) {
  let buf;
  try {
    buf = readFileSync(path);
  } catch {
    return null;
  }
  if (buf.length > 24 && buf[0] === 0x89 && buf[1] === 0x50) {
    return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
  }
  if (buf.length > 4 && buf[0] === 0xff && buf[1] === 0xd8) {
    let i = 2;
    while (i + 9 < buf.length) {
      if (buf[i] !== 0xff) { i += 1; continue; }
      const marker = buf[i + 1];
      if (marker === 0xc0 || marker === 0xc2) {
        return [buf.readUInt16BE(i + 7), buf.readUInt16BE(i + 5)];
      }
      if (marker === 0xd8 || marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) {
        i += 2;
      } else {
        i += 2 + buf.readUInt16BE(i + 2);
      }
    }
  }
  return null;
}

let laid;
try {
  laid = layoutShotList(shotlist, env);
} catch (e) {
  console.error(`GEOMETRY FAIL: layout threw: ${e.message}`);
  process.exit(1);
}

const shotById = new Map(shotlist.shots.map((s) => [s.shot_id, s]));

for (const shot of laid) {
  const src = shotById.get(shot.shot_id) || {};
  for (const el of shot.elements) {
    const b = el.bbox;
    if (b.x < -0.6 || b.y < -0.6 || b.x + b.w > W + 0.6 || b.y + b.h > H + 0.6) {
      failures.push(`${el.id}: bbox escapes the frame ${JSON.stringify(b)}`);
    }
    if ((el.kind === 'text' || el.kind === 'credit') && el.text && el.fontKey && el.fontSize) {
      const lh = (FONT_METRICS[el.fontKey] || {}).line_height || 1.2;
      const lines = Math.max(1, Math.round(b.h / (el.fontSize * lh)));
      if (lines === 1) {
        const measured = measureText(el.text, el.fontKey, el.fontSize, el.letterSpacing || 0);
        if (measured > b.w + 1.5) {
          failures.push(`${el.id}: text "${el.text}" measures ${measured.toFixed(1)}px at ${el.fontSize}px but its resolved box is ${b.w.toFixed(1)}px wide — the fit the layout record claims is not the fit the text needs (geometry check, stability build)`);
        }
      }
    }
    if ((el.kind === 'photo' || el.kind === 'map') && el.focal && el.camera) {
      const file = src.asset && src.asset.file;
      const dims = assetsDir && file ? imageSize(join(assetsDir, file)) : null;
      if (!dims) {
        skips.push(`${el.id}: focal containment not checked (asset size unknown — pass --assets-dir)`);
        continue;
      }
      const [iw, ih] = dims;
      const frameA = W / H;
      const imgA = iw / ih;
      let wfrac; let hfrac;
      if (imgA > frameA) { wfrac = frameA / imgA; hfrac = 1.0; } else { wfrac = 1.0; hfrac = imgA / frameA; }
      const x0 = el.focal.x * (1 - wfrac);
      const y0 = el.focal.y * (1 - hfrac);
      const ends = [
        [el.camera.scaleFrom, el.camera.txFrom, el.camera.tyFrom ?? 0],
        [el.camera.scaleTo, el.camera.txTo, el.camera.tyTo ?? 0],
      ];
      for (const [scale, tx, ty] of ends) {
        const u = 0.5 + scale * ((el.focal.x - x0) / wfrac - 0.5) + tx / 100.0;
        const vv = 0.5 + scale * ((el.focal.y - y0) / hfrac - 0.5) + ty / 100.0;
        if (!(u >= 0 && u <= 1 && vv >= 0 && vv <= 1)) {
          failures.push(`${el.id}: the recorded focal (${el.focal.x}, ${el.focal.y}) leaves the frame under the cover crop + camera (lands at ${u.toFixed(2)}, ${vv.toFixed(2)} at scale ${scale}) — the crop does not contain the focal point (geometry check, stability build; the E7_29 class)`);
          break;
        }
      }
    }
  }
  // Plate-on-plate overlap + phone font floor (red-team 2026-12-13):
  // sibling plates must not overlap; stage panels contain children.
  const plates = shot.elements.filter((e) => e.kind === 'plate'
    && !e.heroPanel && !/:(diagram-panel|chart-plate|compare-plate)$/.test(e.id));
  for (let i = 0; i < plates.length; i++) {
    for (let j = i + 1; j < plates.length; j++) {
      const a = plates[i], b = plates[j];
      if (a.parent === b.id || b.parent === a.id) continue;
      const tO = Math.min(a.frames.to, b.frames.to) > Math.max(a.frames.from, b.frames.from);
      const dx = Math.min(a.bbox.x + a.bbox.w, b.bbox.x + b.bbox.w) - Math.max(a.bbox.x, b.bbox.x);
      const dy = Math.min(a.bbox.y + a.bbox.h, b.bbox.y + b.bbox.h) - Math.max(a.bbox.y, b.bbox.y);
      if (tO && dx > 0.5 && dy > 0.5) {
        failures.push(`${a.id} overlaps ${b.id} by ${dx.toFixed(1)}x${dy.toFixed(1)}px (plate-on-plate, red-team 2026-12-13)`);
      }
    }
  }
  for (const el of shot.elements) {
    if ((el.kind === 'text' || el.kind === 'credit') && el.fontSize
        && el.fontSize < 24 * (W / 1920) - 0.01) {
      failures.push(`${el.id}: fontSize ${el.fontSize}px below 24px@1080 phone floor (red-team 2026-12-13)`);
    }
  }
  // Path element: resolve the REAL bbox from its points. The
  // recorded bbox is the full frame by construction (layout.mjs
  // MapShot), so it is not evidence about the route; the points
  // are map-space fractions mapped through the map element's
  // bbox (the full frame when no map element is recorded).
  const pathEl = shot.elements.find((e) => e.kind === 'path');
  if (pathEl && Array.isArray(pathEl.points) && pathEl.points.length) {
    const mapEl = shot.elements.find((e) => e.kind === 'map');
    const mb = mapEl ? mapEl.bbox : pathEl.bbox;
    const xs = pathEl.points.map((p) => p[0]);
    const ys = pathEl.points.map((p) => p[1]);
    const real = {
      x: mb.x + Math.min(...xs) * mb.w,
      y: mb.y + Math.min(...ys) * mb.h,
      w: (Math.max(...xs) - Math.min(...xs)) * mb.w,
      h: (Math.max(...ys) - Math.min(...ys)) * mb.h,
    };
    const mx = PATH_MARGIN * W;
    const my = PATH_MARGIN * H;
    if (real.x < -mx - 0.6 || real.y < -my - 0.6
        || real.x + real.w > W + mx + 0.6 || real.y + real.h > H + my + 0.6) {
      failures.push(`${pathEl.id}: the path's real bbox resolved from its points ${JSON.stringify(real)} leaves the frame (points span x [${Math.min(...xs)}, ${Math.max(...xs)}], y [${Math.min(...ys)}, ${Math.max(...ys)}] in map space; the recorded full-frame bbox is not the route's geometry) — points must lie in the unit square extended by the contract-declared margin ${PATH_MARGIN} (geometry check, post-E8 fix build; R6-F10)`);
    }
  }
  // Banded DocPage: the band's end-state rect under the recorded
  // zoom must sit inside the safe margins.
  const doc = shot.elements.find((e) => e.kind === 'doc');
  const band = shot.elements.find((e) => e.kind === 'band');
  if (doc && band && doc.zoom) {
    const z = doc.zoom;
    const fx = doc.bbox.x + doc.bbox.w / 2;
    const fy = doc.bbox.y + doc.bbox.h / 2;
    const ex0 = z.cx + z.z * (band.bbox.x - fx);
    const ex1 = z.cx + z.z * (band.bbox.x + band.bbox.w - fx);
    const ey0 = z.cy + z.z * (band.bbox.y - fy);
    const ey1 = z.cy + z.z * (band.bbox.y + band.bbox.h - fy);
    const mx = G.safe_margin_x_frac * W;
    const mt = G.safe_margin_top_frac * H;
    const mb = G.safe_margin_bottom_frac * H;
    if (!(ex0 >= mx - 2 && ex1 <= W - mx + 2 && ey0 >= mt - 2 && ey1 <= H - mb + 2)) {
      failures.push(`${shot.shot_id}: the highlight band's landed rect (${ex0.toFixed(0)}, ${ey0.toFixed(0)})-(${ex1.toFixed(0)}, ${ey1.toFixed(0)}) escapes the safe frame at zoom ${z.z} — the band does not land inside the frame (geometry check, stability build)`);
    }
  }
}

// SOURCE-CREDIT CORNER (broadcast standard, owner 2026-12-31; from
// CREDIT_CORNER_FROM_EPISODE, the next unrendered episode): every
// source credit sits in ONE fixed lower corner of the format's safe
// frame (limits.json global.safe_margin_* — the title-safe frame every
// layout seats text in): its left edge on the safe-frame left, its
// bottom on the credit baseline (global.credit_bottom_frac). It stays
// clear of channel branding (EndCard / brand / logo / channel
// elements, with a BRAND_GAP_PX gap) and never touches diagram or
// chart geometry (chart plots, bars, diagram nodes/edges, icons, map
// paths by their real bbox, highlight bands, and every other text).
const CREDIT_CORNER_FROM_EPISODE = 10;
const BRAND_GAP_PX = 16;
const episodeNum = (() => {
  const m = /^e(\d+)\b/.exec(String(shotlist.episode || '').trim().toLowerCase());
  return m ? Number(m[1]) : null;
})();
const CREDIT_GEOMETRY_KINDS = new Set(['chart', 'chart-bar', 'compare-bar', 'diagram-node', 'diagram-edge',
  'diagram-lift', 'icon', 'band', 'path', 'text', 'chip', 'count']);
const isBrand = (e) => /brand|logo|channel|endcard/i.test(`${e.id} ${e.role || ''} ${e.kind}`);
if (episodeNum !== null && episodeNum >= CREDIT_CORNER_FROM_EPISODE) {
  const s = W / 1920;
  const safeX = G.safe_margin_x_frac * W;
  const safeTop = G.safe_margin_top_frac * H;
  const safeBottom = H - G.safe_margin_bottom_frac * H;
  const baseline = H - G.credit_bottom_frac * H;
  const overlap = (a, b, pad = 0) => Math.min(a.x + a.w, b.x + b.w) + pad > Math.max(a.x, b.x) + 0.5
    && Math.min(a.y + a.h, b.y + b.h) + pad > Math.max(a.y, b.y) + 0.5;
  for (const shot of laid) {
    const credits = shot.elements.filter((e) => e.kind === 'credit');
    if (!credits.length) continue;
    const src = shotById.get(shot.shot_id) || {};
    if (src.template === 'EndCard') {
      failures.push(`${shot.shot_id}: source credit on the EndCard — the branding frame carries no source credit (credit corner, broadcast standard 2026-12-31)`);
    }
    for (const cr of credits) {
      const c = cr.bbox;
      if (c.x < safeX - 1 || c.y < safeTop - 1 || c.x + c.w > W - safeX + 1 || c.y + c.h > safeBottom + 1) {
        failures.push(`${cr.id}: source credit ${JSON.stringify(c)} leaves the title-safe frame (credit corner, broadcast standard 2026-12-31)`);
      }
      if (Math.abs(c.x - safeX) > 1 || Math.abs(c.y + c.h - baseline) > 1) {
        failures.push(`${cr.id}: source credit ${JSON.stringify(c)} is not in the fixed lower-left title-safe corner (x ${safeX.toFixed(1)}, bottom ${baseline.toFixed(1)}) — one corner for every credit (credit corner, broadcast standard 2026-12-31)`);
      }
      for (const e of shot.elements) {
        if (e === cr) continue;
        const live = Math.min(e.frames.to, cr.frames.to) > Math.max(e.frames.from, cr.frames.from);
        if (!live) continue;
        if (isBrand(e) && overlap(c, e.bbox, BRAND_GAP_PX * s)) {
          failures.push(`${cr.id}: source credit sits within ${BRAND_GAP_PX}px of channel branding ${e.id} — keep the credit separate from branding (credit corner, broadcast standard 2026-12-31)`);
          continue;
        }
        if (!CREDIT_GEOMETRY_KINDS.has(e.kind)) continue;
        let b = e.bbox;
        if (e.kind === 'path' && Array.isArray(e.points) && e.points.length) {
          const mapEl = shot.elements.find((x) => x.kind === 'map');
          const mb = mapEl ? mapEl.bbox : e.bbox;
          const xs = e.points.map((p) => p[0]);
          const ys = e.points.map((p) => p[1]);
          b = { x: mb.x + Math.min(...xs) * mb.w, y: mb.y + Math.min(...ys) * mb.h,
            w: (Math.max(...xs) - Math.min(...xs)) * mb.w, h: (Math.max(...ys) - Math.min(...ys)) * mb.h };
        }
        if (overlap(c, b)) {
          failures.push(`${cr.id}: source credit collides with ${e.kind} ${e.id} — the credit never touches diagram or chart geometry (credit corner, broadcast standard 2026-12-31)`);
        }
      }
    }
  }
}

for (const s of skips) console.log(`skip: ${s}`);
if (failures.length) {
  console.error(`GEOMETRY FAIL (${failures.length}):`);
  for (const f of failures) console.error(`  - ${f}`);
  process.exit(1);
}
console.log(`geometry OK: ${laid.length} shots, every resolved box in frame, single-line text fits its box, focals contained, bands land in the safe frame, path real bboxes (from points) in frame`);
