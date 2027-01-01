// GENERATED from limits.json by tools/sync_library.py — do not edit by hand.
export const LIMITS = {
 "comment": "FROZEN FORMAT v1 hard limits. Single source of truth: src/layout.mjs enforces them at render time (throws), tools/validate_shotlist.py enforces them before render. Changing a limit is a format change: bump version, regenerate goldens, record in docs/FROZEN_FORMAT_V1.md.",
 "global": {
  "credit_bottom_frac": 0.059259,
  "credit_font_px_at_1080": 30,
  "hold_words_per_second": 2.5,
  "min_hold_s": 1.2,
  "safe_margin_bottom_frac": 0.059259,
  "safe_margin_top_frac": 0.059259,
  "safe_margin_x_frac": 0.033333,
  "width_safety_factor": 1.05,
  "essential_text_min_px_at_1080": 36,
  "credit_text_min_px_at_1080": 30,
  "safe_margin_px_at_1080": 64,
  "first_painted_max_s": 0.6,
  "settled_hold_min_s": 1.2,
  "first_connector_max_s": 1.2
 },
 "mech": {
  "chart_label_plate_margin_px_at_1080": 40,
  "distinguish_min_px": 4,
  "draw_cap_s": 2.5,
  "early_tol_s": 0.25,
  "elements_per_cue_cap": 4,
  "freeze_max_s": 3.0,
  "label_late_tol_s": 0.2,
  "min_paint_px_540": 3,
  "min_reveal_s": 0.35,
  "plate_min_occupancy": 0.6,
  "shot_lateness_budget_s": 1.0,
  "tail_max_s": 3.0,
  "waterfall_col_max_px": 260,
  "zero_marker_stub_w_px_at_1080": 14
 },
 "templates": {
  "AnimatedLineChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 10,
   "max_points": 60,
   "min_final_hold_s": 2.0,
   "min_points": 3,
   "note_max_chars": 72,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "AreaCompare": {
   "caption_font_px_at_1080": 36,
   "caption_max_chars": 70,
   "caption_min_font_px_at_1080": 36,
   "label_font_px_at_1080": 36,
   "label_max_chars": 20,
   "max_ratio": 100,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 40,
   "value_max_chars": 10
  },
  "BarChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 12,
   "max_bars": 8,
   "min_bars": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "DocPage": {
   "caption_font_px_at_1080": 36,
   "caption_max_chars": 66,
   "caption_min_font_px_at_1080": 36,
   "doc_max_height_frac": 0.9,
   "doc_max_width_frac": 0.94
  },
  "EndCard": {
   "kicker_text": "NEXT",
   "subline_font_px_at_1080": 36,
   "subline_max_chars": 64,
   "title_font_px_at_1080": 54,
   "title_max_chars": 48
  },
  "KineticStatement": {
   "font_px_at_1080": 58,
   "min_font_px_at_1080": 40,
   "statement_max_chars": 220,
   "statement_max_words": 40
  },
  "LineChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 10,
   "max_points": 12,
   "min_points": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "DualLineChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 10,
   "max_points": 12,
   "min_points": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "MapShot": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 48,
   "label_min_font_px_at_1080": 36
  },
  "MoneyFlow": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 20,
   "max_sources": 6,
   "min_sources": 2,
   "target_max_chars": 24,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "total_font_px_at_1080": 64,
   "totals_tolerance_frac": 0.005,
   "value_max_chars": 10
  },
  "NumberCard": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 60,
   "value_font_px_at_1080": 150,
   "value_max_chars": 12,
   "value_min_font_px_at_1080": 84
  },
  "PhotoCard": {
   "card_width_frac": 0.44,
   "subline_font_px_at_1080": 36,
   "subline_max_chars": 56,
   "title_font_px_at_1080": 47,
   "title_max_chars": 56,
   "title_max_lines": 2,
   "title_min_font_px_at_1080": 38
  },
  "PhotoFull": {
   "caption_font_px_at_1080": 36,
   "caption_max_chars": 60,
   "caption_max_lines": 1,
   "caption_min_font_px_at_1080": 36
  },
  "QuoteCard": {
   "attribution_font_px_at_1080": 32,
   "attribution_max_chars": 48,
   "block_width_frac": 0.62,
   "quote_font_px_at_1080": 42,
   "quote_max_chars": 180,
   "quote_min_font_px_at_1080": 36,
   "chip_width_frac": 0.12,
   "chip_aspect": 1.0,
   "chip_citation_max_chars": 60,
   "chip_citation_width_frac": 0.26,
   "excerpt_max_lines": 3,
   "excerpt_width_frac": 0.72,
   "excerpt_highlight_font_px_at_1080": 44,
   "excerpt_highlight_min_px_at_1080": 36
  },
  "ShareDonut": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 16,
   "max_segments": 6,
   "min_segments": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "total_font_px_at_1080": 54,
   "total_max_chars": 10,
   "totals_tolerance_frac": 0.005,
   "value_max_chars": 10
  },
  "SlopeChart": {
   "head_max_chars": 12,
   "label_font_px_at_1080": 36,
   "label_max_chars": 14,
   "max_lines": 6,
   "min_lines": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "TimeBreakdown": {
   "head_max_chars": 10,
   "label_font_px_at_1080": 36,
   "label_max_chars": 16,
   "max_segments": 5,
   "min_segments": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "totals_tolerance_frac": 0.005,
   "value_max_chars": 8
  },
  "TimelineChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 22,
   "max_events": 6,
   "max_milestones": 4,
   "milestone_max_chars": 24,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36
  },
  "UnitGrid": {
   "caption_font_px_at_1080": 36,
   "caption_max_chars": 70,
   "caption_min_font_px_at_1080": 36,
   "count_font_px_at_1080": 64,
   "count_max_chars": 12,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36
  },
  "WaterfallChart": {
   "label_font_px_at_1080": 36,
   "label_max_chars": 14,
   "max_steps": 6,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "totals_tolerance_frac": 0.005,
   "value_font_px_at_1080": 36,
   "value_max_chars": 10
  },
  "HeroObject": {
   "beat_ramp_s": 0.8,
   "label_font_px_at_1080": 36,
   "label_max_chars": 20,
   "max_accounts": 4,
   "max_entries": 5,
   "max_stages": 4,
   "min_accounts": 2,
   "min_entries": 1,
   "min_final_hold_s": 1.5,
   "min_last_beat_s": 0.3,
   "min_stages": 2,
   "title_font_px_at_1080": 40,
   "title_max_chars": 56,
   "title_min_font_px_at_1080": 36,
   "value_font_px_at_1080": 40,
   "value_max_chars": 10
  },
  "DossierCastGrid": {
   "min_members": 2,
   "max_members": 5,
   "min_duration_s": 4.0,
   "min_portrait_px_at_1080": 150,
   "title_max_chars": 60,
   "kicker_max_chars": 48,
   "name_max_chars": 40,
   "role_max_chars": 60,
   "fact_max_chars": 110,
   "status_max_chars": 18,
   "source_max_chars": 120
  },
  "PrimaryArtifactCard": {
   "min_duration_s": 4.0,
   "text_max_chars": 420,
   "phrase_max_chars": 160,
   "field_max_chars": 90,
   "source_max_chars": 110,
   "tweet_max_lines": 7,
   "email_max_lines": 9,
   "headline_max_lines": 3,
   "filing_max_lines": 7
  },
  "FlowNetworkDiagram": {
   "min_nodes": 3,
   "max_nodes": 6,
   "max_edges": 8,
   "min_duration_s": 4.0,
   "kicker_max_chars": 48,
   "title_max_chars": 60,
   "label_max_chars": 40,
   "role_max_chars": 40,
   "edge_label_max_chars": 28,
   "value_max_chars": 16,
   "warning_max_chars": 140,
   "source_max_chars": 120
  },
  "MapLocationZoom": {
   "min_stops": 1,
   "max_stops": 3,
   "max_zoom": 2000,
   "max_overlays": 8,
   "min_duration_s": 4.0,
   "kicker_max_chars": 48,
   "name_max_chars": 40,
   "date_max_chars": 32,
   "caption_max_chars": 110,
   "overlay_label_max_chars": 28,
   "source_max_chars": 120
  },
  "CodeSpecTerminal": {
   "max_lines": 40,
   "min_visible_lines": 3,
   "max_highlights": 6,
   "min_duration_s": 4.0,
   "kicker_max_chars": 48,
   "window_title_max_chars": 60,
   "match_max_chars": 60,
   "annotation_label_max_chars": 24,
   "annotation_title_max_chars": 48,
   "annotation_body_max_chars": 140,
   "source_max_chars": 120
  }
 },
 "version": "2.11",
 "gates": {
  "count_min_window_s": 1.2,
  "docpage_min_end_zoom": 1.5,
  "docpage_max_end_zoom": 2.0,
  "docpage_target_center_tolerance": 0.06,
  "docpage_min_view_scale": 0.85,
  "docpage_min_start_width_frac": 0.55,
  "docpage_min_start_height_frac": 0.7,
  "docpage_min_end_width_frac": 0.85,
  "docpage_min_end_height_frac": 0.85,
  "docpage_max_zoom_window_s": 2.5,
  "docpage_min_zoom_window_s": 0.8,
  "docpage_band_min_draw_s": 0.6,
  "_note": "Pilot iteration -02 (2026-11-21, owner + Gemini review of the E6 pilot samples): first_reveal = a shot with no real-image element must show its first text within this offset of its start; count_min_window = a smooth count animates over at least this window (the -01 Oakland count swept in ~0.3 s and read as flicker); blackscreen = per-shot midpoint frame gate (mean luma / stddev on 0-255) for shots whose only full-frame element is a matte or texture \u2014 the textured matte defeated blackdetect in -01 (01:15-01:18 empty), so the gate samples pixels per shot instead of scanning for pure black. Pilot iteration -03 (2026-11-21, owner + Gemini review of the -02 samples): STEPPED NumberCard values are REMOVED (counter_step_min_hold_s deleted) \u2014 discrete value swaps read as a broken counter to the owner even at 0.6 s holds; multi-value cards now count CONTINUOUSLY through value.anchors anchored to the narration beats. word_sync tolerances bind tools/word_sync_audit.py: a word may reveal at most this early / this late against its ASR spoken onset. Pilot iteration -04 (2026-11-21, owner rulings on the -03 samples + music test v3): (1) MUSIC RULE AMENDED \u2014 the -03 small-speaker LEVEL thresholds (gap bed >= -12 dB rel etc.) are superseded by the owner's ear calibration: he approved music test v3 (the real EBB track 'Density & Time' at the v3 level) after rejecting the -03 follower bed as too loud and artificial, and v1/v2 as masking the narration. music_approved_gap_rel_db = the v3 relationship measured on the test's decomposed components (pooled bed RMS over narration-inactive 50 ms windows minus pooled narration RMS over active windows, active = narration >= -50 dBFS) = -13.83 dB; tools/small_speaker_check.py now enforces that ratio (music_ratio_tolerance_db) on mix stems and keeps its spectral sanity criteria (band loss / mono / correlation / recovery). The music recipe itself is now: a real track from the channel bank at one constant gain per segment set by this ratio \u2014 no synthesized pad, no arpeggio, no envelope follower. (2) DocPage zoom centre rule: the push-in scales about the document view's own centre (zoom.cx/cy == the doc box centre, asserted in tools/check_render.py); aiming data travels via props.crop (the presented excerpt), never via the zoom. Pilot iteration -05 (2026-11-21, owner + Gemini cold review of the -04 samples): (1) DOCPAGE VISIBLE ZOOM \u2014 the -04 centre fix overcorrected: end zooms fell to 1.00\u20131.10 and the pages read as static. Every DocPage now ends at docpage_min_end_zoom..docpage_max_end_zoom (1.5\u20132.0): the zoom target is props.focus, else the highlight band; its centre must sit at the view centre within docpage_target_center_tolerance (data crops the excerpt to centre it \u2014 a z\u22481.0 DocPage is unrepresentable); credit protection steps the VIEW down, never the zoom below the floor and never a shift. (2) COUNTER FINAL-VALUE HOLD \u2014 after a count reaches its final value it holds fully visible for its D6 reading time (value + any label) before any fade or shot end; layout + validator throw otherwise (the -04 Oakland card faded the instant it arrived). (3) HIGHLIGHT PROOF \u2014 check_render.py section D: for every sampled DocPage band window, a frame inside the window must show the band (mean R-B warmth inside the band's screen rect vs its surround >= highlight_min_warmth_delta); the -04 samples carried no band on the focus shots at all and the owner saw no highlight anywhere. (4) PHOTO MOTION FLOOR \u2014 sampled PhotoFull/PhotoCard shots must carry a camera path (props.camera, recorded on the photo element) of at least photo_min_camera_path with at least photo_min_scale_travel of scale travel; the seed drift (0.07 scale + 0.022 tx = 0.092) is below the floor by calibration: on the -04 file the coin shot's pixel MAD measured HIGH (35) while reading as frozen \u2014 pixel diff tracks texture, not composition travel, so the gate binds the path. (5) KineticStatement statement.zone (center/left/right/lower) breaks the centre-plate monotony; word-by-word reveal and plates stay. (6) PhotoCard card.anchor 'top' keeps a card off a document-photo's writing. Pilot iteration -06 (2026-11-21, owner verdict on the -05 samples): documents started zooming from a very tiny size and cut away before reaching full-screen \u2014 measured on the -05 file (tools/docpage_readability.py): B6_C2 started at 18.6% of frame width and its end state reached only 37.2%, B1_C1's push-in landed (98% of travel) at 7.54s of an 8.86s shot leaving a 1.32s hold, and EVERY DocPage shot's hold fell short because the zoom's spring ran over the whole shot. Three construction changes: (1) LAND AND HOLD \u2014 the layout engine computes the landing time (zoom.land_s = min(docpage_max_zoom_window_s, duration - holdNeed), holdNeed = the D6 reading time of the shot's caption floored at global.min_hold_s, the -05 NumberCard formula) and throws when the remaining window is under docpage_min_zoom_window_s; the renderer runs the spring over the landing window, never the whole shot. (2) START/END SIZE FLOORS + THE CREDIT TRADE-OFF \u2014 the -03/-04 rule barring the push-in END STATE from the credit rect is REPLACED: it was satisfiable only by shrinking the view (B6_C2's viewScale fell to 0.44; its end footprint bottom sat at 967.7px against the inflated credit top at 967.8px). The BASE box still may not enter the credit rect, and credit protection may shrink the view only to docpage_min_view_scale; the end state may pass BENEATH the credit's plate (rgba(10,11,13,0.92), rendered above the page) and check_render section F proves the credit still reads on the end-state pixels (mean luma / glyph stddev inside the credit box). Start and end sizes are floored (docpage_min_start_*/docpage_min_end_*; either dimension satisfies \u2014 a portrait page qualifies by height). (3) BAND DRAW-ON \u2014 the highlight band DRAWS ON left-to-right over its recorded window (band draw {from,to} = bandWindow.reveal, spring step response, clip) instead of fading in as a complete rectangle (owner: the pre-pilot drawn strip was better); a draw span under docpage_band_min_draw_s is unrepresentable in layout + validator, and check_render section D proves the draw on pixels (absent early, present after the draw completes). Pilot iteration -07 (2026-11-22, owner approval of the coordinator's plate proposal after the convergent Gemini + ChatGPT cold reviews of -06): PLATE TREATMENT \u2014 the solid black text plates read as heavy slabs covering the documents. Text-backing plates (statement / caption / card / value) are now FROSTED: the layout flags them frosted, PlateEl renders PLATE_BG_FROSTED (rgba(12,13,16,0.80)) with a height-scaled backdrop blur so the image ghosts through, and the plate padding tightened so the plate hugs the text lines (statement 28/20 -> 18/12, caption 24/13 -> 16/9, card 20 -> 14, value 34/22 -> 24/14, all at 1080 scale). Chart plates and the credit plate are unchanged (data panels / the frozen credit form). Word-by-word reveal, timing and word-sync are untouched (owner reaffirmed 2026-11-22). Statement zone choice is now measured, not guessed: tools/zone_scan.mjs scores each legal zone by the edge density it would cover on the shot's displayed backing and the data takes the emptiest legal zone. No gate values changed.",
  "docpage_band_fit_min_zoom": 1.15,
  "probe_start_offset_s": 0.35,
  "docpage_pan_min_travel_frac": 0.12
 },
 "complexity": {
  "max_elements_per_shot": 7,
  "max_text_elements_per_shot": 3,
  "max_focal_text_per_shot": 2,
  "static_first_min_complete_s": 0.3,
  "_note": "diagram-design layout-budget adapted (2026-11-21 steer): split-don't-cram; focal = text elements excluding credit; static-first = every shot must have an instant where all its text is fully revealed together for >= static_first_min_complete_s (the final frame is complete with motion removed)."
 },
 "grade": {
  "_note": "Pilot iteration -08 (2026-11-22): the image-layer grade, adopted from the grade test's V3 WARM UNIFIED (owner decision 2026-11-22; Duck + ChatGPT + Gemini + coordinator unanimous for V3). Applied by tools/bake_grade.py at asset-prep time \u2014 NEVER at render time and NEVER to graphics/charts/typography (image layer only). Calibration conditions folded in: black endpoint luminance ~6.6% (Duck: lift 6-8%, never >=12%; ChatGPT: the test bake's deepest shadows went muddy, lift slightly); white endpoint luminance ~92.9% (Duck: cream ceiling 92-94%); documents are the lightest class, near-neutral endpoints and the highest saturation retention (Duck: documents least-treated); nothing warmer or more saturated than the test bake (ChatGPT + Gemini). Gold never sits bare on cream \u2014 the plate rule (text over images always plated) already covers it.",
  "endpoints": {
   "black": [
    20,
    16,
    12
   ],
   "white": [
    242,
    236,
    226
   ]
  },
  "classes": {
   "document": {
    "retain": 0.9,
    "grain_sigma": 1.5,
    "endpoints": {
     "black": [
      16,
      15,
      14
     ],
     "white": [
      238,
      236,
      232
     ]
    }
   },
   "map": {
    "retain": 0.85,
    "grain_sigma": 1.5,
    "endpoints": {
     "black": [
      16,
      15,
      14
     ],
     "white": [
      238,
      236,
      232
     ]
    }
   },
   "coin": {
    "retain": 0.4,
    "grain_sigma": 4.0
   },
   "photo": {
    "retain": 0.25,
    "grain_sigma": 5.0
   }
  },
  "default_class": "photo",
  "seed": 20261122
 },
 "ratchets": {
  "_note": "Ratchets (owner decision, 2026-11-22; docs/DECISIONS.md): a recorded baseline a metric may not silently drift from. The recorded value changes ONLY through a gate-file commit under the STAGE_RULES gate-file rule (a commit that touches nothing else, its message carrying the five-move summary). START scope is the music REL ratio only: ASR genuine-deviation counts and golden-diff percentages are deliberately NOT ratcheted yet \u2014 their tolerances must come from measured spread across runs, and ASR counts must be normalized per minute first (deferred follow-up, docs/DECISIONS.md, 2026-11-22). v2.11 Batch 15: the music_rel_db ratchet copy is REMOVED \u2014 its tolerance (1.5 dB) disagreed with the deliverable spec's enforced pair (approved \u221213.83 dB \u00b1 1.0, OQ-10) and no code read the ratchet. The spec (src/deliverable-spec.json, group `music`) is the one home; the recorded baseline value \u221213.83 dB lives there as approved_gap_rel_db."
 }
};
