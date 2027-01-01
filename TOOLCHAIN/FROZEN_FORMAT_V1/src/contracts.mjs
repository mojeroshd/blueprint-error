// GENERATED from contracts.json by tools/sync_library.py — do not edit by hand.
export const CONTRACTS = {
 "comment": "FROZEN FORMAT \u2014 template contracts (stability build, 2026-11-24; shora #4, docs/DECISIONS.md 2026-11-24). Each template's TESTED INPUT ENVELOPE: the data shapes the edge grid (tools/edge_grid.mjs) exercises and the validator (tools/validate_shotlist.py) enforces. Text-length, count and font envelopes live in src/limits.json (limits.templates.<Template>) and are NOT duplicated here; this file declares what limits.json does not carry: required shot fields, required props, and the asset envelope (required / aspect range / focal). A template with no contract here is outside the format: the validator rejects its shots. Widening an envelope is a format change: extend the edge grid FIRST, then edit this file, bump the library version, and record it in docs/FROZEN_FORMAT_V1.md.",
 "shot_required_fields": [
  "shot_id",
  "template",
  "start",
  "end",
  "duration_s",
  "narration"
 ],
 "templates": {
  "AnimatedLineChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "band_none_declaration": "declaration, not a visual prop (v2.12 re-landing, 2026-12-03, friction 258): a document-class backing (pool content_class 'document') shown under the chart must declare props.band_none with the reason, per the F4 document-content policy \u2014 the strict grammar admits the key and the layout ignores it. Before this admission the grammar rejected the very key F4 requires, so no shotlist could satisfy both checks for a document-backed chart; the G-AnimatedLineChart-Doc golden exercises the pair together.",
   "required_props": [
    "source",
    "chart"
   ]
  },
  "AreaCompare": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "BarChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "DocPage": {
   "asset": {
    "aspect_max": 3.0,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": true
   },
   "camera_move": "optional props.camera_move \u2014 the DocPage camera move, one of push-in | pull-out | pan-h | pan-v | pan-zoom; absent = push-in, and legacy shotlists render identically. The layout emits BOTH the doc element's legacy zoom (the push-in final framing, exactly as before) AND a cam record {move, from {z, cx, cy}, to {z, cx, cy}, land_s}; the renderer follows cam when present. Every move runs the land-and-hold window (min(docpage_max_zoom_window_s, duration \u2212 reading hold), throwing below docpage_min_zoom_window_s) and is motivated by the highlight path: the first spoken line's region sits inside the from-framing at readable size (the band-fit test at the from state) and the to-framing contains the band's last-lines region and holds it for its reading time. Move semantics: push-in = the legacy move (base view z=1 about the view centre \u2192 the recorded zoom, z in [docpage_min_end_zoom, docpage_max_end_zoom] with the band-fit step-down rules); pull-out = framed on props.focus else the band's first-lines region at z in [1.5, 2.0] (band-fit applied to the start framing) \u2192 the full readable view z=1, whose base box must itself satisfy the end floors (docpage_min_end_width_frac / docpage_min_end_height_frac); pan-h / pan-v = constant z (the band-fit zoom for the band, computed as the push-in target zoom) travelling first-lines end \u2192 last-lines end along one axis, centre travel \u2265 gates.docpage_pan_min_travel_frac of the frame dimension and the band larger than the framed window on the pan axis, else unrepresentable; pan-zoom = centre moves first-region \u2192 last-region AND z changes by \u2265 0.25, each z within [docpage_band_fit_min_zoom, docpage_max_end_zoom] and band-fit at both ends. Assignment guidance for the scene builder: a tall page \u2192 pan-v; a wide or multi-column page \u2192 pan-h; one key region \u2192 push-in; a dense full page \u2192 pull-out; a spoken path that travels AND closes in \u2192 pan-zoom. No two adjacent DocPage shots share a move type (validator-enforced; owner amendment 2026-11-24 to the 2026-11-21 push-in-only rule).",
   "highlight_binding": "text-span: props.passage names the spoken lines (indices into the asset's whole-page measured line inventory) and props.band_derived records the band derived from those lines' measured ink by tools/measure_text_block.py (ink + fixed margin, capped at the neighbour midpoint); the validator re-derives it from the bound page and refuses any mismatch \u2014 props.band and props.bandWindow are deleted (v2.11, Class I). A band-less DocPage declares props.band_none with the reason instead (validator-enforced since v1.9).",
   "required_props": [
    "docAspect"
   ]
  },
  "EndCard": {
   "asset": {
    "focal_required": false,
    "required": false
   },
   "required_props": [
    "card"
   ]
  },
  "KineticStatement": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": false
   },
   "required_props": [
    "statement"
   ]
  },
  "LineChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "DualLineChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "DualLineChart2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "MapShot": {
   "asset": {
    "aspect_max": 3.0,
    "aspect_min": 0.5,
    "focal_required": false,
    "required": true
   },
   "required_props": [],
   "path_points_margin": 0.0,
   "path_note": "props.path.points are map-space coordinates in the unit square; the validator rejects any point outside the square extended by path_points_margin, and geometry_check resolves the path element's real bbox from its points against the same bound (post-E8 fix build, R6-F10; survey 2026-11-24: every stored episode point - E1 B8_C2, E7_13/E7_18, E8_03/E8_52, golden G-MapShot - lies inside [0.03,0.938]x[0.175,0.955], so the margin is 0: no stored data needs headroom)"
  },
  "MoneyFlow": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "flow"
   ]
  },
  "MoneyFlow2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "flow"
   ]
  },
  "NumberCard": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": false
   },
   "required_props": [],
   "required_props_any": [
    [
     "value",
     "compare"
    ]
   ]
  },
  "NumberCard2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": false
   },
   "required_props": [],
   "required_props_any": [
    [
     "value",
     "compare"
    ]
   ]
  },
  "PhotoCard": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": true
   },
   "required_props": [
    "card"
   ]
  },
  "PhotoFull": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": true
   },
   "required_props": []
  },
  "QuoteCard": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": true,
    "required": false
   },
   "required_props": [
    "quote"
   ]
  },
  "ShareDonut": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "ShareDonut2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "SlopeChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "SlopeChart2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "TimeBreakdown": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "TimeBreakdown2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "TimelineChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "TimelineChart2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "UnitGrid": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "UnitGrid2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "WaterfallChart2": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "WaterfallChart": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the chart panel, not the photo subject; focal is required only where the photo is the subject (the E7_29 class)"
   },
   "required_props": [
    "source",
    "chart"
   ]
  },
  "HeroObject": {
   "asset": {
    "aspect_max": 3.4,
    "aspect_min": 0.35,
    "focal_required": false,
    "required": false,
    "focal_note": "the asset is a dimmed backdrop under the hero-object panel, not the photo subject"
   },
   "band_none_declaration": "declaration, not a visual prop (as AnimatedLineChart): a document-class backing declares props.band_none; the strict grammar admits the key and the layout ignores it.",
   "kinds": "props.chart.kind: cross_section (2.5D member: profile i_beam|box|slab|eyebar; 2..4 stages in canonical order load -> stress -> crack -> failure; crack_at in [0.2, 0.8]) | ledger (Living Ledger: 2..4 accounts, 1..5 entries {at, from, to, label, value, valueText, claim}). Beats are shot-local seconds inside props.chart.reveal; every on-screen figure carries value + valueText + claim.",
   "required_props": [
    "source",
    "chart"
   ]
  },
  "DossierCastGrid": {
   "asset": {
    "required": false,
    "focal_required": false,
    "note": "no shot asset: the template paints its own backdrop; archival portraits ride in props.members[].photoSrc (pool file names under img/), each optional \u2014 omitted or failing to load, the card paints a deterministic monogram"
   },
   "kinds": "props.layout grid | sequential; 2..5 members {name, role, keyFact, photoSrc?, status? {label, tone crimson|gold|neutral|cream}}; spotlight cues [{fromFrame, index|null}] strictly increasing, integer frames at 30 fps inside the shot (or a static activeIndex). Strict grammar.",
   "required_props": [
    "title",
    "members",
    "source"
   ]
  },
  "PrimaryArtifactCard": {
   "asset": {
    "required": false,
    "focal_required": false,
    "note": "no shot asset: the card is typeset from props; a tweet avatar (props.avatarSrc, pool file name) is optional and falls back to initials"
   },
   "kinds": "props.variant tweet | email | headline | court_filing; props.text is the artifact's exact words; props.highlightPhrase must occur in the text (exact substring, case-insensitive fallback; highlightOccurrence picks a repeat) \u2014 never guessed; highlightStartFrame/highlightDurationFrames integer frames at 30 fps inside the shot. Strict grammar.",
   "required_props": [
    "variant",
    "text",
    "source"
   ]
  },
  "FlowNetworkDiagram": {
   "asset": {
    "required": false,
    "focal_required": false,
    "note": "no shot asset: the diagram paints its own backdrop, nodes (stroke icons drawn in code) and edges; the attribution line renders from props.source"
   },
   "kinds": "props.nodes 3..6 {id (unique), label, role?, icon? person|people|bank|building|server|document|coins|chart|shield|hardhat|wrench|clipboard|exchange, tone? neutral|gold|teal|crimson, x?, y? (0..1, layout manual)}; props.edges 1..8 {from, to (node ids, from != to), label?, value?, broken?, warning? (broken edges only), curve? -1.5..1.5, tone?}; layout auto | manual; startFrame/stepFrames/drawFrames integer frames at 30 fps, the last edge drawn inside the shot; edgeStarts? (one integer frame per edge, strictly increasing \u2014 beat-timed VO cues; overrides startFrame + k * stepFrames); spotlight cues [{fromFrame, nodeId|null}] strictly increasing; revealNodes progressive | all. Labels, pills and warning callouts never overlap (fail closed). Strict grammar.",
   "required_props": [
    "nodes",
    "edges",
    "source"
   ]
  },
  "MapLocationZoom": {
   "asset": {
    "required": false,
    "focal_required": false,
    "note": "no shot asset: coastlines and borders are embedded vector data (Natural Earth 1:110m, public domain) inside the component; no tiles, no network, no npm geography package"
   },
   "kinds": "props.stops 1..3 {name, lon -180..180, lat -84..84, zoom? (0, 2000], date?, caption?, holdFrames?, pinTone? gold|teal|crimson}; introFrames/travelFrames/holdFrames integer frames at 30 fps, the last hold inside the shot; arriveFrames? (one integer frame per stop \u2014 beat-timed VO cues; each flight starts travelFrames earlier, the first at >= 0, every stop held >= 18 frames); overlays [{kind road|river|border|area, points [[lon, lat]...] >= 2, label?}] (labels paint on the final hold only); showRoutes?, showBorders?. The canonical locator / zoom map of the storytelling family (MapShot stays registered for sealed episodes). Strict grammar.",
   "required_props": [
    "stops",
    "source"
   ]
  },
  "CodeSpecTerminal": {
   "asset": {
    "required": false,
    "focal_required": false,
    "note": "no shot asset: the window is typeset from props.code (a real, cited code / spec / standard excerpt or terminal log, RULES S06) in the bundled IBM Plex Mono 400 (local OFL face, CodeSpecTerminal only) at the 36 px floor"
   },
   "kinds": "props.windowTitle (the file / document), language rust|python|typescript|c|json|sql|yaml|spec|shell|plain, variant editor|terminal|spec, code (verbatim excerpt, <= 40 lines, each line fits the code column at 36 px \u2014 never clipped), firstLineNumber?, highlights [{line (displayed number), fromFrame, toFrame?, match? (exact substring of that line \u2014 never guessed), tone? gold|teal|crimson, annotation? {label?, title, body?}}] strictly increasing fromFrame; reveal all | lines; startFrame/lineRevealFrames integer frames at 30 fps; maxVisibleLines 4..18 (default: what fits). Strict grammar.",
   "required_props": [
    "windowTitle",
    "language",
    "code",
    "source"
   ]
  }
 },
 "version": "2.4"
};
