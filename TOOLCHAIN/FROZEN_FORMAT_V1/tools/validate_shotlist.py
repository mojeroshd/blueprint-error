#!/usr/bin/env python3
"""FROZEN FORMAT v1 — shot-list schema validator. Runs BEFORE any render
and fails closed: exit 1 with every violation listed.

Checks (docs/FROZEN_FORMAT_V1.md):
  * every shot names a known template; shot ids unique
  * narration coverage: the shots reference cue ids from the episode's
    ASR cue timings — every cue is covered exactly once; a cue may be
    split across consecutive shots only when they tile its span exactly
    (the EndCard split); shots tile the timeline with no gaps or overlaps.
    Sole exception (v2.7 Group F, adopted from the E9 fix-batch
    amendment bf71f1c): the last shot may be a silent EndCard
    declaring no cues — see the coverage block.
  * complexity budgets (limits.complexity, diagram-design layout-budget
    adapted): per-shot element / text-element / focal-text caps
  * static-first contract: every shot has an instant where all its text
    is fully revealed together (the frame is complete with motion removed)
  * assets: templates that need an image have one; the asset exists in
    the pool manifest with an identity verdict of PASS and its file
    exists on disk; no image asset is used by more than one shot
  * text limits from src/limits.json (chars / words), window sanity and
    the D6 hold rule (hold >= max(1.2 s, words / 2.5))
  * DocPage band geometry inside the image; KineticStatement groups
    concatenate to the statement text; at most one EndCard, last

Pilot iteration -02 additions (owner + Gemini review, 2026-11-21):
  * KineticStatement and NumberCard REQUIRE a real visual backing: an
    asset whose pool entry is not a generated matte (the matte shots
    read as black screens) and whose pool narration_line states the
    line it illustrates (asset fit is per narration LINE, not per beat)
  * CREDIT-FIT: the on-screen credit text is content — a credit naming
    an unrelated modern institution (police department, sheriff, ...)
    fails the shot list outright
  * NumberCard counter rules: stepped values hold >= the gates minimum
    per step; a smooth count window >= the gates minimum (flicker)
  * KineticStatement word-by-word mode: words concatenate exactly,
    times non-decreasing, completed statement rests >= static-first
  * first-reveal offset: a shot with no real-image element must show
    its first text within gates.first_reveal_max_offset_s of its start
    (the pixel-level black-screen gate in check_render.py is the
    backstop for shots that do carry an image)

Format v1.4 additions (Remocn port, 2026-11-21):
  * the ten chart templates: per-template text/value caps, count caps,
    chart draw-window discipline, and the TOTALS INVARIANTS — MoneyFlow
    sources must sum to the declared target, a WaterfallChart bridge
    must close on its declared total, ShareDonut segments must sum to
    the declared whole, TimeBreakdown sides must each sum to their
    declared totals. The layout engine enforces the same rules at
    render time; tools/negative_tests.py proves both layers reject.

Format v2.0 additions (owner's E6 flaw list, 2026-11-22):
  * CREDIT BINDING: a credited shot's credit must equal the pool
    entry's recorded credit for its asset; credit-shaped defects
    (a 'generated in-house' production note, a raw 'Category:'
    string, an HTML entity) fail by shape
  * chart templates require props.source (the data source the
    on-screen credit renders from) and carry no free-text credit
  * DOCUMENT-CONTENT POLICY: an asset the pool classes as document
    content (content_class 'document') shown outside DocPage must
    declare props.band_none with the reason
  * the DocPage centre mirror binds only band-less shots — for a
    banded shot the landing follows the band (layout + check_render)

Root-fix build additions (2026-11-23; shora #3 Stage A, lesson L382):
  * RENDERED-STRING AUDIT: every string the templates can print is
    walked and scanned against a production-annotation deny-list
    (the E1 '· locked text' leak class)
  * ASSET-BINDING AUDIT: a shot's asset must be the asset the pool
    audited for the shot's narration line — by cue id or content
    overlap (the E1 FDR class; the props.asset_override
    self-waiver was removed at WS3, 2026-12-10)
  * FOCAL / FACE GEOMETRY: props.focal is range-checked; when the
    pool records a face box, the cover + camera geometry must keep
    the face in frame at both ends of the move (the E1 Fisher class)
  * KineticStatement groups mode mirrors the layout contract: the
    window derives from the first group's onset, the D6 hold aligns
    with words mode (tail rule instead); the visible-start
    discipline itself is gated on the manifest by check_render
    section A's plate-lead gate (gates.plate_max_lead_s)

Stability build additions (2026-11-24; shora #4, lesson L385):
  * TEMPLATE CONTRACTS (src/contracts.json): required shot fields
    and props per template, a recorded props.focal for every
    cover-cropped photo backing, and the asset aspect envelope —
    out-of-envelope data is rejected here, in seconds, naming the
    template, the field, and the envelope it broke

Post-E8 fix build additions (2026-11-24; audit rounds 6-8, shora
synthesis decisions 5 and 8):
  * PATH-POINTS BOUNDS (R6-F10 validator half): a MapShot's
    props.path.points must lie in the unit square extended by the
    contract-declared margin (contracts.json MapShot
    path_points_margin; declared 0.0 after the stored-episode
    survey — every stored point lies inside
    [0.03, 0.938] x [0.175, 0.955])
  * FOCAL-FACE PROXIMITY (R4-E half): where the pool records a
    face box, the shot's props.focal must lie within the box or
    near it — near = the box expanded by FACE_NEAR_FRAC of its
    own width/height on each side (extends check_focal_face)
  * FACE-BOX MANDATE, SCOPED (R4-E half; synthesis decision 5):
    a photo-subject pool entry (see check_face_record for the
    precise scope) must carry a face box, or a face_none record
    BOUND to its identity-audit record — an unverified face_none
    fails like a missing one

Phase 2A addition (2026-12-26; hard from Episode 3 — E01 and
E02 are sealed and never re-judged):
  * TEMPLATE DIVERSITY (check_template_diversity): PhotoCard/
    PhotoFull at most 70% of non-EndCard shots; KineticStatement
    and TimelineChart2 at most 3 uses each; no back-to-back
    KineticStatement; at least 4 distinct animated templates
    (ANIMATED_TEMPLATES, from src/templates.tsx)
  * SILENT ENDCARD (check_silent_endcard, Phase 2B): the last
    shot is an EndCard, no EndCard carries cue_ids, and it
    starts at least 0.8 s after the last spoken word (sealed
    alignment; unmeasurable = INCOMPLETE)

Usage:
  python3 tools/validate_shotlist.py --shotlist S.json --pool P.json \
      --cues cue-timings.json [--assets-dir DIR] [--limits src/limits.json]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import word_sync_audit as _wsa  # v2.7 A3: shared norm/expansion
import asset_mix as _asset_mix  # template/motion mix: ONE definition

#: The NumberCard family (round-3 P11): the successor
#: NumberCard2 is the same card under a new name, and
#: every rule that dispatches on the template name must
#: dispatch on the FAMILY — the literal-name checks let
#: NumberCard2 escape the value rules, the window
#: accounting, the asset/backing/binding/focal sets and
#: the stills-pack probe (ten one-field mutations on a
#: NumberCard2 shot produced zero violations). One
#: definition, used at every dispatch site.
NUMBERCARD_TEMPLATES = frozenset({"NumberCard", "NumberCard2"})

# Asset-free events (owner decorative ban 2026-12-13): charts,
# diagrams, comparisons and counting numbers ARE the content on
# matte; only photo/document/map templates require a real asset.
# Kinetic/NumberCard asset-free guards live in check_contract_fields.
ASSET_REQUIRED = {"PhotoFull", "PhotoCard", "DocPage", "MapShot"}
ASSET_OPTIONAL = {"QuoteCard", "EndCard", "KineticStatement"} | NUMBERCARD_TEMPLATES

# Chart templates (format v1.4, ported from the vendored Remocn
# registry): one shared scaffold — photo backing, chart plate, optional
# D6 title, one chart element whose geometry the layout engine
# computes. They are NOT in REAL_BACKING_REQUIRED: the per-line
# narration fit binds templates whose photo IS the content
# (NumberCard/KineticStatement); a chart's content is its data, the
# photo is atmosphere — the PhotoCard position.
CHART_TEMPLATES = {"MoneyFlow", "MoneyFlow2", "BarChart", "LineChart", "DualLineChart", "DualLineChart2", "WaterfallChart", "WaterfallChart2", "SlopeChart", "SlopeChart2",
                   "AreaCompare", "ShareDonut", "ShareDonut2", "TimeBreakdown", "TimeBreakdown2", "UnitGrid", "UnitGrid2", "TimelineChart", "TimelineChart2",
                   "AnimatedLineChart", "HeroObject"}

# Storytelling shot templates (owner order 2027-01-01): self-painting
# structured graphics (src/templates/storytelling/) — DossierCastGrid
# for a people / cast breakdown, PrimaryArtifactCard for a tweet,
# email, headline or court / engineering filing shown verbatim. No shot
# asset, no free-text credit (the attribution line renders from
# props.source); check_story_template mirrors layout.mjs
# layoutStoryShot + story-geometry.mjs. Non-photo graphics: an archival
# portrait / avatar is optional (monogram / initials fallback), so the
# visual allowlist types them non-photo. Only shots that name these
# templates are judged, so no sealed or in-flight episode is affected.
STORY_TEMPLATES = frozenset({"DossierCastGrid", "PrimaryArtifactCard",
                             "FlowNetworkDiagram", "MapLocationZoom",
                             "CodeSpecTerminal"})
# Second storytelling set (owner order 2027-01-01): FlowNetworkDiagram
# (money / decision / load-path flows between 3..6 named entities),
# MapLocationZoom (the canonical locator / zoom map of the storytelling
# family; MapShot stays registered for sealed episodes) and
# CodeSpecTerminal (a real, cited code / spec / standard / log excerpt).
# Same contract: no shot asset, no free-text credit, props.source
# required (RULES S06 citation), strict grammar (check_story_template_2).
STORY_TEMPLATES_2 = frozenset({"FlowNetworkDiagram", "MapLocationZoom",
                               "CodeSpecTerminal"})

# Templates whose full-frame backing must be a REAL image (photo or
# document), never a generated matte — iteration -02 black-screen rule.
REAL_BACKING_REQUIRED = {"KineticStatement"} | NUMBERCARD_TEMPLATES

# Credit-fit rule: the credit text is itself on-screen content. A credit
# naming one of these unrelated modern institutions fails closed.
CREDIT_DENYLIST = ("police", "sheriff", "fire department", "fire dept",
                   "fbi", "prison", "mugshot", "highway patrol")

# ------------------------------------------------------------------
# Root-fix build (2026-11-23) — Stage A data gates (shora #3 funnel,
# owner-approved 2026-11-22/23; lesson L382). Three checks that run
# on DATA, seconds before any render:
#
# (b) RENDERED-STRING AUDIT: every string the templates can print is
#     walked (the walk itself is the per-template field allow-list —
#     only the fields below can reach the screen) and scanned
#     against a production-annotation deny-list. E1's MoneyFlow
#     source line printed the internal note "· locked text" on
#     screen because chart source strings were free text with no
#     audit; credits already had shape rules (v2.0) — this extends
#     the same discipline to every rendered field.
# (c) ASSET-BINDING AUDIT: the identity audit binds each pool asset
#     to the narration line it was audited FOR (pool narration_line,
#     written once at audit time). A shot using the asset must cover
#     that line — by cue id when the pool line names its sentence
#     ids, else by content-word overlap with the covered cues' text
#     (props.asset_override waived this until WS3). E1's
#     shotlist assigned three pool-audited FDR photos to lines they
#     were never audited for; the pool audit alone could not see it.
# (d) FOCAL / FACE GEOMETRY: props.focal is range-checked here
#     (layout throws too), and when the pool records a face box for
#     an asset (the audit's `face` field, image-relative), the
#     analytic cover + camera geometry must keep the face's centre
#     inside the frame at both ends of the camera move — the E1
#     Fisher class, caught in data instead of after a render.
# ------------------------------------------------------------------
import re as _re
import unicodedata as _unicodedata

# v2.9 (harvest-7 audit-5 D-6): the JS \s set, exactly - the
# set layout.mjs wordCount splits on (see words()).
_JS_WS_SPLIT = _re.compile(
    "[\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+")

STRING_DENY_PATTERNS = [
    (_re.compile(r"locked text", _re.I), "an internal production note ('locked text')"),
    (_re.compile(r"\bTODO\b|\bFIXME\b|\bTBD\b", _re.I), "a production marker (TODO/FIXME/TBD)"),
    (_re.compile(r"lorem ipsum", _re.I), "placeholder text"),
    (_re.compile(r"\bplaceholder\b", _re.I), "placeholder text"),
    (_re.compile(r"generated in-house", _re.I), "a production note ('generated in-house') naming no source"),
    (_re.compile(r"&(?:amp|lt|gt|quot|#\d+);"), "an HTML entity — rendered strings are plain text"),
    (_re.compile(r"\b[A-Z]\d+_[A-Z]\d+\b"), "an internal sentence/shot id"),
    (_re.compile(r"\[\s*(?:internal|production|note|todo)[^\]]*\]", _re.I), "a bracketed production note"),
    (_re.compile(r"^\s*category\s*:", _re.I), "a raw category string"),
]

# Prop subtrees that never reach the screen as text: declarations,
# geometry, timing. Everything else under props is rendered text.
STRING_SKIP_KEYS = {"band_none", "asset_override", "band", "focus", "crop",
                    "camera", "focal", "path", "bandWindow", "pathWindow",
                    "reveal", "words", "groups", "anchors", "zone", "side",
                    "anchor", "docAspect", "sync", "step_anchors", "fit"}

# Templates whose photo IS the content (the v1.4 position: a chart's
# photo is atmosphere, its data is the content — chart templates are
# exempt from the binding audit, as they are from narration_line).
BINDING_TEMPLATES = {"PhotoFull", "PhotoCard", "DocPage", "MapShot",
                     "KineticStatement", "QuoteCard"} | NUMBERCARD_TEMPLATES

# Templates whose full-frame photo is a PhotoBg cover crop — the
# focal/face geometry applies (DocPage has its own crop system;
# MapShot and the charts are out of scope by the same reasoning).
FOCAL_TEMPLATES = {"PhotoFull", "PhotoCard", "QuoteCard",
                   "KineticStatement"} | NUMBERCARD_TEMPLATES

BINDING_MIN_SHARED_WORDS = 2  # v2.7, harvest-5 F27 (see check_asset_binding)

_BINDING_STOPWORDS = {"with", "from", "that", "this", "were", "been",
                      "have", "their", "there", "where", "when", "what",
                      "into", "over", "under", "after", "before", "about",
                      "would", "could", "should", "than", "then", "them",
                      "they", "your", "ours", "once", "only", "also",
                      "just", "very", "more", "most", "other", "which"}


def _content_words(text: str) -> set:
    return {w for w in _re.findall(r"[a-z0-9']+", (text or "").lower())
            if len(w) >= 4 and w not in _BINDING_STOPWORDS}


def check_rendered_strings(v, shot_id: str, props: dict):
    """Walk every rendered string under props and deny-list it."""
    def walk(node, path):
        if isinstance(node, str):
            for pat, why in STRING_DENY_PATTERNS:
                if pat.search(node):
                    v.add(f"{shot_id}: rendered string at {path} {node!r} carries "
                          f"{why} — production annotations never reach the screen "
                          f"(rendered-string audit, root-fix build)", check_id='validator.rendered_string_audit')
                    return
        elif isinstance(node, dict):
            for k, val in node.items():
                if k not in STRING_SKIP_KEYS:
                    walk(val, f"{path}.{k}")
        elif isinstance(node, list):
            for i, val in enumerate(node):
                walk(val, f"{path}[{i}]")
    walk(props or {}, "props")


def check_asset_binding(v, shot_id: str, tpl: str, props: dict,
                        entry: dict, cue_ids: list, cues: dict,
                        synthetic: bool = False):
    """The shot's asset must be the asset the pool audited for the
    shot's narration line. WS3 (K6, 2026-12-10): the shotlist
    self-waiver props.asset_override no longer waives this
    blocking verdict — a divergence declared inside the data
    under judgement is not evidence; rebind the asset or
    re-audit the pool entry."""
    if tpl not in BINDING_TEMPLATES or not entry:
        return
    line = (entry.get("narration_line") or "").strip()
    if not line:
        return  # no audited line recorded — nothing to bind against
    head = line.split("—")[0]
    target_ids = set(_re.findall(r"[A-Z]\d+_[A-Z]\d+", head))
    if target_ids and set(cue_ids) & target_ids:
        return
    line_text = line.split("—", 1)[1] if "—" in line else line
    cue_texts = " ".join((cues.get(c) or {}).get("text", "") for c in cue_ids)
    if not cue_texts.strip():
        return  # cue texts unavailable — the id check above is all
        # the data supports (synthetic fixtures carry no text)
    # Binding threshold (v2.7, harvest-5 F27): ONE shared content
    # word ("full" in two unrelated sentences) used to satisfy the
    # binding — the audit's evidence that this asset belongs to
    # this line was a single ordinary word. The binding now needs
    # at least BINDING_MIN_SHARED_WORDS shared content words (or
    # the cue-id binding above, or a recorded override). E9's
    # weakest real binding (E9_27, exactly 2 shared words) sits
    # exactly at the threshold and still binds.
    shared = _content_words(line_text) & _content_words(cue_texts)
    # v2.9 (harvest-7 audit-5 D-4): the v2.7 min() relaxation
    # made the threshold vacuous exactly where it matters — a
    # ONE-content-word audited line bound on its single word
    # and a ZERO-content-word line bound on nothing at all.
    # The threshold is now absolute for episode data. The
    # relaxation survives ONLY for pools marked synthetic —
    # the edge grid's generated fixtures (its one-word
    # statement "GOLD." is a rendering case, not an episode
    # line) — keyed by the pool record, never by line content.
    if synthetic:
        required = min(BINDING_MIN_SHARED_WORDS,
                       len(_content_words(line_text)),
                       len(_content_words(cue_texts)))
    else:
        required = BINDING_MIN_SHARED_WORDS
    if len(shared) >= required:
        return
    v.add(f"{shot_id}: asset was audited for the line {line!r} but this shot's "
          f"narration is {cue_texts.strip()[:90]!r} — the pool binding and the "
          f"shotlist assignment diverge (the E1 FDR class): the two lines share "
          f"{len(shared)} content word(s) {sorted(shared)}, below the "
          f"{required}-word binding threshold (v2.7, "
          f"harvest-5 F27); rebind the asset or re-audit the pool "
          f"entry (asset-binding audit, root-fix build)", check_id='validator.asset_binding_audit')


def _face_core_unmeasured(v, shot_id, why):
    """Core face geometry (face_in_frame +
    eye_top_containment, both CORE_IDS) did not measure
    this shot: record INCOMPLETE on both, never leave
    the caller's pre-marked `ran` to read PASS
    (CodeRabbit round 3 #8)."""
    for cid in ('focal_face.face_in_frame',
                'focal_face.eye_top_containment'):
        v.add_incomplete(
            f"{shot_id}: {why} — core face geometry "
            f"unmeasured; absence is never a pass",
            check_id=cid)


def _verified_face_none(entry):
    """A face_none record bound to a standing identity
    audit (checked_by/on recorded, audit PASS with an
    identity read). The identity_audit_ref == asset-id
    leg lives in check_face_record, which owns the
    asset id; here a non-empty ref is required."""
    fn = (entry or {}).get("face_none")
    return isinstance(fn, dict) \
        and bool(str(fn.get("identity_audit_ref")
                     or "").strip()) \
        and bool(str(fn.get("checked_by") or "").strip()) \
        and bool(str(fn.get("checked_on") or "").strip()) \
        and entry.get("audit_verdict") == "PASS" \
        and bool(str(entry.get("identity_as_read")
                     or "").strip())


def _face_geometry_required(tpl, props, entry,
                            synthetic=False):
    """Does this shot require a measured face box for
    the core geometry verdicts? Declared face/boxes or
    a portrait identity read: yes. A verified
    face_none, or a recorded identity audit that read
    the asset as a non-portrait subject: no — measured
    non-face evidence. No recorded evidence either
    way: yes (unmeasured, INCOMPLETE — absence never
    passes core), except the synthetic lab shape
    (edge-grid fixtures: generated shapes, no portrait
    subject exists to measure; episode pools never
    carry the marker — seventh verdict E)."""
    if tpl not in FOCAL_TEMPLATES or not entry:
        return False
    if entry.get("face") is not None:
        return True
    if ((props or {}).get("faces") or {}).get("boxes"):
        return True
    if _verified_face_none(entry):
        return False
    if is_photo_subject(entry):
        return True
    if entry.get("content_class") and str(
            entry.get("identity_as_read") or "").strip():
        return False
    return not synthetic


# Default backdrop camera rotation — a mirror of
# src/camera.mjs DEFAULT_CAMERA_PRESETS (2026-12-24): eight
# cinematic moves chosen by the shot-id char sum. Order and
# values must match the JS table exactly; the camera parity
# check in tools/edge_grid_negative_tests.py compares the two.
DEFAULT_CAMERA_PRESETS = (
    (1.06, 1.20, -2.0, 6.0, 0, 0),
    (1.13, 1.24, 4.5, -6.0, 0, 0),
    (1.22, 1.08, 0, 0, 6.0, 0),
    (1.24, 1.13, -6.0, 4.5, 0, 0),
    (1.06, 1.20, 0, 0, 0, 6.0),
    (1.13, 1.24, 0, 0, 0, 7.0),
    (1.06, 1.20, 2.0, -5.0, 0, 4.0),
    (1.20, 1.06, 6.0, -2.0, 0, 0),
)


def default_camera(shot_id: str) -> dict:
    sf, st, txf, txt, tyf, tyt = DEFAULT_CAMERA_PRESETS[
        sum(ord(c) for c in shot_id) % len(DEFAULT_CAMERA_PRESETS)]
    return {"scaleFrom": sf, "scaleTo": st, "txFrom": txf,
            "txTo": txt, "tyFrom": tyf, "tyTo": tyt}


def check_focal_face(v, shot_id: str, tpl: str, props: dict,
                     entry: dict, assets_dir,
                     synthetic=False):
    """props.focal range + the analytic face-in-frame check."""
    # props.fit (2026-12-24): 'cover' (default) or 'contain'. A
    # contained photo/diagram is shown whole on the blueprint matte,
    # so the cover-crop face geometry below does not apply to it.
    fit = props.get("fit")
    if fit is not None and fit not in ("cover", "contain"):
        v.add(f"{shot_id}: props.fit must be 'cover' or 'contain'", check_id='focal_face.focal_range_shape')
        return
    if fit == "contain" and tpl not in ("PhotoFull", "PhotoCard"):
        v.add(f"{shot_id}: props.fit 'contain' is a PhotoFull/PhotoCard framing only", check_id='focal_face.focal_range_shape')
        return
    if fit == "contain":
        return
    required = _face_geometry_required(
        tpl, props, entry, synthetic=synthetic)
    focal = props.get("focal")
    if focal is not None:
        if not isinstance(focal, dict) \
                or not all(isinstance(focal.get(k), (int, float))
                           and 0 <= focal[k] <= 1 for k in ("x", "y")):
            v.add(f"{shot_id}: props.focal must be {{x, y}} with both in [0, 1]", check_id='focal_face.focal_range_shape')
            if required:
                _face_core_unmeasured(
                    v, shot_id,
                    "props.focal is invalid, so the crop "
                    "geometry cannot be judged")
            return
    if tpl == "MapShot" and focal is not None \
            and (focal.get("x") != 0.5 or focal.get("y") != 0.5):
        # Round 8 (re-attack 4, item E): a map focal is
        # DEAD DATA. The map renderer (templates.tsx
        # MapLayer) draws the image objectFit 'cover'
        # with NO objectPosition — a centre crop — and
        # layout emits no focal on map elements; the
        # zoom layer judges maps at the centre for the
        # same reason (round 6). A declared map focal
        # therefore claims a framing that does not
        # render, and the range check above was the
        # only judgement it ever got ({0.05, 0.95}
        # passed). Until the template honours a map
        # focal, a MapShot focal that is not the centre
        # is refused; centre and absent pass, exactly
        # as rendered.
        v.add(f"{shot_id}: MapShot props.focal "
              f"({focal.get('x')}, {focal.get('y')}) does not "
              f"render — the map template centre-crops and "
              f"applies no focal; declare the centre "
              f"{{x: 0.5, y: 0.5}} or no focal (gate fix "
              f"round 8)", check_id='focal_face.mapshot_dead_focal')
        return
    if tpl not in FOCAL_TEMPLATES or not entry:
        return
    face = entry.get("face")
    if not face:
        if required:
            _face_core_unmeasured(
                v, shot_id,
                "no face box recorded for a shot "
                "requiring one (declared/portrait "
                "subject, or no recorded non-face "
                "evidence)")
        return
    if not _valid_face_box(face):
        # Same class as the band/focus/crop shape check (v2.7
        # fix round 1, harvest-7 §1): the centre math below
        # indexes the box directly, so a malformed box used to
        # raise into the catch-all and swallow the run.
        v.add(f"{shot_id}: pool face box is malformed {face!r} "
              f"— expected numeric x0/y0/x1/y1 with "
              f"0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1 "
              f"(focal/face audit)", check_id='focal_face.face_box_shape', kind='focal_face_advisory')
        _face_core_unmeasured(
            v, shot_id,
            "the recorded face box is invalid, so the "
            "crop geometry cannot be judged")
        return
    if not assets_dir:
        v.add(f"{shot_id}: pool records a face box for this asset but no "
              f"--assets-dir was given — the crop geometry cannot be "
              f"verified (focal/face audit, root-fix build)", check_id='focal_face.face_in_frame', kind='focal_face_advisory')
        _face_core_unmeasured(
            v, shot_id,
            "no --assets-dir, so the crop geometry "
            "cannot be judged")
        return
    try:
        from PIL import Image
        with Image.open(Path(assets_dir) / entry.get("file", "")) as im:
            iw, ih = im.size
    except Exception as exc:  # unreadable image: fail closed
        v.add(f"{shot_id}: cannot read the asset image for the face "
              f"geometry check: {exc}", check_id='focal_face.face_in_frame')
        _face_core_unmeasured(
            v, shot_id,
            "the asset image is unreadable, so the "
            "crop geometry cannot be judged")
        return
    # Cover-fit visible rect (image-relative), anchored at the focal
    # point (centre by default), then the backdrop camera (layout's
    # cameraFor, mirrored: props.camera, else the shot-id seed path)
    # applied about the frame centre at both ends of the move.
    frame_a = 16 / 9
    img_a = iw / ih
    if img_a > frame_a:
        wfrac, hfrac = frame_a / img_a, 1.0
    else:
        wfrac, hfrac = 1.0, img_a / frame_a
    fx = (focal or {}).get("x", 0.5)
    fy = (focal or {}).get("y", 0.5)
    x0 = fx * (1 - wfrac)
    y0 = fy * (1 - hfrac)
    cam = props.get("camera") or {}
    if cam:
        path = [(cam.get("scaleFrom", 1.0), cam.get("txFrom", 0),
                 cam.get("tyFrom", 0)),
                (cam.get("scaleTo", 1.0), cam.get("txTo", 0),
                 cam.get("tyTo", 0))]
    else:
        d = default_camera(shot_id)
        path = [(d["scaleFrom"], d["txFrom"], d["tyFrom"]),
                (d["scaleTo"], d["txTo"], d["tyTo"])]
    fcx = (face["x0"] + face["x1"]) / 2
    fcy = (face["y0"] + face["y1"]) / 2
    for scale, tx, ty in path:
        u = 0.5 + scale * ((fcx - x0) / wfrac - 0.5) + tx / 100.0
        w = 0.5 + scale * ((fcy - y0) / hfrac - 0.5) \
            + ty / 100.0
        # EYE/TOP CONTAINMENT (owner defect E20_90, 2026-12-12):
        # centre-in-frame passed while the cover crop + camera
        # clipped the forehead/eyes at the top edge. The whole
        # recorded face top and the eye line (38% down the face
        # box) must sit inside the frame with margin at BOTH
        # camera ends. BLOCKING, not advisory: zoom_framing
        # already FAILed E20 and advisory status shipped it.
        top = 0.5 + scale * ((face["y0"] - y0) / hfrac - 0.5) \
            + ty / 100.0
        eye_y = face["y0"] + 0.38 * (face["y1"] - face["y0"])
        eye = 0.5 + scale * ((eye_y - y0) / hfrac - 0.5) \
            + ty / 100.0
        if top < 0.02 or eye < 0.06:
            v.add(f"{shot_id}: recorded face top lands at "
                  f"{top:.3f} and eye line at {eye:.3f} of frame "
                  f"height under cover crop + camera (scale "
                  f"{scale}) — eyes/forehead clipped at the top "
                  f"edge; lower props.focal.y toward 0, reduce "
                  f"camera scale, or choose another asset "
                  f"(eye-framing, E20_90 class)",
                  check_id='focal_face.eye_top_containment')
            return
        if not (0 <= u <= 1 and 0 <= w <= 1):
            v.add(f"{shot_id}: the audited face (centre {fcx:.2f}, {fcy:.2f} of "
                  f"the image) leaves the frame under the cover crop + camera "
                  f"(lands at {u:.2f}, {w:.2f}) — set props.focal toward the "
                  f"face or choose another asset (focal/face audit, root-fix "
                  f"build; the E1 Fisher class)", check_id='focal_face.face_in_frame', kind='focal_face_advisory')
            return
    # FOCAL-FACE PROXIMITY (post-E8 fix build, R4-E half): the
    # face-in-frame check above proves the face survives the crop;
    # it does not prove the crop is ANCHORED on the face. Where a
    # face is recorded, the shot's focal must lie within the face
    # box or near it — near = the box expanded by FACE_NEAR_FRAC
    # of its own width/height on each side. A focal parked on the
    # hairline or the chest while the recorded face sits elsewhere
    # is the E8_11 class: the plate/crop geometry follows the
    # focal, not the face. (A missing focal is the contract's
    # focal_required check, not this one.)
    # Incidental small faces (crowd/scene, width <8% of frame) are
    # not the portrait subject: the crop must not anchor on them.
    # Eye containment below still applies to the recorded box.
    if focal is not None and (face["x1"] - face["x0"]) >= 0.08:
        fw = face["x1"] - face["x0"]
        fh = face["y1"] - face["y0"]
        nx0 = face["x0"] - FACE_NEAR_FRAC * fw
        nx1 = face["x1"] + FACE_NEAR_FRAC * fw
        ny0 = face["y0"] - FACE_NEAR_FRAC * fh
        ny1 = face["y1"] + FACE_NEAR_FRAC * fh
        if not (nx0 <= focal["x"] <= nx1 and ny0 <= focal["y"] <= ny1):
            v.add(f"{shot_id}: props.focal ({focal['x']:.2f}, "
                  f"{focal['y']:.2f}) lies outside the recorded face "
                  f"box ({face['x0']:.2f}, {face['y0']:.2f})-"
                  f"({face['x1']:.2f}, {face['y1']:.2f}) expanded by "
                  f"{FACE_NEAR_FRAC:.2f} of its size — the crop is "
                  f"anchored away from the face the pool audit "
                  f"recorded (focal-face audit, post-E8 fix build; "
                  f"the E8_11 class)", check_id='focal_face.focal_face_proximity', kind='focal_face_advisory')


# ------------------------------------------------------------------
# Stability build (2026-11-24; shora #4) — TEMPLATE CONTRACTS.
# src/contracts.json declares each template's tested input
# envelope: required shot fields, required props, and the asset
# envelope (aspect range; a recorded focal point for cover-cropped
# photo backings). Text/count/font envelopes stay in limits.json —
# the contract references them, never duplicates them. Data
# outside the envelope is rejected HERE, in seconds, naming the
# template, the field, and the envelope it broke — instead of at
# the full render. The focal requirement is the E7_29 class (a
# portrait backing with no recorded focal rendered headless for
# its whole shot); the aspect envelope is the same class in the
# other dimension (an asset shape no golden or grid case ever
# exercised). DocPage highlights bind to text spans: the contract
# states it (contracts.json, DocPage.highlight_binding) and the
# band geometry + band_none discipline above enforces the
# machine-checkable part.
# ------------------------------------------------------------------

# ------------------------------------------------------------------
# Post-E8 fix build (2026-11-24) — path bounds + the scoped
# face-box mandate (audit R6-F10 / R4-E; shora synthesis
# decisions 5 and 8).
#
# PATH-POINTS: props.path.points are map-space coordinates. The
# renderer draws the route inside the map layer, so a point
# outside the unit square is a route drawn off the map — until
# now no layer rejected it (the layout record carried the path
# element's bbox as the full frame, so geometry_check's generic
# in-frame assertion could not see it either; geometry_check now
# resolves the real bbox from the points). The bound is the
# contract's: contracts.json MapShot.path_points_margin extends
# the unit square (0.0 as declared — the pre-build survey found
# every stored episode point inside
# [0.03, 0.938] x [0.175, 0.955], so no headroom was needed).
#
# FACE-BOX MANDATE, SCOPED: a PHOTO-SUBJECT asset is a pool entry
# the identity audit classed content_class 'photograph' whose
# identity_as_read describes a portrait of a person (the audit
# prose names it a portrait / miniature / bust / head-and-
# shoulders likeness). Documents, maps and object/building/street
# photographs are out of scope. An in-scope entry must carry
# EITHER a valid `face` box OR a `face_none` record — and
# face_none is VERIFIED, never merely declared: it must bind to
# the entry's own identity-audit record (identity_audit_ref ==
# the asset id) and the audit itself must stand (audit_verdict
# PASS with an identity_as_read text — the audit reads every
# legible image and face presence is part of that read), with
# the checker and date recorded (checked_by / checked_on).
# SEAMS, stated plainly: (1) the mandate fires for assets a shot
# USES — this validator only ever sees the pool through the
# shotlist, so an unused pool entry is a pool-audit matter, not
# this gate's; (2) portrait scope is read from the audit's prose
# wording, so an audit that describes a portrait without the
# scope words escapes the mandate (the face data, when present,
# is still fully checked by check_focal_face).
# ------------------------------------------------------------------

FACE_NEAR_FRAC = 0.25

_PORTRAIT_WORDS = _re.compile(
    r"portrait|miniature|bust|head[- ]and[- ]shoulders", _re.I)


def _valid_face_box(face) -> bool:
    return isinstance(face, dict) and all(
        isinstance(face.get(k), (int, float)) for k in
        ("x0", "y0", "x1", "y1")) and \
        0 <= face["x0"] < face["x1"] <= 1 and \
        0 <= face["y0"] < face["y1"] <= 1


def is_photo_subject(entry: dict) -> bool:
    """The mandate's scope, from the pool schema: a photograph
    (content_class) the identity audit read as a portrait of a
    person. See the section comment for the stated seams."""
    if not entry or entry.get("content_class") != "photograph":
        return False
    return bool(_PORTRAIT_WORDS.search(entry.get("identity_as_read") or ""))


def check_face_record(v, shot_id: str, asset_id: str, entry: dict):
    """The scoped face-box mandate for one USED pool entry."""
    if not is_photo_subject(entry):
        return
    face = entry.get("face")
    if face is not None:
        if not _valid_face_box(face):
            v.add(f"{shot_id}: pool entry {asset_id} records a face "
                  f"box that is not a valid image-relative rect "
                  f"{face!r} — record {{x0, y0, x1, y1}} inside "
                  f"[0, 1] (face-box mandate, post-E8 fix build)", check_id='focal_face.face_box_shape_mandate')
        return
    fn = entry.get("face_none")
    if fn is None:
        v.add(f"{shot_id}: pool entry {asset_id} is a photo-subject "
              f"asset (the identity audit read it as a portrait) "
              f"with neither a face box nor a face_none record — "
              f"record the face box at pool audit, or a verified "
              f"face_none bound to the identity audit (face-box "
              f"mandate, post-E8 fix build; synthesis decision 5)", check_id='focal_face.scoped_face_box_mandate')
        return
    problems = []
    if not isinstance(fn, dict):
        problems.append("face_none is not a record")
    else:
        if fn.get("identity_audit_ref") != asset_id:
            problems.append(
                f"identity_audit_ref {fn.get('identity_audit_ref')!r} "
                f"does not name this asset ({asset_id})")
        if not (fn.get("checked_by") or "").strip():
            problems.append("no checked_by (who/what checked the image)")
        if not (fn.get("checked_on") or "").strip():
            problems.append("no checked_on (when it was checked)")
    if entry.get("audit_verdict") != "PASS" \
            or not (entry.get("identity_as_read") or "").strip():
        problems.append("the bound identity audit does not stand "
                        "(audit_verdict is not PASS or identity_as_read "
                        "is empty) — a face_none can only bind to a "
                        "completed identity audit of this image")
    if problems:
        v.add(f"{shot_id}: pool entry {asset_id} carries an "
              f"UNVERIFIED face_none record ({'; '.join(problems)}) — "
              f"a 'no face present' claim is verified against the "
              f"identity audit at pool audit, never merely declared "
              f"(face-box mandate, post-E8 fix build)", check_id='focal_face.scoped_face_box_mandate')


def check_path_points(v, shot_id: str, props: dict, contracts: dict):
    """props.path.points inside the unit square extended by the
    contract-declared margin (R6-F10 validator half)."""
    path = props.get("path")
    if path is None:
        return
    margin = ((contracts.get("templates") or {}).get("MapShot") or {}) \
        .get("path_points_margin", 0.0)
    points = path.get("points") if isinstance(path, dict) else None
    if not isinstance(points, list) or len(points) < 2:
        v.add(f"{shot_id}: props.path.points must be a list of at "
              f"least 2 [x, y] points (path-points audit, post-E8 "
              f"fix build)", check_id='validator.mapshot_path_points')
        return
    lo, hi = -margin, 1 + margin
    for i, p in enumerate(points):
        if not (isinstance(p, (list, tuple)) and len(p) == 2 and all(
                isinstance(c, (int, float)) and not isinstance(c, bool)
                for c in p)):
            v.add(f"{shot_id}: path point {i} {p!r} is not an "
                  f"[x, y] pair of numbers (path-points audit, "
                  f"post-E8 fix build)", check_id='validator.mapshot_path_points')
            continue
        if not (lo <= p[0] <= hi and lo <= p[1] <= hi):
            v.add(f"{shot_id}: path point {i} ({p[0]}, {p[1]}) lies "
                  f"outside the unit square extended by the "
                  f"contract-declared margin {margin} "
                  f"(contracts.json MapShot.path_points_margin) — "
                  f"the route would draw off the map (path-points "
                  f"audit, post-E8 fix build; R6-F10)", check_id='validator.mapshot_path_points')


def check_contract_fields(v, shot: dict, sid: str, tpl: str,
                          props: dict, contracts: dict):
    c = (contracts.get("templates") or {}).get(tpl)
    if c is None:
        v.add(f"{sid}: template {tpl} declares no contract in "
              f"src/contracts.json — an uncontracted template is "
              f"outside the tested envelope (stability build)", check_id='validator.template_contracts')
        return
    for f in contracts.get("shot_required_fields", []):
        if shot.get(f) is None:
            v.add(f"{sid}: {tpl} contract requires shot field "
                  f"{f!r} — the tested envelope is complete data, "
                  f"not defaults (stability build)", check_id='validator.template_contracts')
    for p in c.get("required_props", []):
        if props.get(p) is None:
            v.add(f"{sid}: {tpl} contract requires props.{p} — "
                  f"the layout engine throws on its absence at "
                  f"render time; the envelope rejects it here "
                  f"(stability build)", check_id='validator.template_contracts')
    for group in c.get("required_props_any", []):
        if not any(props.get(p) is not None for p in group):
            v.add(f"{sid}: {tpl} contract requires one of "
                  f"{['props.' + p for p in group]} — "
                  f"the layout engine throws on their absence at "
                  f"render time; the envelope rejects it here "
                  f"(scene-as-event compare mode)",
                  check_id='validator.template_contracts')
    # Deleted classes (owner 2026-12-14): floating icons and
    # 'dials' diagrams are decoration, not motion; a 2-node
    # hero diagram is two boxes with an arrow. Layout rejects
    # them at render; the validator refuses them here first.
    if props.get("icons") is not None:
        v.add(f"{sid}: props.icons is deleted — floating icons "
              f"are decoration, not motion; rebuild as a "
              f"connected diagram (>=3 nodes, complete edges), "
              f"a chart/map/number comparison, or the real "
              f"named asset",
              check_id='validator.template_contracts')
    _dg = props.get("diagram")
    if isinstance(_dg, dict) and _dg.get("layout") is not None:
        if _dg.get("layout") == "dials":
            v.add(f"{sid}: diagram.layout 'dials' is deleted — "
                  f"qualitative dials are decoration, not a "
                  f"mechanism; use loop/chain/web with >=3 "
                  f"connected nodes",
                  check_id='validator.template_contracts')
        elif len(_dg.get("nodes") or []) < 3:
            v.add(f"{sid}: hero diagram has "
                  f"{len(_dg.get('nodes') or [])} nodes — a "
                  f"2-node chain is two boxes with an arrow, "
                  f"not a mechanism; >=3 connected nodes "
                  f"required",
                  check_id='validator.template_contracts')
    asset_c = c.get("asset") or {}
    has_asset = bool(shot.get("asset_id")
                     or (shot.get("asset") or {}).get("file"))
    if not has_asset and tpl == "KineticStatement" and not props.get("diagram"):
        v.add(f"{sid}: KineticStatement without asset requires props.diagram "
              f"(asset-free only as a designed event scene, never a black slide)",
              check_id='validator.template_contracts')
    if not has_asset and tpl in ("NumberCard", "NumberCard2") and not props.get("compare") and not (props.get("value") or {}).get("anchors") and not (props.get("value") or {}).get("text"):
        v.add(f"{sid}: {tpl} without asset requires props.compare "
              f"(asset-free only as a comparison or counting-number event)",
              check_id='validator.template_contracts')
    if asset_c.get("required") and not has_asset:
        v.add(f"{sid}: {tpl} contract requires an asset "
              f"(stability build)", check_id='validator.template_contracts')
    if has_asset and asset_c.get("focal_required") \
            and props.get("focal") is None:
        v.add(f"{sid}: {tpl} contract requires a recorded "
              f"props.focal for its photo backing — a cover crop "
              f"with no recorded focal point is outside the "
              f"tested envelope (stability build; the E7_29 "
              f"headless-portrait class)", check_id='focal_face.contract_focal_required')


def check_contract_aspect(v, sid: str, tpl: str, props: dict,
                          entry: dict, contracts: dict, assets_dir,
                          synthetic: bool = False):
    c = (contracts.get("templates") or {}).get(tpl) or {}
    asset_c = c.get("asset") or {}
    amin, amax = asset_c.get("aspect_min"), asset_c.get("aspect_max")
    if amin is None or amax is None or not entry:
        return
    aspect = None
    source = None
    if tpl == "DocPage" and "docAspect" in props:
        da = props["docAspect"]
        if isinstance(da, bool) \
                or not isinstance(da, (int, float)):
            # v2.9 (harvest-7 audit-5 B-F5): a non-numeric
            # docAspect used to skip this check silently while
            # the renderer coerced it (the string "6" rendered
            # a 6.0-aspect page). Name it.
            v.add(f"{sid}: props.docAspect must be a number, "
                  f"got {da!r} — a non-numeric value skips the "
                  f"aspect checks here and is coerced by the "
                  f"renderer (v2.9, harvest-7 audit-5 B-F5)", check_id='validator.contract_aspect_envelope')
        else:
            aspect, source = float(da), "props.docAspect"
            # The declared aspect must be the asset's REAL
            # aspect (B-F5): a wrong value passed the envelope
            # while the page rendered stretched. Synthetic
            # pools (the edge grid's generated stand-ins, whose
            # file aspect is arbitrary) are exempt from the
            # comparison — the envelope check above still runs.
            real = None
            if synthetic:
                real = aspect
            elif entry.get("width") and entry.get("height"):
                real = entry["width"] / entry["height"]
            elif assets_dir:
                try:
                    from PIL import Image
                    with Image.open(Path(assets_dir)
                                    / entry.get("file", "")) as im:
                        real = im.size[0] / im.size[1]
                except Exception:
                    real = None
                    # v2.11 (Class M1, F-35): the declared-vs-
                    # real aspect comparison could not run —
                    # INCOMPLETE, not a silent skip.
                    v.add_incomplete(
                        f"{sid}: docAspect could not be "
                        f"compared against the asset's real "
                        f"aspect — the asset file "
                        f"{entry.get('file', '')!r} could not "
                        f"be opened (v2.11, Class M1, F-35)", check_id='validator.contract_aspect_envelope')
            if real is not None \
                    and abs(aspect - real) > max(0.01, 0.015 * real):
                v.add(f"{sid}: props.docAspect {aspect:.3f} does "
                      f"not match the asset's real aspect "
                      f"{real:.3f} — the page would render "
                      f"stretched or squashed (v2.9, harvest-7 "
                      f"audit-5 B-F5)", check_id='validator.contract_aspect_envelope')
    elif entry.get("width") and entry.get("height"):
        aspect = entry["width"] / entry["height"]
        source = "the pool record's width/height"
    elif assets_dir:
        try:
            from PIL import Image
            with Image.open(Path(assets_dir)
                            / entry.get("file", "")) as im:
                aspect = im.size[0] / im.size[1]
            source = "the asset file"
        except Exception:
            aspect = None  # unmeasurable here — nothing recorded
            # to check against; the focal/face audits keep their
            # own fail-closed read of the same file
            # v2.11 (Class M1, F-35): that other read does not
            # rescue THIS check — the contract-aspect envelope
            # did not run for this shot, and the run says so.
            v.add_incomplete(
                f"{sid}: contract aspect could not be "
                f"measured — the asset file "
                f"{entry.get('file', '')!r} could not be "
                f"opened, so the envelope check did not run "
                f"(v2.11, Class M1, F-35)", check_id='validator.contract_aspect_envelope')
    if aspect is not None and not (amin <= aspect <= amax):
        v.add(f"{sid}: {tpl} asset aspect {aspect:.3f} (from "
              f"{source}) is outside the contract envelope "
              f"[{amin}, {amax}] — an asset shape the edge grid "
              f"never exercised (stability build)", check_id='validator.contract_aspect_envelope')


def words(text: str) -> int:
    # THE shared D6 word definition (v2.7; harvest-5 F3/F28,
    # harvest-6 RT-10/RT-12): identical in this validator,
    # window_gates.word_count and layout.mjs wordCount — a
    # validator PASS must mean the builder computes the same
    # reading time. Rules: U+FEFF is a separator (JS /\s+/ splits
    # on it; Python str.split() does not — RT-10); a token with no
    # letter or digit is punctuation, not a word (a standalone
    # dash counts 0); slash-joined compounds price as their
    # readable parts (RT-12); each part prices by LENGTH, not by
    # token count — ceil(chars / 12) units, minimum 1 — so a
    # 62-char URL or a 45-char word is not "one word" of reading
    # time (F3/F28). Ordinary words (<= 12 chars) count 1, exactly
    # as before.
    # v2.9 (harvest-7 audit-5 D-6): tokenize on the JS \s set
    # exactly (str.split() also splits U+0085 / U+001C–U+001F,
    # which JS does not), test letter/digit by Unicode
    # category (\p{L}\p{N}), and price length in UTF-16 code
    # units (JS .length) — the three points where the Python
    # copies diverged from layout.mjs wordCount.
    total = 0
    for tok in _JS_WS_SPLIT.split((text or "").replace(
            "\ufeff", " ")):
        for part in tok.split("/"):
            if any(_unicodedata.category(c)[0] in "LN"
                   for c in part):
                units = len(part.encode(
                    "utf-16-le", "surrogatepass")) // 2
                total += max(1, -(-units // 12))
    return total


# ---- value <-> valueText binding (v2.6, red-team G3) ---------
# A faithful Python port of src/format.mjs's parseDeclaredText /
# countDecimals / formatCountValue / valueTextConsistent — the
# builder's binding (layout.mjs assertValueText): wherever a
# datum declares BOTH a numeric value and a display text, the
# shared formatter must reproduce the text's numeric core from
# the value at the text's own decimals and a power-of-1000
# scale. The validator used to lack the check entirely, so a
# chart could declare value 2.7 and draw "$2.8M" through a
# validator PASS. (Port note: Python's format() rounds
# half-to-even where JS toLocaleString rounds half-up — the
# two can differ only when the scaled value is an exact .5 at
# the declared decimals, a shape chart data does not carry;
# E8/E9's full chart corpora pass this port unchanged.)
_DECLARED_RE = _re.compile(r"^(\D*)([-\d,]+(?:\.\d+)?)(.*)$",
                           _re.DOTALL)


def parse_declared_text(text):
    m = _DECLARED_RE.match(str(text))
    if not m:
        return None
    return m.group(1), m.group(2), m.group(3)


def _format_count(value: float, decimals: int) -> str:
    return f"{value:,.{decimals}f}"


def value_text_consistent(value, text) -> bool:
    if not isinstance(value, (int, float)) \
            or isinstance(value, bool):
        return False
    p = parse_declared_text(text)
    if p is None:
        return False
    prefix, numeric, _suffix = p
    dm = _re.search(r"\.(\d+)", numeric)
    decimals = len(dm.group(1)) if dm else 0
    if value < 0 and "-" not in prefix \
            and not numeric.startswith("-"):
        return False
    return any(
        _format_count(abs(value) * 10 ** e, decimals) == numeric
        for e in (0, 3, 6, 9, 12, -3, -6, -9, -12))


def check_value_text_binding(v, shot_id, props):
    """Walk the shot's props; every dict carrying a numeric
    value with a valueText (or a before/after pair with its
    Text) must satisfy the formatter binding — the same shapes
    layout.mjs asserts, found by structure rather than by
    re-enumerating every template's data layout here."""
    def walk(node, path):
        if isinstance(node, dict):
            for num_key, txt_key in (("value", "valueText"),
                                     ("before", "beforeText"),
                                     ("after", "afterText")):
                num, txt = node.get(num_key), node.get(txt_key)
                if isinstance(num, (int, float)) \
                        and not isinstance(num, bool) \
                        and isinstance(txt, str) \
                        and not value_text_consistent(num, txt):
                    v.add(
                        f"{shot_id}: {path}{txt_key} {txt!r} does "
                        f"not render its value {num} — the shared "
                        f"formatter (src/format.mjs) cannot "
                        f"reproduce the declared text from the "
                        f"value (value↔valueText binding)", check_id='validator.value_valuetext_binding')
            for k, val in node.items():
                walk(val, f"{path}{k}.")
        elif isinstance(node, list):
            for i, val in enumerate(node):
                walk(val, f"{path}[{i}].")

    walk(props, "")


# WS3 honest producer (lean-contract migration,
# 2026-12-10): every finding carries the registry
# check_id attached AT THE CALL SITE and an emitter-set
# structural kind; the verdict for every registry id
# this validator owns is emitted (PASS / FAIL /
# INCOMPLETE / NOT_APPLICABLE), a check that never ran
# reads INCOMPLETE, and an unmapped finding fails the
# producer closed, named. Message text never steers a
# verdict (K2/K3/K5).
VALIDATOR_CHECK_IDS = (
    'validator.input_load',
    'validator.episode_identity',
    'validator.licence_allowlist',
    'validator.claim_value_binding',
    'validator.claim_coverage',
    'validator.banned_claims_scan',
    'validator.duplicate_claim_ids',
    'validator.narration_binding',
    'validator.text_fidelity',
    'validator.narration_coverage_tiling',
    'validator.duplicate_unknown_references',
    'validator.template_contracts',
    'validator.contract_aspect_envelope',
    'validator.barchart_ban_superseded',
    'validator.motion_checklist',
    'validator.mechanism_bindings',
    'validator.value_valuetext_binding',
    'validator.display_precision',
    'validator.mandatory_by_condition',
    'validator.s6_plate_over_numeric',
    'validator.dual_resolution',
    'validator.rendered_string_audit',
    'validator.asset_existence',
    'validator.asset_binding_audit',
    'validator.real_backing_rule',
    'validator.credit_checks',
    'validator.document_content_policy',
    'validator.docpage_band_derivation',
    'validator.mapshot_path_points',
    'validator.camera_limits',
    'validator.template_caps_totals',
    'validator.endcard_position',
    'validator.first_reveal_offset',
    'validator.complexity_budgets',
    'focal_face.focal_range_shape',
    'focal_face.mapshot_dead_focal',
    'focal_face.face_box_shape',
    'focal_face.face_box_shape_mandate',
    'focal_face.face_in_frame',
    'focal_face.eye_top_containment',
    'focal_face.focal_face_proximity',
    'focal_face.scoped_face_box_mandate',
    'focal_face.contract_focal_required',
)


class Violations:
    def __init__(self):
        self.findings = []    # {check_id, kind, text}
        # v2.10 (harvest-8 M1): checks that could not run at
        # all. An incomplete is NOT a violation — the data may
        # be fine — but a run with incompletes is not a PASS:
        # it exits non-zero and says so under its own heading,
        # so a skipped check can never again read as a pass.
        self.incomplete_findings = []
        self._ran = set()
        self._crashed = set()
        self._not_applicable = set()
        self._current = None

    @property
    def items(self):
        return [f["text"] for f in self.findings]

    @property
    def incomplete(self):
        return [f["text"] for f in self.incomplete_findings]

    def _resolve(self, check_id):
        return check_id if check_id is not None \
            else self._current

    def add(self, msg, check_id=None, kind="blocking"):
        self.findings.append({
            "check_id": self._resolve(check_id),
            "kind": kind, "text": msg})

    def add_incomplete(self, msg, check_id=None):
        self.incomplete_findings.append({
            "check_id": self._resolve(check_id),
            "kind": "incomplete", "text": msg})

    def ran(self, check_id):
        """Mark a check as having judged content."""
        self._ran.add(check_id)

    def not_applicable(self, check_id):
        """Mark a check era-/scope-inapplicable this run —
        recorded as NOT_APPLICABLE, never silently absent."""
        self._not_applicable.add(check_id)

    def check(self, check_id):
        """Context manager around one check's execution:
        marks it ran; a crash inside marks it crashed
        (verdict INCOMPLETE) and re-raises — the checks
        after it never ran and read INCOMPLETE too (K2)."""
        outer = self

        class _Ctx:
            def __enter__(self):
                outer._ran.add(check_id)
                self._prev = outer._current
                outer._current = check_id
                return outer

            def __exit__(self, exc_type, exc, tb):
                outer._current = self._prev
                if exc_type is not None:
                    outer._crashed.add(check_id)
                return False

        return _Ctx()

    def unmapped(self):
        """Findings with no call-site check_id — the
        producer fails closed naming them."""
        return [f["text"] for f in
                self.findings + self.incomplete_findings
                if f["check_id"] is None]

    def verdicts(self):
        """One verdict per owned registry id. FAIL when a
        finding names it; INCOMPLETE when it crashed, was
        incomplete, or never ran; NOT_APPLICABLE when
        marked so and clean; PASS only when it ran clean.
        Count equality: the map's keys are exactly
        VALIDATOR_CHECK_IDS."""
        failed = {f["check_id"] for f in self.findings}
        incomplete = {f["check_id"]
                      for f in self.incomplete_findings}
        out = {}
        for rid in VALIDATOR_CHECK_IDS:
            if rid in failed:
                out[rid] = "FAIL"
            elif rid in incomplete or rid in self._crashed \
                    or (rid not in self._ran
                        and rid not in self._not_applicable):
                out[rid] = "INCOMPLETE"
            elif rid in self._not_applicable:
                out[rid] = "NOT_APPLICABLE"
            else:
                out[rid] = "PASS"
        return out

    def verdicts_doc(self):
        return {
            "kind": "validator_verdicts",
            "schema": 1,
            # Packet binding (red-team landed 1): set by
            # main() from the actual inputs; release_check
            # refuses a document whose binding does not
            # equal the release record's.
            "episode": getattr(self, "_binding_episode",
                               None),
            "inputs_sha256": getattr(
                self, "_binding_inputs_sha256", None),
            "tool_commit": getattr(
                self, "_binding_tool_commit", None),
            "verdicts": self.verdicts(),
            "findings": self.findings,
            "incomplete": self.incomplete_findings,
            "unmapped": self.unmapped(),
        }

    def __bool__(self):
        return bool(self.findings)


def check_chart_window(v: Violations, shot_id: str, chart, duration: float, limits: dict):
    """The chart draw window, held to the text-window discipline:
    sane bounds, the chart lives at least the D6 floor, and the
    completed chart rests >= the static-first minimum."""
    if chart is None:
        v.add(f"{shot_id}: chart template missing its chart/flow props", check_id='validator.template_caps_totals')
        return
    reveal = chart.get("reveal") or []
    out = chart.get("out")
    if len(reveal) != 2 or out is None:
        v.add(f"{shot_id}: chart missing reveal/out window", check_id='validator.template_caps_totals')
        return
    rs, re_ = reveal
    if not (0 <= rs < re_ <= out <= duration + 1e-6):
        v.add(f"{shot_id}: chart window reveal={reveal} out={out} outside shot duration {duration}", check_id='validator.template_caps_totals')
        return
    lim_g = limits["global"]
    if out - rs < lim_g["min_hold_s"] - 1e-6:
        v.add(f"{shot_id}: chart lives {out - rs:.2f}s < {lim_g['min_hold_s']}s floor", check_id='validator.template_caps_totals')
    sf = (limits.get("complexity") or {}).get("static_first_min_complete_s", 0.3)
    if out - re_ < sf - 1e-6:
        v.add(f"{shot_id}: completed chart rests {out - re_:.2f}s < static-first minimum {sf}s", check_id='validator.template_caps_totals')


# ------------------------------------------------------------------
# Lab template-fix programme, Stage 1 — VALIDATOR side
# (fix-design v2, amendments A1/A2/A3/A4/A7/A10/A12 + the S6 gate;
# docs/ledger/task/lab-screen-2026-12/build/fix-design-v2.md).
#
# Mechanism constants were NAMED CODE CONSTANTS here under
# A15's sequencing and were PROMOTED into limits.json (the
# "mech" section) at the E14 episode boundary (2026-12-04,
# docs/DECISIONS.md): the names below are loaded from the
# gated file — the same default path the CLI loads — and
# main() rebinds them from the --limits file it actually
# loaded. A limits file without the section is a hard error,
# never a silent default. The word-sync late tolerance is NOT
# one of them — it is read from the loaded deliverable spec
# (_spec["word_sync"]["late_tolerance_s"]) and passed in.
#
# Data model (coordinator-fixed): a chart payload element may
# carry a MECHANISM BINDING — cue (str), anchor (str, a verbatim
# word span inside that cue's text), anchor_onset_s (float,
# shot-relative seconds, builder-resolved from the sealed
# alignment), reveal ([startS, endS], shot-relative). An element
# carrying ANY of the four fields is a bound element and must
# carry ALL of them. Elements carrying none are legacy and are
# untouched by the mechanism checks (A3/A4/A7/S6 bind by their
# own rules).
# ------------------------------------------------------------------
import hashlib as _hashlib
import shutil as _shutil
import subprocess as _subprocess
import tempfile as _tempfile
from decimal import Decimal as _Decimal

import number_normalizer as _nn

def _load_mech_constants(limits_path):
    doc = json.loads(Path(limits_path).read_text())
    mech = doc.get("mech")
    if not isinstance(mech, dict):
        raise SystemExit(
            f"validate_shotlist: {limits_path} carries no 'mech' "
            "section — the A15 mechanism constants are unpromoted "
            "(fix-design v2, A15)")
    return mech


_MECH = _load_mech_constants(
    Path(__file__).resolve().parent.parent / "src" / "limits.json")
MECH_EARLY_TOL_S = _MECH["early_tol_s"]
MECH_DRAW_CAP_S = _MECH["draw_cap_s"]
MECH_MIN_REVEAL_S = _MECH["min_reveal_s"]
MECH_TAIL_MAX_S = _MECH["tail_max_s"]
MECH_FREEZE_MAX_S = _MECH["freeze_max_s"]
MECH_SHOT_LATENESS_BUDGET_S = _MECH["shot_lateness_budget_s"]
MECH_ELEMENTS_PER_CUE_CAP = _MECH["elements_per_cue_cap"]

_BINDING_FIELDS = ("cue", "anchor", "anchor_onset_s", "reveal")

# A3: superseded-name table — original name -> (successor name,
# from_episode). Initially EMPTY: Stage 2 populates it as each
# successor is admitted. Sealed packets below the from-episode
# replay untouched (the E13+ BarChart ban pattern).
SUPERSEDED_TEMPLATES = {"MoneyFlow": ("MoneyFlow2", 14),
                        "DualLineChart": ("DualLineChart2", 14),
                        "TimelineChart": ("TimelineChart2", 14),
                        "ShareDonut": ("ShareDonut2", 14),
                        "UnitGrid": ("UnitGrid2", 14),
                        "SlopeChart": ("SlopeChart2", 14),
                        "TimeBreakdown": ("TimeBreakdown2", 14),
                        "WaterfallChart": ("WaterfallChart2", 14)}

# Successor -> original, for the limits aliasing below: a
# successor resolves its limits from its original's entry
# (limits.json is not edited mid-programme; A15 promotion at
# the E14 boundary). One entry per landed successor, mirroring
# src/layout.mjs SUCCESSOR_BASE.
SUCCESSOR_BASE = {"MoneyFlow2": "MoneyFlow",
                  "DualLineChart2": "DualLineChart",
                  "TimelineChart2": "TimelineChart",
                  "ShareDonut2": "ShareDonut",
                  "UnitGrid2": "UnitGrid",
                  "SlopeChart2": "SlopeChart",
                  "TimeBreakdown2": "TimeBreakdown",
                  "WaterfallChart2": "WaterfallChart",
                  "NumberCard2": "NumberCard"}

SUCCESSOR_TEMPLATES = {"MoneyFlow2", "DualLineChart2",
                       "TimelineChart2", "ShareDonut2",
                       "UnitGrid2", "SlopeChart2",
                       "TimeBreakdown2", "WaterfallChart2",
                       "NumberCard2"}
# Templates whose asset is a real-image backing for the
# first-reveal rule (a shot on a real image is never empty).
# Every chart name belongs here, successors included — the
# Stage-2 landings initially missed the six new names in
# this list (found at the lab-2 screen, 2026-12-03: their
# shots were refused as matte-backed empty shots). The
# validator negative tests pin SUCCESSOR_TEMPLATES as a
# subset of this set.
REAL_IMAGE_TEMPLATES = {
    "PhotoFull", "PhotoCard", "DocPage", "MapShot",
    "NumberCard", "NumberCard2", "KineticStatement", "QuoteCard",
    "MoneyFlow", "MoneyFlow2", "BarChart", "LineChart",
    "DualLineChart", "DualLineChart2", "WaterfallChart",
    "WaterfallChart2", "SlopeChart", "SlopeChart2",
    "AreaCompare", "ShareDonut", "ShareDonut2",
    "TimeBreakdown", "TimeBreakdown2", "UnitGrid",
    "UnitGrid2", "TimelineChart", "TimelineChart2",
    "AnimatedLineChart", "HeroObject"}

# Templates whose layout dispatch calls chartScaffold with
# caption: true (src/layout.mjs: AreaCompare and UnitGrid) —
# the A7 dual-resolution envelope protects this caption path.
CAPTION_SCAFFOLD_TEMPLATES = {"UnitGrid", "UnitGrid2", "AreaCompare"}

_DIRECTION_POS = {"rose", "grew", "increased", "climbed", "gained"}
_DIRECTION_NEG = {"fell", "shrank", "decreased", "dropped", "lost"}
_DEICTIC_WORDS = {"this", "that", "these", "those", "one",
                  "other", "it"}

_TOTALS_FAMILY = {"MoneyFlow", "ShareDonut", "TimeBreakdown",
                  "WaterfallChart"}


def _shot_cue_ids(shot):
    nar = shot.get("narration") or {}
    return nar.get("cue_ids") or \
        ([nar["cue_id"]] if nar.get("cue_id") else [])


def _chart_prop(shot):
    """The shot's chart/flow prop dict (or None)."""
    props = shot.get("props") or {}
    if shot.get("template") in ("MoneyFlow", "MoneyFlow2"):
        prop = props.get("flow")
    else:
        prop = props.get("chart")
    return prop if isinstance(prop, dict) else None


def _payload_elements(prop):
    """Every payload element under a chart/flow prop, as
    (path, element) pairs. The prop root itself is never an
    element (it carries the chart's own reveal/out window);
    any nested dict is a candidate element."""
    out = []

    def walk(node, path, is_root):
        if isinstance(node, dict):
            if not is_root:
                out.append((path, node))
            for k, val in node.items():
                # A sync dict is binding metadata for its parent
                # element, never a payload element itself — walking
                # it judged every sync-bound timeline element as an
                # incomplete binding (E21 round 2). Diagram
                # step_anchors are the same class (cue/word/onset
                # metadata judged by the diagram-sync gate, not
                # mechanism elements; round 3 #16 whole-props
                # NumberCard walk).
                if k in ("sync", "step_anchors"):
                    continue
                walk(val, f"{path}.{k}" if path else k, False)
        elif isinstance(node, list):
            for i, val in enumerate(node):
                walk(val, f"{path}[{i}]", False)

    if isinstance(prop, dict):
        walk(prop, "", True)
    return out


def _bound_elements(prop, binding_specific=False):
    """The bound elements of a chart/flow prop: payload dicts
    carrying at least one mechanism-binding field. With
    binding_specific (NumberCard whole-props walk), a
    bare `reveal` does not make an element bound:
    reveal is ordinary NumberCard timing on every
    value/label, so only cue/anchor/anchor_onset_s —
    fields no unbound card carries — declare a
    mechanism binding there."""
    fields = ("cue", "anchor", "anchor_onset_s") \
        if binding_specific else _BINDING_FIELDS
    return [(p, e) for p, e in _payload_elements(prop)
            if any(f in e for f in fields)]


def _canon_stream(text):
    """The canonical spoken-form token stream of a text, via
    the file's existing _canon machinery (the same expansion
    check_text_fidelity aligns statements with)."""
    out = []
    for tok in str(text or "").split():
        out.extend(_canon(tok))
    return out


def _is_subsequence(needle, hay):
    if not needle:
        return False
    n = len(needle)
    return any(hay[i:i + n] == needle
               for i in range(len(hay) - n + 1))


def _anchor_numbers(anchor):
    """Every numeric value the anchor names, via
    tools/number_normalizer.py's canonical tokens (digit forms
    and number-words alike, scales folded), plus the raw digit
    tokens themselves.

    The abbreviated scale suffixes are expanded FIRST
    (the round-3 P2 expansion, shared with the banned
    scan): canonical_tokens tokenises '$65M' as
    ['num<65>', 'm'] — the suffix never folds — so a row
    stating '$65M' yielded only the mantissa 65 and the
    scale-blind matcher of verification item 6's
    predecessor papered over it by trying every scale.
    With the expansion, '$65M' yields 65000000 (folded)
    AND 65 (the raw mantissa, which the corrected-row
    refusal deliberately also matches — fail closed)."""
    text = _re.sub(r"(\d(?:\.\d+)?)\s*([mkb])\b",
                   lambda m: f"{m.group(1)} "
                             f"{_ABBREV_SCALES[m.group(2).lower()]}",
                   str(anchor or ""), flags=_re.I)
    vals = []
    try:
        res = _nn.canonical_tokens(text)
        for tok in res.tokens:
            if tok.startswith("num<") and tok.endswith(">"):
                try:
                    vals.append(float(_Decimal(tok[4:-1])))
                except Exception:
                    pass
    except Exception:
        pass
    for m in _re.finditer(r"\$?\d[\d,]*(?:\.\d+)?", text):
        try:
            vals.append(float(m.group(0).lstrip("$")
                              .replace(",", "")))
        except ValueError:
            pass
    return vals


def _value_text_decimals(text):
    p = parse_declared_text(text) if isinstance(text, str) \
        else None
    if p is None:
        return 0
    dm = _re.search(r"\.(\d+)", p[1])
    return len(dm.group(1)) if dm else 0


#: The scale a valueText's unit declares (verification
#: round 2, item 6). A $-prefix is currency, not a unit;
#: '%' and 'x' are unitless (scale 1) but still a unit —
#: a percent display never binds a money row, because
#: the row's stated value is the full figure, not the
#: display's core.
_ANCHOR_UNIT_SCALES = {"": 1.0, "%": 1.0, "X": 1.0,
                       "K": 1e3, "THOUSAND": 1e3,
                       "M": 1e6, "MILLION": 1e6,
                       "B": 1e9, "BILLION": 1e9}


def _numeric_anchor_match(value, value_text, anchor_vals):
    """The anchor must name the element's value AT THE
    SCALE ITS OWN DISPLAY DECLARES (verification round 2,
    item 6). The matcher this replaces tried every
    power-of-1000 scale, so '$41.3B', '41.3%' and
    '$41,340' all 'bound' to the $41,340,181 row: unit
    and magnitude were modelled nowhere. Now the display
    is read at the scale its valueText declares — core ×
    unit scale, tolerance = the display's own precision
    at that scale — and a candidate binds only when it
    equals that base value. '$41.3M' still binds
    $41,340,181 (a rounding at coarser precision in the
    SAME unit and magnitude); '$41.3B' and '41.3%' do
    not. With no valueText the value stands at its own
    precision — a bare 41.3 never binds a millions row.
    The element's own value field must agree with its
    text's core (a value that disagrees with its declared
    text is judged by the value↔text binding and binds
    nothing here). A valueText whose unit is not a scale
    this system knows binds nothing (fail closed)."""
    if not isinstance(value, (int, float)) \
            or isinstance(value, bool):
        return False
    parsed = _parse_value_text(value_text)
    if parsed is not None:
        core, unit, dec = parsed
        scale = _ANCHOR_UNIT_SCALES.get(unit)
        if scale is None:
            return False
        if abs(float(value) - core) \
                > 0.51 * (10 ** (-dec)) + 1e-9:
            return False
        base = core * scale
        tol = 0.51 * (10 ** (-dec)) * scale + 1e-9
    elif value_text:
        return False
    else:
        base = float(value)
        tol = 0.51 + 1e-9
    return any(abs(av - base) <= tol for av in anchor_vals)


def check_mechanism_bindings(v, shot, cues, late_tol,
                             seen_anchors=None):
    """A1/A2/A12: mechanism bindings on one shot's chart/flow
    payload elements. `seen_anchors` is the shotlist-wide
    exclusivity map {(cue_id, anchor token tuple): (sid, path)}
    shared across shots by the caller; a per-shot call without
    one still enforces exclusivity within the shot."""
    sid = shot.get("shot_id")
    tpl = shot.get("template")
    if tpl not in CHART_TEMPLATES and tpl not in SUCCESSOR_TEMPLATES \
            and tpl not in NUMBERCARD_TEMPLATES:
        return
    # NumberCard family: the binding elements live in
    # the whole props (props.value / compare items),
    # not under props.chart/flow — reading only
    # _chart_prop returned None and the core
    # mechanism_bindings verdict judged nothing
    # (CodeRabbit round 3 #16).
    if tpl in NUMBERCARD_TEMPLATES:
        prop = shot.get("props") or {}
    else:
        prop = _chart_prop(shot)
    if prop is None:
        return
    if seen_anchors is None:
        seen_anchors = {}
    shot_cues = _shot_cue_ids(shot)
    shot_start = shot.get("start") or 0.0
    duration = shot.get("duration_s") or 0.0
    bound = _bound_elements(
        prop, binding_specific=tpl in NUMBERCARD_TEMPLATES)
    valid = []  # (element, cue_id, cue, onset, r_start, r_end)
    per_cue = {}
    for path, el in bound:
        label = f"{sid}: element {path}"
        present = [f for f in _BINDING_FIELDS if f in el]
        if len(present) != len(_BINDING_FIELDS):
            v.add(f"{label}: LABFIX-A1 incomplete-binding: a bound "
                  f"element must carry ALL of cue/anchor/"
                  f"anchor_onset_s/reveal — it carries only "
                  f"{present} (fix-design v2, A1)", check_id='validator.mechanism_bindings')
            continue
        cue_id, anchor = el.get("cue"), el.get("anchor")
        onset, reveal = el.get("anchor_onset_s"), el.get("reveal")
        if not isinstance(cue_id, str) \
                or not isinstance(anchor, str) \
                or not isinstance(onset, (int, float)) \
                or isinstance(onset, bool) \
                or not (isinstance(reveal, (list, tuple))
                        and len(reveal) == 2
                        and all(isinstance(x, (int, float))
                                and not isinstance(x, bool)
                                for x in reveal)) \
                or not float(reveal[1]) > float(reveal[0]):
            v.add(f"{label}: LABFIX-A1 incomplete-binding: binding "
                  f"fields have the wrong shape — cue/anchor must "
                  f"be strings, anchor_onset_s a number, reveal a "
                  f"[start, end] pair with end > start "
                  f"(fix-design v2, A1)", check_id='validator.mechanism_bindings')
            continue
        onset = float(onset)
        r_start, r_end = float(reveal[0]), float(reveal[1])
        if cue_id not in shot_cues or cue_id not in cues:
            v.add(f"{label}: LABFIX-A1 unknown-cue: binding names "
                  f"cue {cue_id!r}, which is not one of this "
                  f"shot's narration cues {shot_cues} with a "
                  f"recorded span (fix-design v2, A1)", check_id='validator.mechanism_bindings')
            continue
        cue = cues[cue_id]
        # A1 deictic rejection: an anchor with no non-deictic
        # content word names nothing and cannot bind.
        anchor_alpha = _re.findall(r"[a-z']+",
                                   anchor.lower())
        content = _content_words(anchor) - _DEICTIC_WORDS
        if not content and any(t in _DEICTIC_WORDS
                               for t in anchor_alpha):
            v.add(f"{label}: LABFIX-A1 anchor-deictic: anchor "
                  f"{anchor!r} is deictic only — narration for a "
                  f"mechanism element must name what it shows; a "
                  f"deictic span is unanchorable (fix-design v2, "
                  f"A1/ND-27)", check_id='validator.mechanism_bindings')
            continue
        # A1 anchor subsequence: the anchor's canonical tokens
        # must appear, in order and contiguously, inside the
        # cue's canonical token stream.
        a_stream = _canon_stream(anchor)
        c_stream = _canon_stream(cue.get("text") or "")
        if not _is_subsequence(a_stream, c_stream):
            v.add(f"{label}: LABFIX-A1 anchor-not-in-cue: anchor "
                  f"{anchor!r} is not a word span of cue "
                  f"{cue_id}'s locked text (fix-design v2, A1)", check_id='validator.mechanism_bindings')
            continue
        # A1 exclusivity: one (cue, anchor) keys ONE element in
        # the whole shotlist.
        key = (cue_id, tuple(a_stream))
        if key in seen_anchors:
            prev_sid, prev_path = seen_anchors[key]
            v.add(f"{label}: LABFIX-A1 anchor-not-exclusive: "
                  f"anchor {anchor!r} on cue {cue_id} already "
                  f"keys the element at {prev_sid} {prev_path} — "
                  f"an anchor span may key exactly one element "
                  f"in the shotlist (fix-design v2, A1/ND-21)", check_id='validator.mechanism_bindings')
        else:
            seen_anchors[key] = (sid, path)
        # A1 numeric / label correspondence.
        value = el.get("value")
        value_text = el.get("valueText")
        if value is None \
                and isinstance(el.get("highlighted"), (int, float)) \
                and not isinstance(el.get("highlighted"), bool) \
                and isinstance(el.get("countText"), str):
            # UnitGrid state shape: the state's number is its
            # highlighted count and its displayed text is its
            # countText — a numeric element in every respect
            # except the field names. Without this, no bound
            # UnitGrid2 state could ever pass correspondence
            # (found at the lab-2 authoring desk, 2026-12-03).
            value = el.get("highlighted")
            value_text = el.get("countText")
        if tpl in NUMBERCARD_TEMPLATES and not (
                isinstance(value, (int, float))
                and not isinstance(value, bool)):
            # The NumberCard renderer's display field is
            # text (props.value.text), not value/valueText:
            # normalize through the same text-aware reader
            # the claim binding uses, so matching text
            # passes and mismatched text fails numerically
            # instead of falling to the label branch
            # (CodeRabbit 6430690138).
            _disp_value, _disp_text = \
                _element_display_number(el)
            if _disp_value is not None:
                value, value_text = _disp_value, _disp_text
        if isinstance(value, (int, float)) \
                and not isinstance(value, bool):
            if not _numeric_anchor_match(
                    value, value_text,
                    _anchor_numbers(anchor)):
                v.add(f"{label}: LABFIX-A1 anchor-numeric-mismatch: "
                      f"anchor {anchor!r} names no number that "
                      f"normalizes to the element's value "
                      f"{value} (tools/number_normalizer.py) — "
                      f"the element is bound to the wrong words "
                      f"(fix-design v2, A1)", check_id='validator.mechanism_bindings')
        else:
            el_label = el.get("label") or el.get("name") \
                or el.get("text") or ""
            shared = _content_words(anchor) \
                & _content_words(str(el_label))
            if len(shared) < 2:
                v.add(f"{label}: LABFIX-A1 anchor-label-mismatch: "
                      f"anchor {anchor!r} shares fewer than 2 "
                      f"content words with the element's label "
                      f"{el_label!r} (fix-design v2, A1)", check_id='validator.mechanism_bindings')
        # A1 direction/sign: a direction word in the anchor and
        # a declared delta must agree in sign.
        delta = el.get("delta")
        if isinstance(delta, (int, float)) \
                and not isinstance(delta, bool):
            words_in_anchor = set(anchor_alpha)
            pos = words_in_anchor & _DIRECTION_POS
            neg = words_in_anchor & _DIRECTION_NEG
            if (pos and delta <= 0) or (neg and delta >= 0):
                v.add(f"{label}: LABFIX-A1 anchor-sign-mismatch: "
                      f"anchor {anchor!r} carries a direction "
                      f"word but the element's delta is {delta} "
                      f"(fix-design v2, A1/ND-23)", check_id='validator.mechanism_bindings')
        valid.append((el, cue_id, cue, onset, r_start, r_end))
        per_cue.setdefault(cue_id, []).append(
            (r_start, r_end))
    # A12 elements-per-cue cap.
    for cue_id, spans in per_cue.items():
        if len(spans) > MECH_ELEMENTS_PER_CUE_CAP:
            v.add(f"{sid}: LABFIX-A12 elements-per-cue-cap: cue "
                  f"{cue_id} carries {len(spans)} bound elements "
                  f"> the cap of {MECH_ELEMENTS_PER_CUE_CAP} "
                  f"(fix-design v2, A12)", check_id='validator.mechanism_bindings')
    # A2 per-element timing + the group min-reveal.
    for el, cue_id, cue, onset, r_start, r_end in valid:
        cue_rel_start = cue["span_start"] - shot_start
        cue_rel_end = cue["span_end"] - shot_start
        if onset < cue_rel_start - 0.02 \
                or onset > cue_rel_end + 0.02:
            v.add(f"{sid}: LABFIX-A2 anchor-onset-outside-cue: "
                  f"element bound to cue {cue_id} declares "
                  f"anchor_onset_s {onset:.2f}s, outside the "
                  f"cue's shot-relative window "
                  f"[{cue_rel_start:.2f}, {cue_rel_end:.2f}] "
                  f"(fix-design v2, A2)", check_id='validator.mechanism_bindings')
        if r_start < onset - MECH_EARLY_TOL_S - 1e-9:
            v.add(f"{sid}: LABFIX-A2 reveal-early: element bound "
                  f"to cue {cue_id} starts at {r_start:.2f}s, "
                  f"more than MECH_EARLY_TOL_S "
                  f"({MECH_EARLY_TOL_S}s) before its anchor "
                  f"onset {onset:.2f}s (fix-design v2, A2)", check_id='validator.mechanism_bindings')
        if r_start > onset + late_tol + 1e-9:
            v.add(f"{sid}: LABFIX-A2 reveal-late: element bound "
                  f"to cue {cue_id} starts at {r_start:.2f}s, "
                  f"later than its anchor onset {onset:.2f}s + "
                  f"the word-sync late tolerance {late_tol}s — "
                  f"an element may not start at its cue's end "
                  f"(fix-design v2, A2)", check_id='validator.mechanism_bindings')
        if r_end - r_start > MECH_DRAW_CAP_S + 1e-9:
            v.add(f"{sid}: LABFIX-A2 draw-over-cap: element "
                  f"bound to cue {cue_id} draws over "
                  f"{r_end - r_start:.2f}s > MECH_DRAW_CAP_S "
                  f"({MECH_DRAW_CAP_S}s) (fix-design v2, A2)", check_id='validator.mechanism_bindings')
    for cue_id, spans in per_cue.items():
        if len(spans) == 1:
            draw = spans[0][1] - spans[0][0]
            if draw < MECH_MIN_REVEAL_S - 1e-9:
                v.add(f"{sid}: LABFIX-A12 draw-too-short: the "
                      f"element bound to cue {cue_id} draws in "
                      f"{draw:.2f}s < MECH_MIN_REVEAL_S "
                      f"({MECH_MIN_REVEAL_S}s) (fix-design v2, "
                      f"A12)", check_id='validator.mechanism_bindings')
        else:
            span = max(e for _, e in spans) \
                - min(s for s, _ in spans)
            if span < MECH_MIN_REVEAL_S - 1e-9:
                v.add(f"{sid}: LABFIX-A12 draw-too-short: the "
                      f"group of elements sharing cue {cue_id} "
                      f"spans {span:.2f}s < MECH_MIN_REVEAL_S "
                      f"({MECH_MIN_REVEAL_S}s) — the group is "
                      f"checked as one proof group (fix-design "
                      f"v2, A12)", check_id='validator.mechanism_bindings')
    # A2 per-shot lateness budget over element completion:
    # sum of max(0, reveal_end - cue_end) across bound elements.
    lateness = 0.0
    for el, cue_id, cue, onset, r_start, r_end in valid:
        lateness += max(0.0, r_end - (cue["span_end"]
                                      - shot_start))
    if lateness > MECH_SHOT_LATENESS_BUDGET_S + 1e-9:
        v.add(f"{sid}: LABFIX-A2 lateness-budget: bound elements "
              f"complete {lateness:.2f}s past their cue ends in "
              f"total > MECH_SHOT_LATENESS_BUDGET_S "
              f"({MECH_SHOT_LATENESS_BUDGET_S}s) (fix-design v2, "
              f"A2)", check_id='validator.mechanism_bindings')
    # A12 freeze / tail bounds (bound elements only).
    if valid:
        ordered = sorted(valid, key=lambda t: t[4])
        cue_spans_rel = [(cues[c]["span_start"] - shot_start,
                          cues[c]["span_end"] - shot_start)
                         for c in shot_cues if c in cues]
        for i in range(len(ordered) - 1):
            gap_start = ordered[i][5]
            gap_end = ordered[i + 1][4]
            gap = gap_end - gap_start
            if gap > MECH_FREEZE_MAX_S + 1e-9 and any(
                    min(gap_end, ce) - max(gap_start, cs) > 0
                    for cs, ce in cue_spans_rel):
                v.add(f"{sid}: LABFIX-A12 freeze-gap: a "
                      f"{gap:.2f}s interval with no element "
                      f"transition runs from {gap_start:.2f}s "
                      f"to {gap_end:.2f}s while narration is "
                      f"being spoken > MECH_FREEZE_MAX_S "
                      f"({MECH_FREEZE_MAX_S}s) (fix-design v2, "
                      f"A12/ND-28)", check_id='validator.mechanism_bindings')
        last_end = max(t[5] for t in valid)
        if duration - last_end > MECH_TAIL_MAX_S + 1e-9 and any(
                ce > last_end + MECH_TAIL_MAX_S
                for _, ce in cue_spans_rel):
            v.add(f"{sid}: LABFIX-A12 tail-freeze: the last "
                  f"bound element completes at {last_end:.2f}s "
                  f"and narration continues "
                  f"{duration - last_end:.2f}s beyond it with "
                  f"no later visual beat > MECH_TAIL_MAX_S "
                  f"({MECH_TAIL_MAX_S}s) (fix-design v2, A12)", check_id='validator.mechanism_bindings')


def check_superseded(v, shots, ep_num, table):
    """A3: a superseded original name is REFUSED for any
    shotlist whose episode number is at/after the successor's
    admission episode — the E13+ BarChart ban pattern, factored
    so tests can drive it with a synthetic table."""
    if ep_num is None or not table:
        return
    for s in shots:
        tpl = s.get("template")
        if tpl in table:
            successor, from_ep = table[tpl]
            if ep_num >= from_ep:
                v.add(f"{s.get('shot_id')}: LABFIX-A3 superseded: "
                      f"{tpl} is superseded by {successor} from "
                      f"episode {from_ep} — this shotlist is "
                      f"episode {ep_num}; use {successor} "
                      f"(fix-design v2, A3)", check_id='validator.barchart_ban_superseded')


# Motion mix (owner orders 2026-12-13, RULES S23/S24: commercial
# motion graphics always, every scene an event, ready templates
# reused when needed, decorative images banned). Demonstrated
# defect: E19/E20/E21 shotlists were 62%/61%/51% slideshow
# (KineticStatement/QuoteCard with no qualifying event, EndCard
# excluded; asset_mix.template_motion) while ready chart/map/
# diagram templates sat unused, and most E21 diagrams were
# two/three boxes whose edges did not connect the nodes — fake
# motion. From Episode 21 (unpublished, so it IS judged;
# closed episodes never are) slideshow shots may
# be at most 40% of non-EndCard shots. The count is
# asset_mix's ONE definition; a two-box/under-connected diagram
# counts as slideshow there, never as an event.
MOTION_MIX_FROM_EPISODE = 2  # era skip removed 2026-12-25: every quality check runs from E2
SLIDESHOW_CAP_PCT = 40.0


def check_motion_mix(v, shots, ep_num):
    if ep_num is None or ep_num < MOTION_MIX_FROM_EPISODE:
        return
    mix = _asset_mix.template_motion(shots)
    if mix["shots"] and mix["slideshow_pct"] > SLIDESHOW_CAP_PCT:
        v.add(f"motion mix: slideshow shots (KineticStatement/"
              f"QuoteCard with no qualifying event) are "
              f"{mix['slideshow_shots']} of {mix['shots']} "
              f"({mix['slideshow_pct']:.1f}%), over the "
              f"{SLIDESHOW_CAP_PCT:.0f}% cap from episode "
              f"{MOTION_MIX_FROM_EPISODE} — rebuild abstract lines "
              f"as diagrams/charts/maps/number comparisons from "
              f"the ready templates (docs/SCENE-AS-EVENT.md "
              f"inventory); a two-box or under-connected diagram "
              f"({mix['diagram_fake_shots']} here) is slideshow, "
              f"not motion (RULES S23/S24)",
              check_id='validator.template_contracts')
    for a, b in mix["near_duplicate_diagram_pairs"]:
        v.add(f"motion mix: consecutive diagrams {a} -> {b} "
              f"are near-duplicates (same layout, >=2/3 "
              f"shared node texts) — the same boxes again "
              f"is not a new event; rebuild one as a "
              f"photo/document/chart/number event",
              check_id='validator.template_contracts')
    if mix["shots"] and mix["text_on_matte_pct"] > SLIDESHOW_CAP_PCT:
        v.add(f"motion mix: text-on-matte shots (Kinetic/"
              f"Quote with no real asset) are "
              f"{mix['text_on_matte_shots']} of "
              f"{mix['shots']} ({mix['text_on_matte_pct']:.1f}%), "
              f"over the {SLIDESHOW_CAP_PCT:.0f}% cap — "
              f"words need a real backing or a diagram",
              check_id='validator.template_contracts')

# Template-diversity HARD gate (Phase 2 section 2, 2026-12-26;
# docs/RULES.md S24, operational copy and the data-to-template
# map in docs/STAGE_RULES.md, scene station). Demonstrated
# defect, measured on the sealed shotlists at the archive tags
# archive/e23-sealed .. archive/e28-sealed: KineticStatement was
# used 17-33 times per film (E25: 33 of 46 non-photo shots, E27:
# 26 of 30), NumberCard2 27 times in E24, TimelineChart2 17 times
# in E28, back-to-back KineticStatement pairs 2-11 per film, and
# E27 told a figure-heavy money story with only 2 animated
# templates (KineticStatement, NumberCard2). The slideshow cap
# (check_motion_mix) counts slideshow, not sameness, so one
# template repeated all film long passed it. Era key: Episode 29
# is the first episode opened after these rules; E1-E28 are
# closed (archive/eNN-sealed tags; catalogue scheduled/published)
# and closed packets are hash-only, never re-judged — the same
# era pattern as MOTION_MIX_FROM_EPISODE. check_id
# validator.template_contracts (core, design_framing) — the
# motion mix's home, so a violation blocks (exit 1) under the
# six-gate rule.
# Blueprint Error era key (Phase 2A, owner order 2026-12-26):
# the rule is ported from kit-builder PR #20 (where its era is
# that channel's episode 29) and binds here from Episode 3 —
# E01 and E02 are sealed and never re-judged.
TEMPLATE_DIVERSITY_FROM_EPISODE = 3
#: Still-photo templates: a photo with a camera move, no
#: animated data or text event of its own.
PHOTO_TEMPLATES = frozenset({"PhotoCard", "PhotoFull"})
#: Photo-share cap. 55% from CINEMATIC_FLOOR_FROM_EPISODE (owner
#: priority override 2026-12-29: kit-builder E30-E33 ran ~60-68%
#: flat photo shots and read as slides); episodes before it keep the 70% cap
#: they were judged under (closed episodes are never re-judged).
PHOTO_SHARE_CAP_PCT = 55.0
PHOTO_SHARE_CAP_PCT_LEGACY = 70.0
#: The animated Remotion templates of src/templates.tsx
#: TEMPLATES that a new episode may use (verified against the
#: registry by template_diversity_tests.py): every kept or
#: successor template except the two photo templates and the
#: EndCard. BarChart is registered but banned from E13
#: (validator.barchart_ban_superseded) and the eight
#: superseded originals are refused from E14, so none of them
#: can count toward diversity. AnimatedLineChart is the
#: animated single-series line; DualLineChart2 the two-series
#: line (the Phase 2 brief's "AnimatedLineChart/
#: DualLineChart2"). LineChart, AreaCompare and TimeBreakdown2
#: are kept animated chart templates in the same registry and
#: count too.
ANIMATED_TEMPLATES = frozenset({
    "HeroObject", "DossierCastGrid", "PrimaryArtifactCard",
    "FlowNetworkDiagram", "MapLocationZoom", "CodeSpecTerminal",
    "BarChart", "LineChart", "DualLineChart2", "AnimatedLineChart",
    "WaterfallChart2", "SlopeChart2", "AreaCompare", "ShareDonut2",
    "UnitGrid2", "TimeBreakdown2", "MoneyFlow2", "MapShot",
    "DocPage", "QuoteCard", "NumberCard2"})
#: Repetition caps (owner Phase 2A brief, lowered 8 -> 3 by owner
#: order 2026-12-26): at most 3 uses per episode for each of
#: these two templates.
CAPPED_TEMPLATES = ("KineticStatement", "TimelineChart2")
MOTION_TEMPLATE_MAX_USES = 3
MIN_DISTINCT_ANIMATED = 4

#: Narration that states a figure: money, a percentage, or a
#: scale word (million/billion/trillion) — read on the RAW cue
#: text, where spelled-out TTS numbers keep their scale words
#: ('sixty-three million'), and dollar/cent amounts read on the
#: digit-normalised text (_numbers_to_digits: 'forty dollars'
#: -> '40 dollars'). Bare years and counts alone are not
#: financial/statistical claims here.
_NUMERIC_NARRATION_RAW = re.compile(
    r"\$\s?\d|\d\s?%|\bper\s?cent\b|\bpercent(?:age)?\b"
    r"|\b(?:millions?|billions?|trillions?)\b", re.I)
_NUMERIC_NARRATION_DIGITS = re.compile(
    r"\b\d[\d,.]*\s+(?:dollars|cents)\b", re.I)


def numeric_claim_evidence(shots, cues=None, designated=None,
                           limit=6):
    """Why an episode counts as carrying numeric / financial /
    statistical claims, as short evidence strings ([] when it
    carries none). Read from the data the validator already
    holds, never from a declaration the author could omit:
      * a shot on a number or chart template (the NumberCard
        family, any CHART_TEMPLATES name);
      * a shot whose props DISPLAY a figure (_figure_elements —
        the claim-coverage walk: values, value texts, slope
        pairs, $/count labels and card titles) or carry a claim
        binding (_claim_bound_elements);
      * a claim-ledger row that designates a binding value
        (the claim_value column or the designations sidecar);
      * a narration cue that speaks money, a percentage or a
        million/billion/trillion scale.
    At most `limit` strings are returned (the first found)."""
    out = []

    def note(text):
        if len(out) < limit:
            out.append(text)

    for s in shots or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("shot_id") or "shot"
        tpl = s.get("template")
        if tpl in NUMBERCARD_TEMPLATES or tpl in CHART_TEMPLATES:
            note(f"{sid}: {tpl} is a number/chart template")
            continue
        props = s.get("props")
        if isinstance(props, dict) and _figure_elements(props):
            note(f"{sid}: {tpl} displays a figure")
        elif _claim_bound_elements(s):
            note(f"{sid}: {tpl} binds a claim id")
    for cid, vals in sorted((designated or {}).items()):
        if vals:
            note(f"claim ledger {cid} designates a value")
    for cid, span in (cues or {}).items():
        text = (span.get("text") if isinstance(span, dict)
                else None) or ""
        low = text.lower()
        if _NUMERIC_NARRATION_RAW.search(low) or \
                _NUMERIC_NARRATION_DIGITS.search(
                    _numbers_to_digits(low)):
            note(f"cue {cid} speaks a figure")
    return out


def check_template_diversity(v, shots, ep_num,
                             numeric_evidence=None):
    """Phase 2A: template diversity is a HARD FAIL from
    TEMPLATE_DIVERSITY_FROM_EPISODE (E01-E02 sealed, never
    re-judged). Over the non-EndCard shots:
      1. PhotoCard/PhotoFull shots are at most 70% (55% from
         CINEMATIC_FLOOR_FROM_EPISODE; from
         VISUAL_SPEC_FROM_EPISODE PhotoCard/PhotoFull/DocPage
         at most 30%);
      2. KineticStatement and TimelineChart2 are used at most
         3 times each;
      3. no two KineticStatement shots stand back to back;
      4. at least 4 distinct ANIMATED_TEMPLATES are used.
    numeric_evidence is accepted for call compatibility and
    does not change the verdict (the 4-template floor binds
    every episode from E03)."""
    if ep_num is None or ep_num < TEMPLATE_DIVERSITY_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    seq = [s for s in shots or [] if isinstance(s, dict)]
    body = [s for s in seq if s.get("template") != "EndCard"]
    n = len(body)
    if not n:
        return
    era = (f"template diversity (Phase 2A, from episode "
           f"{TEMPLATE_DIVERSITY_FROM_EPISODE})")
    # Positive visual spec (owner 2026-12-30): from
    # VISUAL_SPEC_FROM_EPISODE photo-as-content shots
    # (PhotoCard/PhotoFull/DocPage) are capped at 30%.
    v2 = ep_num >= VISUAL_SPEC_FROM_EPISODE
    photo_set = PHOTO_CONTENT_TEMPLATES if v2 else PHOTO_TEMPLATES
    photo = sum(1 for s in body
                if s.get("template") in photo_set)
    photo_pct = 100.0 * photo / n
    photo_cap = (PHOTO_SHARE_CAP_PCT_V2 if v2
                 else PHOTO_SHARE_CAP_PCT
                 if ep_num >= CINEMATIC_FLOOR_FROM_EPISODE
                 else PHOTO_SHARE_CAP_PCT_LEGACY)
    if photo_pct > photo_cap + 1e-9:
        v.add(f"{era}: {'/'.join(sorted(photo_set))} shots are {photo} of "
              f"{n} non-EndCard shots ({photo_pct:.1f}%), over the "
              f"{photo_cap:.0f}% cap — rebuild lines that "
              f"carry a number, a document, a place, a sequence or "
              f"a quotation on their animated template",
              check_id=cid)
    for tpl in CAPPED_TEMPLATES:
        c = sum(1 for s in body if s.get("template") == tpl)
        if c > MOTION_TEMPLATE_MAX_USES:
            v.add(f"{era}: {tpl} is used {c} times, over the "
                  f"{MOTION_TEMPLATE_MAX_USES}-use cap per episode",
                  check_id=cid)
    for a, b in zip(seq, seq[1:]):
        if a.get("template") == "KineticStatement" \
                and b.get("template") == "KineticStatement":
            v.add(f"{era}: back-to-back KineticStatement shots "
                  f"{a.get('shot_id')} -> {b.get('shot_id')} — "
                  f"two statement cards in a row read as one "
                  f"slide; put a photo, document, map or chart "
                  f"event between them", check_id=cid)
    distinct = sorted({s.get("template") for s in body
                       if s.get("template") in ANIMATED_TEMPLATES})
    if len(distinct) < MIN_DISTINCT_ANIMATED:
        v.add(f"{era}: the shotlist uses {len(distinct)} distinct "
              f"animated template(s) {distinct} — at least "
              f"{MIN_DISTINCT_ANIMATED} of "
              f"{sorted(ANIMATED_TEMPLATES)} are required "
              f"(map each figure to its data template: "
              f"docs/STAGE_RULES.md)", check_id=cid)


# Pre-render CINEMATIC FLOOR (owner priority override
# 2026-12-29; mirrored from kit-builder, where E30-E33 shipped with ~60-68% flat
# PhotoCard/PhotoFull shots, 0 transitions, 0 parallax, 0
# camera_path and mostly band_none DocPages: the SCENE-AS-EVENT
# visual plan was advisory and skipped. From
# CINEMATIC_FLOOR_FROM_EPISODE these are hard, validator-only
# floors (check_render untouched, zero Actions join time), over
# the non-EndCard shots:
#   1. photo share at most PHOTO_SHARE_CAP_PCT (55%) —
#      check_template_diversity;
#   2. at least CINEMATIC_MIN_TRANSITIONS shots with a
#      shot.transition_in of kind dissolve/push/wipe;
#   3. at least CINEMATIC_MIN_MOTION_SHOTS shots with real
#      cinematic motion: props.parallax (>=2 layers, distinct
#      files and depths) or props.camera_path (>=2 keys, distinct
#      poses) — the same thresholds as asset_mix's qualifying
#      event, so a one-layer or one-pose stub never counts;
#   4. an episode with DocPage shots has at least one DocPage
#      with a real highlight band (props.passage or
#      props.band_derived, not band_none).
# Episodes before the era key are closed and never re-judged.
# check_id validator.template_contracts (core): a miss blocks.
CINEMATIC_FLOOR_FROM_EPISODE = 8
CINEMATIC_TRANSITION_KINDS = frozenset({"dissolve", "push", "wipe"})
CINEMATIC_MIN_TRANSITIONS = 4
CINEMATIC_MIN_MOTION_SHOTS = 2


def _cinematic_motion_kind(props):
    """'parallax' / 'camera_path' when props carry real 2.5D or
    multi-key camera motion, else None."""
    if not isinstance(props, dict):
        return None
    par = props.get("parallax")
    if isinstance(par, dict) and isinstance(par.get("layers"), list):
        layers = [x for x in par["layers"] if isinstance(x, dict)]
        if len(layers) >= 2 \
                and len({x.get("file") for x in layers}) >= 2 \
                and len({x.get("depth") for x in layers}) >= 2:
            return "parallax"
    cam = props.get("camera_path")
    if isinstance(cam, dict) and isinstance(cam.get("keys"), list):
        keys = [k for k in cam["keys"] if isinstance(k, dict)]
        if len(keys) >= 2 and len({(k.get("scale"), k.get("x"),
                                    k.get("y")) for k in keys}) >= 2:
            return "camera_path"
    return None


def _docpage_has_band(props):
    if not isinstance(props, dict):
        return False
    return props.get("passage") is not None \
        or bool(props.get("band_derived"))


def check_cinematic_floor(v, shots, ep_num):
    """The pre-render cinematic floor (owner 2026-12-29) from
    CINEMATIC_FLOOR_FROM_EPISODE: transitions, cinematic motion
    and a banded DocPage (the photo-share cap is enforced in
    check_template_diversity). Closed episodes never re-judged."""
    if ep_num is None or ep_num < CINEMATIC_FLOOR_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    body = [s for s in shots or [] if isinstance(s, dict)
            and s.get("template") != "EndCard"]
    if not body:
        return
    era = (f"cinematic floor (owner 2026-12-29, from episode "
           f"{CINEMATIC_FLOOR_FROM_EPISODE})")
    trans = [s.get("shot_id") for s in body
             if isinstance(s.get("transition_in"), dict)
             and s["transition_in"].get("kind")
             in CINEMATIC_TRANSITION_KINDS]
    if len(trans) < CINEMATIC_MIN_TRANSITIONS:
        v.add(f"{era}: {len(trans)} shot(s) carry a transition_in "
              f"(dissolve/push/wipe){' ' + str(trans) if trans else ''}"
              f" — at least {CINEMATIC_MIN_TRANSITIONS} are required; "
              f"put shot.transition_in on chapter and section shifts "
              f"(docs/STAGE_RULES.md, Visual plan)", check_id=cid)
    motion = [s.get("shot_id") for s in body
              if _cinematic_motion_kind(s.get("props"))]
    if len(motion) < CINEMATIC_MIN_MOTION_SHOTS:
        v.add(f"{era}: {len(motion)} cinematic motion shot(s)"
              f"{' ' + str(motion) if motion else ''} — at least "
              f"{CINEMATIC_MIN_MOTION_SHOTS} shots need "
              f"props.parallax (>=2 layers, tools/prep_parallax.py) "
              f"or a multi-keyframe props.camera_path (>=2 distinct "
              f"keys)", check_id=cid)
    docs = [s for s in body if s.get("template") == "DocPage"]
    if docs and not any(_docpage_has_band(s.get("props"))
                        for s in docs):
        v.add(f"{era}: all {len(docs)} DocPage shot(s) "
              f"{[s.get('shot_id') for s in docs]} are band_none — "
              f"at least one DocPage must carry a real highlight "
              f"band (props.passage / props.band_derived) on a "
              f"legible archival line", check_id=cid)


# Positive VISUAL ALLOWLIST gate (owner order 2026-12-30). From
# VISUAL_ALLOWLIST_FROM_EPISODE (closed and in-flight episodes are
# never re-judged), pre-render, validator-only:
#   every shot template is TYPED: a photo template
#   (VISUAL_PHOTO_TEMPLATES, which must bind a raster) or an
#   explicit non-photo component (VISUAL_NONPHOTO_TEMPLATES); an
#   untyped template is refused. DocPage is in neither list: from
#   Episode 10 check_document_format refuses it (one finding).
# Dedupe (owner 2026-12-30): the allowlist's own photo-clarity
# floor (1000x540, 32 distinct levels, 15% at 30..225) and its
# opening-90 s pacing (avg <= 7.0 s, >= 1 non-photo) are retired.
# Photo quality is judged ONCE by check_hero_photo_quality (the
# unified hero floor, every photo-role raster — visual_photo_role
# below), and pacing ONCE by check_visual_pacing (6.0 s max gap +
# 5.0 s animated opening), so each defect fires exactly once.
VISUAL_ALLOWLIST_FROM_EPISODE = 10
VISUAL_PHOTO_TEMPLATES = frozenset({"PhotoCard", "PhotoFull",
                                    "PhotoSplit"})
VISUAL_NONPHOTO_TEMPLATES = frozenset(
    set(CHART_TEMPLATES) | set(NUMBERCARD_TEMPLATES)
    | set(STORY_TEMPLATES)
    | {"MapShot", "EndCard", "KineticStatement", "QuoteCard",
       "StatCallout"})
#: Never judged as photos: DocPage (refused outright by
#: check_document_format from Episode 10), MapShot, EndCard.
VISUAL_ASSET_EXEMPT_TEMPLATES = frozenset({"DocPage", "MapShot",
                                           "EndCard"})
VISUAL_NONPHOTO_TYPES = frozenset({"diagram", "chart", "vector",
                                   "document", "map"})


def _allowlist_asset(shot, pool_assets):
    """(file name, pool entry) of the raster bound to `shot`."""
    entry = pool_assets.get(shot.get("asset_id")) \
        if shot.get("asset_id") else None
    entry = entry if isinstance(entry, dict) else {}
    asset = shot.get("asset")
    name = asset.get("file") if isinstance(asset, dict) else None
    name = name or entry.get("file")
    return (name if isinstance(name, str) and name.strip()
            else None), entry


def visual_photo_role(shot, pool_assets=None):
    """'photo' when the shot's bound raster must pass the
    continuous-tone photo check, else None (explicit non-photo)."""
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    tpl = shot.get("template")
    name, entry = _allowlist_asset(shot, pool_assets)
    if not name or tpl in VISUAL_ASSET_EXEMPT_TEMPLATES:
        return None
    if Path(name).suffix.lower() == ".svg":
        return None
    # A QuoteCard's source-scan chip (RULES S23 amendment) shows
    # its document scan small, as provenance, never as a photo:
    # a raster bound only as that chip is not judged here.
    props = shot.get("props") if isinstance(shot.get("props"), dict) \
        else {}
    chip = props.get("source_chip")
    asset = shot.get("asset")
    if tpl == "QuoteCard" and isinstance(chip, dict) \
            and chip.get("file") == name \
            and not (isinstance(asset, dict) and asset.get("file")):
        return None
    if tpl not in VISUAL_PHOTO_TEMPLATES and str(
            entry.get("visual_type") or "").strip().lower() \
            in VISUAL_NONPHOTO_TYPES:
        return None
    return "photo"


def check_visual_allowlist(v, shots, ep_num, pool_assets=None):
    if ep_num is None or ep_num < VISUAL_ALLOWLIST_FROM_EPISODE:
        return
    era = (f"visual allowlist (owner 2026-12-30, from episode "
           f"{VISUAL_ALLOWLIST_FROM_EPISODE})")
    seq = [s for s in shots or [] if isinstance(s, dict)]
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    for s in seq:
        sid = s.get("shot_id")
        tpl = s.get("template")
        if tpl == "DocPage":   # check_document_format owns it
            continue
        if tpl not in VISUAL_PHOTO_TEMPLATES \
                and tpl not in VISUAL_NONPHOTO_TEMPLATES:
            v.add(f"{sid}: {era}: template {tpl!r} is not typed as a "
                  f"photo or an explicit non-photo component — only "
                  f"allowlisted templates render",
                  check_id='validator.template_contracts')
        elif tpl in VISUAL_PHOTO_TEMPLATES \
                and not _allowlist_asset(s, pool_assets)[0]:
            v.add(f"{sid}: {era}: {tpl} binds no raster photo",
                  check_id='validator.asset_binding_audit')


# POSITIVE VISUAL SPEC (owner order 2026-12-30; docs/RULES.md S23
# amendment, S24, docs/STAGE_RULES.md "Positive visual spec").
# Demonstrated defect: the E09 West Gate render — 28 of its 41
# assets were Royal Commission 1971 report plates/pages shown as
# full-frame, illegible photocopy scans, and the opening and long
# DocPage holds sat on one static image for 10+ s. From
# VISUAL_SPEC_FROM_EPISODE (Episode 10: E09 West Gate is the
# latest episode in the repo/branches; E01-E09 keep the rules they
# were judged under, closed episodes are never re-judged) the
# validator blocks, over the non-EndCard shots:
#   1. DOCUMENT FORMAT — no DocPage shot and no pool `document`
#      asset as a shot's full-frame `asset`; document evidence is a
#      QuoteCard whose verbatim line is typeset large in code
#      (props.quote, held to the locked narration by the A3 text-
#      fidelity gate) plus a small source-scan chip
#      `props.source_chip {file, citation}` (provenance only);
#   2. PACING — the longest gap between consecutive visual events
#      is at most PACING_MAX_GAP_S (6.0 s) from 0:00 to the end of
#      the last non-EndCard shot (the silent EndCard is exempt). A
#      visual event is a shot start or a meaningful in-shot
#      SCENE-AS-EVENT beat: a qualified diagram's at/steps/edge
#      beats, a real compare's item/delta beats and a HeroObject's
#      stage / ledger-entry beats (in_shot_event_beats). Camera moves (props.camera,
#      camera_path keys, parallax) and text reveals are motion,
#      not new events, and do not reset the gap;
#   3. OPENING — the first shot starts at 0:00 and is an animated
#      outcome/tension shot: it carries an in-shot event beat
#      before OPENING_WINDOW_S (5.0 s), or it is an animated data
#      template (OPENING_ANIMATED_TEMPLATES) that is not a
#      slideshow; and a visual event lands inside (0, 5.0) s. A
#      PhotoFull/PhotoCard with only a Ken Burns camera or a
#      camera_path never opens a film;
#   4. PHOTO CAP — photo-as-content shots (PhotoCard, PhotoFull,
#      DocPage) are at most PHOTO_SHARE_CAP_PCT_V2 (30%) —
#      check_template_diversity; the channel mix is ~80% coded
#      visuals / ~20% hero archival photos;
#   5. HERO PHOTO QUALITY — with --assets-dir, every PhotoCard/
#      PhotoFull asset file is at least HERO_MIN_WIDTH_PX wide
#      and HERO_MIN_HEIGHT_PX tall,
#      has at least HERO_MIN_GRAY_LEVELS populated grey levels
#      (a level is populated when it holds at least
#      HERO_LEVEL_POPULATED_SHARE of the pixels) and at least
#      HERO_MIN_MIDTONE_SHARE of its pixels in the midtones
#      (luminance 64..191) — check_hero_photo_quality. It is the
#      ONE photo-quality check: it judges every photo-role raster
#      (visual_photo_role: PhotoCard / PhotoFull / PhotoSplit
#      assets and raster photo backgrounds on other templates, not
#      a QuoteCard source chip, .svg, MapShot or EndCard), adds the
#      HERO_MIN_HEIGHT_PX (540) floor, and reports one finding per
#      bad file. DocPage is refused by (1).
# The asset-backed-runtime >=55% director floor (check_direction)
# applies only before this era: it demanded the archival base the
# 80/20 coded-visual mix replaces.
# check_id validator.template_contracts (core) for 1-4,
# validator.asset_binding_audit for 5: a miss blocks.
VISUAL_SPEC_FROM_EPISODE = 10
PHOTO_SHARE_CAP_PCT_V2 = 30.0
PHOTO_CONTENT_TEMPLATES = frozenset({"PhotoCard", "PhotoFull",
                                     "DocPage"})
PACING_MAX_GAP_S = 6.0
OPENING_WINDOW_S = 5.0
#: Templates that animate their own data/outcome from frame one
#: and may open a film without an extra event beat (the animated
#: set minus the document/quote cards and the banned BarChart).
OPENING_ANIMATED_TEMPLATES = ANIMATED_TEMPLATES - frozenset(
    {"DocPage", "QuoteCard", "BarChart", "PrimaryArtifactCard",
     "CodeSpecTerminal"})
HERO_MIN_WIDTH_PX = 1200
HERO_MIN_HEIGHT_PX = 540
HERO_MIN_GRAY_LEVELS = 32
HERO_LEVEL_POPULATED_SHARE = 0.001
HERO_MIN_MIDTONE_SHARE = 0.15
HERO_MIDTONE_LO, HERO_MIDTONE_HI = 64, 191
HERO_SAMPLE_MAX_PX = 1600   # NEAREST downsample keeps grey values


def _num(x):
    return float(x) if isinstance(x, (int, float)) \
        and not isinstance(x, bool) else None


def _shot_span(shot):
    """(start, end) absolute seconds, or None when unmeasurable."""
    start = _num(shot.get("start"))
    end = _num(shot.get("end"))
    if end is None and start is not None:
        dur = _num(shot.get("duration_s"))
        end = start + dur if dur is not None else None
    if start is None or end is None or end < start:
        return None
    return start, end


def _beat_seconds(shot, at, duration):
    """Shot-local seconds of one event beat (a number or
    {word: i} against props.words / statement.words, the
    events.mjs resolveBeat shape), or None when unresolvable."""
    t = _num(at)
    if t is None and isinstance(at, dict) \
            and isinstance(at.get("word"), int) \
            and not isinstance(at.get("word"), bool):
        props = shot.get("props") or {}
        words = props.get("words")
        if words is None and isinstance(props.get("statement"), dict):
            words = props["statement"].get("words")
        i = at["word"]
        if isinstance(words, list) and 0 <= i < len(words) \
                and isinstance(words[i], dict):
            t = _num(words[i].get("at"))
    if t is None or t < 0 or t > duration + 1e-6:
        return None
    return t


def in_shot_event_beats(shot):
    """Sorted shot-local seconds of the shot's meaningful in-shot
    SCENE-AS-EVENT beats: a QUALIFIED diagram (asset_mix's one
    definition) contributes diagram.at, every steps[] beat and
    every edges[].at; a real compare (>=2 items, >=2 distinct
    values) contributes items[].at and delta.at. Camera moves,
    parallax and text reveals are not events."""
    props = shot.get("props") if isinstance(shot, dict) else None
    if not isinstance(props, dict):
        return []
    span = _shot_span(shot)
    dur = (span[1] - span[0]) if span else _num(shot.get("duration_s"))
    if dur is None:
        return []
    raw = []
    dg = props.get("diagram")
    if isinstance(dg, dict) \
            and _asset_mix.diagram_quality(shot) == "qualified":
        raw.append(dg.get("at"))
        raw.extend(dg.get("steps") or [])
        raw.extend(e.get("at") for e in dg.get("edges") or []
                   if isinstance(e, dict))
    cp = props.get("compare")
    if isinstance(cp, dict) and isinstance(cp.get("items"), list):
        items = [i for i in cp["items"] if isinstance(i, dict)]
        if len(items) >= 2 and len({repr(i.get("value"))
                                    for i in items}) >= 2:
            raw.extend(i.get("at") for i in items)
            if isinstance(cp.get("delta"), dict):
                raw.append(cp["delta"].get("at"))
    # HeroObject (PR #27): every cross_section stage (load ->
    # stress -> crack -> failure) and every ledger entry animates
    # in at its own shot-local beat — each one is a visual event
    # (a stage carried from an earlier appearance stands, no beat).
    ch = props.get("chart")
    if shot.get("template") == "HeroObject" and isinstance(ch, dict):
        key = {"cross_section": "stages",
               "ledger": "entries"}.get(ch.get("kind"))
        if key and isinstance(ch.get(key), list):
            raw.extend(x.get("at") for x in ch[key]
                       if isinstance(x, dict)
                       and x.get("carried") is not True)
    out = {_beat_seconds(shot, at, dur) for at in raw if at is not None}
    out.discard(None)
    return sorted(out)


def visual_event_times(shots):
    """(sorted absolute event times, film end) over the shotlist:
    every shot start plus every in-shot event beat of a
    non-EndCard shot; film end = end of the last non-EndCard
    shot. (None, why) when a shot's timing is unmeasurable."""
    times = []
    film_end = None
    for s in shots:
        span = _shot_span(s)
        if span is None:
            return None, (f"shot {s.get('shot_id')} carries no "
                          f"numeric start/end")
        times.append(span[0])
        if s.get("template") == "EndCard":
            continue
        times.extend(span[0] + b for b in in_shot_event_beats(s))
        film_end = span[1] if film_end is None \
            else max(film_end, span[1])
    return sorted(times), film_end


def _shot_at(shots, t):
    for s in shots:
        span = _shot_span(s)
        if span and span[0] - 1e-9 <= t < span[1] - 1e-9:
            return s.get("shot_id")
    return None


def check_visual_pacing(v, shots, ep_num):
    """Pacing gate (2) + opening gate (3) from
    VISUAL_SPEC_FROM_EPISODE (see the block note)."""
    if ep_num is None or ep_num < VISUAL_SPEC_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    seq = [s for s in shots or [] if isinstance(s, dict)]
    body = [s for s in seq if s.get("template") != "EndCard"]
    if not body:
        return
    era = (f"visual pacing (owner 2026-12-30, from episode "
           f"{VISUAL_SPEC_FROM_EPISODE})")
    times, film_end = visual_event_times(seq)
    if times is None:
        v.add_incomplete(f"{era}: event gaps cannot be measured — "
                         f"{film_end}", check_id=cid)
        return
    points = sorted({0.0, *[t for t in times if t < film_end - 1e-9]})
    points.append(film_end)
    for a, b in zip(points, points[1:]):
        if b - a > PACING_MAX_GAP_S + 1e-6:
            v.add(f"{era}: {b - a:.2f} s with no new visual event "
                  f"({a:.2f}-{b:.2f} s, shot {_shot_at(seq, a)}) — "
                  f"over the {PACING_MAX_GAP_S:.1f} s cap; cut to a "
                  f"new shot or land a diagram/compare beat "
                  f"(docs/SCENE-AS-EVENT.md) inside the hold; a "
                  f"camera move is not an event", check_id=cid)
    first = seq[0]
    span = _shot_span(first)
    if span is None or abs(span[0]) > 1e-6:
        v.add(f"{era}: the first shot {first.get('shot_id')} does not "
              f"start at 0:00", check_id=cid)
        return
    early = [b for b in in_shot_event_beats(first)
             if span[0] + b < OPENING_WINDOW_S]
    animated = bool(early) or (
        first.get("template") in OPENING_ANIMATED_TEMPLATES
        and not _asset_mix.is_slideshow(first))
    if first.get("template") == "EndCard" or not animated:
        v.add(f"{first.get('shot_id')}: {era}: the film opens on "
              f"{first.get('template')} with no animated outcome/"
              f"tension event — the opening shot must carry a "
              f"diagram/compare beat before {OPENING_WINDOW_S:.1f} s "
              f"or be an animated data template "
              f"({sorted(OPENING_ANIMATED_TEMPLATES)}); a photo with "
              f"only a Ken Burns camera or camera_path never opens "
              f"a film", check_id=cid)
    if not any(0.0 + 1e-9 < t < OPENING_WINDOW_S for t in times):
        v.add(f"{era}: no visual event lands inside the opening "
              f"0:00-0:{OPENING_WINDOW_S:02.0f} (first after 0:00 at "
              f"{min([t for t in times if t > 1e-9], default=film_end):.2f}"
              f" s) — the cold open moves within "
              f"{OPENING_WINDOW_S:.1f} s", check_id=cid)


def _pool_entry(shot, pool_assets):
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    aid = shot.get("asset_id")
    if isinstance(aid, str) and isinstance(pool_assets.get(aid), dict):
        return pool_assets[aid]
    asset = shot.get("asset")
    name = asset.get("file") if isinstance(asset, dict) else None
    if name:
        for entry in pool_assets.values():
            if isinstance(entry, dict) and entry.get("file") == name:
                return entry
    return None


def check_document_format(v, shots, ep_num, pool_assets=None):
    """Document format gate (1) from VISUAL_SPEC_FROM_EPISODE:
    no full-frame or reading-size document scan; document
    evidence = QuoteCard (typeset verbatim line) + a small
    props.source_chip {file, citation}."""
    if ep_num is None or ep_num < VISUAL_SPEC_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    era = (f"document format (RULES S23 amendment 2026-12-30, from "
           f"episode {VISUAL_SPEC_FROM_EPISODE})")
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    pool_files = {e.get("file") for e in pool_assets.values()
                  if isinstance(e, dict)}
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") == "EndCard":
            continue
        sid = s.get("shot_id")
        tpl = s.get("template")
        asset = s.get("asset")
        has_asset = isinstance(asset, dict) and bool(asset.get("file"))
        if tpl == "DocPage":
            v.add(f"{sid}: {era}: DocPage shows the document scan "
                  f"full-frame at reading size — typeset the verbatim "
                  f"line on a QuoteCard and show the source as a "
                  f"readable props.source_excerpt {{lines, highlight, "
                  f"citation}} (S23 amended 2026-12-31; the small "
                  f"source_chip is replaced)", check_id=cid)
        else:
            entry = _pool_entry(s, pool_assets)
            if has_asset and isinstance(entry, dict) \
                    and entry.get("content_class") == "document":
                v.add(f"{sid}: {era}: {tpl} shows the document scan "
                      f"{asset.get('file')!r} full-frame — a document "
                      f"appears only as a QuoteCard's readable "
                      f"props.source_excerpt (S23 amended 2026-12-31)",
                      check_id=cid)
        chip = (s.get("props") or {}).get("source_chip")
        if chip is None:
            continue
        if tpl != "QuoteCard":
            v.add(f"{sid}: {era}: props.source_chip rides only on a "
                  f"QuoteCard (the typeset verbatim line it proves), "
                  f"not on {tpl}", check_id=cid)
            continue
        if not isinstance(chip, dict) \
                or not isinstance(chip.get("file"), str) \
                or not chip["file"].strip() \
                or not isinstance(chip.get("citation"), str) \
                or not chip["citation"].strip():
            v.add(f"{sid}: {era}: props.source_chip must be "
                  f"{{file, citation}} with both non-empty",
                  check_id=cid)
            continue
        if pool_assets and chip["file"] not in pool_files \
                and chip["file"] not in pool_assets:
            v.add(f"{sid}: {era}: source_chip file {chip['file']!r} "
                  f"is not in the pool — the provenance scan must be "
                  f"a licensed pool asset", check_id=cid)
        q = (s.get("props") or {}).get("quote")
        if not isinstance(q, dict) or not str(q.get("text") or "").strip():
            v.add(f"{sid}: {era}: a source-chip QuoteCard needs the "
                  f"verbatim line in props.quote.text", check_id=cid)


# ---------------------------------------------------------------------------
# BROADCAST STANDARD (owner order 2026-12-31, "broadcast standard
# upgrade"; overrides the earlier no-new-gates freeze). Positive
# specifications, judged from BROADCAST_STANDARD_FROM_EPISODE = 10
# (owner cutoff 2026-12-31: E10 FIU Bridge is not locked and is
# re-rendered under these rules; E09 West Gate and earlier are sealed
# and never re-judged). Each rule rides an existing core check id, so
# preflight exits 1 on a finding.
#
#   copy      every on-screen callout is authored copy: a QuoteCard's
#             props.quote declares origin 'authored' (typeset shotlist
#             copy, set upright) or 'document' (a verbatim official
#             line with quote.source_ref or a source_chip, and
#             quote.sync {cue, word} on the exact spoken line). Authored
#             copy that reuses the narration reuses a whole phrase,
#             boundary to boundary.
#   polarity  every negation the narration speaks about an item stays
#             on the screen copy for that item; a status mark carries
#             its polarity (positive = check in gold; violation /
#             omission / disqualification / missing = cross or stamp
#             in red) and its words agree with it.
#   charts    comparison charts draw every item labelled with its exact
#             value under a title naming the quantity; a stated
#             relative change of N% draws two true magnitudes in the
#             ratio 1 +/- N/100 (base 100 vs 125 for +25%); a count
#             stated in the chart copy equals the items drawn (or the
#             total they add up to).
#   space     the shotlist declares its spatial orientation once
#             (orientation {left, right}); every hero cross-section and
#             every diagram reads in that orientation.
#   anchors   2-3 accurate hero cross-sections (distinct
#             chart.section_id, each member carrying member.source, the
#             citation for its real section) plus real archival evidence
#             (a licensed photo and a synced document quote).
#   metaphor  generated backings name the real object: the maintained
#             GENERIC_METAPHOR_RULES table lists the generic fallbacks
#             that are refused.
# ---------------------------------------------------------------------------
BROADCAST_STANDARD_FROM_EPISODE = 10

_BC_WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")
_BC_BOUNDARY = re.compile(r"[,;:.!?()\"“”—–]|\s-\s")
#: Words that carry a negation on the screen or in the narration.
BC_NEGATION_WORDS = frozenset({
    "not", "no", "never", "without", "none", "nobody", "nothing",
    "neither", "nor", "cannot", "nowhere", "missing", "failed",
    "fails", "fail", "failure", "unqualified", "disqualified",
    "omitted", "absent", "denied", "rejected", "refused", "lacked",
    "lacking", "lacks", "unsafe", "unchecked", "unverified",
    "unsigned", "unreviewed", "violation", "violated", "violates",
    "breach", "breached", "zero"})
#: Negation words that open a scope in the narration.
BC_NEGATORS = frozenset({"not", "no", "never", "without", "none",
                         "nobody", "nothing", "neither", "nor",
                         "cannot", "nowhere"})
#: Words a positive (verified) status card states.
BC_POSITIVE_WORDS = frozenset({
    "verified", "approved", "qualified", "passed", "confirmed",
    "checked", "safe", "complied", "compliant", "certified",
    "closed", "signed", "met", "reviewed"})
#: Negative status lexicon — a card stating any of these is a
#: violation / omission / disqualification / missing document.
BC_NEGATIVE_STATUS_WORDS = frozenset({
    "missing", "failed", "unqualified", "disqualified", "omitted",
    "violation", "violated", "denied", "rejected", "refused",
    "absent", "unsigned", "unverified", "unreviewed", "unsafe"})
_BC_STOP = frozenset({"a", "an", "the", "be", "been", "being", "is",
                      "was", "were", "are", "to", "of", "yet", "any",
                      "its", "it", "their", "this", "that", "so",
                      "and", "or", "in", "on", "at", "for", "by",
                      "as", "even", "ever", "one", "single"})
BC_COMPARISON_TEMPLATES = frozenset({
    "AreaCompare", "WaterfallChart", "WaterfallChart2", "SlopeChart",
    "SlopeChart2", "ShareDonut", "ShareDonut2", "UnitGrid",
    "UnitGrid2", "TimeBreakdown", "TimeBreakdown2", "BarChart"})
_BC_CHANGE_WORDS = ("over", "overestimat", "inflat", "higher", "more",
                    "increas", "larger", "greater", "exceed", "above",
                    "under", "underestimat", "less", "lower", "fewer",
                    "reduc", "below", "short", "drop", "cut")
_BC_NUMBER_WORDS = {w: i for i, w in enumerate(
    ["zero", "one", "two", "three", "four", "five", "six", "seven",
     "eight", "nine", "ten", "eleven", "twelve", "thirteen",
     "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
     "nineteen", "twenty"])}
_BC_COMPASS = ("NORTH", "SOUTH", "EAST", "WEST")
#: The maintained generic-metaphor table (owner 2026-12-31): a
#: generated (license "generated in-house") backing or a shot whose
#: words match `match` is refused when its context matches
#: `context` (None = always). Each entry names the accurate visual.
GENERIC_METAPHOR_RULES = (
    {"id": "water-waves-under-land",
     "match": r"\b(waves?|ocean|sea|surf|tide)\b",
     "context": r"\b(bridge|road|street|highway|building|walkway|"
                r"truss|span|deck|tower|plant|refinery|mine|tank)\b",
     "why": "water waves under a land structure — draw the real "
            "ground (road, canal, soil) the structure stood on"},
    {"id": "unlabelled-scale",
     "match": r"\b(scales?|balance|gauge|dial|meter)\b",
     "context": None, "needs_value": True,
     "why": "an unlabelled scale/gauge metaphor — show the real "
            "quantity as a labelled chart with its exact value"},
    {"id": "empty-conference-circle",
     "match": r"\b(meeting|conference|roundtable|round table)\b",
     "context": None,
     "why": "an empty conference circle — show the real meeting "
            "record (minutes, attendee list, photo) or a diagram "
            "naming each participant"},
    {"id": "envelope-for-voicemail",
     "match": r"\b(envelope|mail icon|letter icon)\b",
     "context": r"\b(voicemail|voice mail|phone|call|called|message "
                r"left)\b",
     "why": "an envelope icon for a voicemail — show the real "
            "voicemail transcript/record, typeset as a document "
            "quote"},
    {"id": "snapping-box-beam",
     "match": r"\b(box[- ]beam|hollow beam|snapping beam)\b",
     "context": None,
     "why": "a generic snapping hollow box-beam — anchor on a "
            "HeroObject cross-section of the real member with "
            "member.source"},
)


def _bc_tokens(text):
    """[(folded word, starts_phrase, ends_phrase)] of a text: a
    phrase boundary is the text edge or punctuation; hyphenated
    compounds split into their words."""
    text = str(text or "")
    out = []
    pos = 0
    pending_start = True
    for m in _BC_WORD.finditer(text):
        gap = text[pos:m.start()]
        if out and _BC_BOUNDARY.search(gap):
            w, st, _e = out[-1]
            out[-1] = (w, st, True)
            pending_start = True
        word = m.group(0).lower().replace("’", "'")
        out.append((word, pending_start, False))
        pending_start = False
        pos = m.end()
    if out:
        w, st, _e = out[-1]
        out[-1] = (w, st, True)
    return out


def _bc_words(text):
    return [w for w, _s, _e in _bc_tokens(text)]


def _bc_has_negation(text):
    for w in _bc_words(text):
        if w in BC_NEGATION_WORDS or w.endswith("n't"):
            return True
    return False


def _bc_narration(shot):
    nar = shot.get("narration") if isinstance(shot, dict) else None
    if isinstance(nar, dict) and isinstance(nar.get("text"), str):
        return nar["text"]
    return str(shot.get("line") or "") if isinstance(shot, dict) else ""


def _bc_cue_ids(shot):
    nar = shot.get("narration") if isinstance(shot, dict) else None
    if not isinstance(nar, dict):
        return set()
    ids = set(nar.get("cue_ids") or [])
    if nar.get("cue_id"):
        ids.add(nar["cue_id"])
    return ids


def _bc_text(x):
    if isinstance(x, str):
        return x
    if isinstance(x, dict) and isinstance(x.get("text"), str):
        return x["text"]
    return None


def bc_screen_copy(shot):
    """[(field, text, node_or_None)] — every authored string the
    shot puts on screen (titles, captions, labels, cards, quotes,
    statements, diagram nodes, chart labels)."""
    props = shot.get("props") if isinstance(shot.get("props"), dict) \
        else {}
    out = []
    # One callout reads as one unit: a quote with its attribution,
    # a card's title with its subline.
    q = " ".join(t for t in (_bc_text(props.get("quote")),
                             _bc_text(props.get("attribution"))) if t)
    if q:
        out.append(("quote", q, None))
    for key in ("title", "caption", "label", "statement"):
        t = _bc_text(props.get(key))
        if t:
            out.append((key, t, None))
    card = props.get("card")
    if isinstance(card, dict):
        t = " ".join(card[k] for k in ("title", "subline")
                     if isinstance(card.get(k), str) and card[k].strip())
        if t:
            out.append(("card", t, None))
    dg = props.get("diagram")
    if isinstance(dg, dict):
        if isinstance(dg.get("title"), str):
            out.append(("diagram.title", dg["title"], None))
        for i, nd in enumerate(dg.get("nodes") or []):
            if isinstance(nd, dict):
                t = " ".join(str(nd.get(k)) for k in ("text", "sub")
                             if isinstance(nd.get(k), str))
                if t.strip():
                    out.append((f"diagram.nodes[{i}]", t, nd))
    ch = props.get("chart")
    if isinstance(ch, dict):
        for item in _bc_chart_items(shot):
            if isinstance(item.get("label"), str):
                out.append(("chart.label", item["label"], None))
        if isinstance(ch.get("countText"), str):
            out.append(("chart.countText", ch["countText"], None))
    return out


def _bc_chart_items(shot):
    """The drawn items (bars / segments / columns / compared
    magnitudes) of a chart shot, each a dict with value/label."""
    props = shot.get("props") if isinstance(shot.get("props"), dict) \
        else {}
    ch = props.get("chart")
    if not isinstance(ch, dict):
        return []
    items = []
    for key in ("before", "start"):
        if isinstance(ch.get(key), dict):
            items.append(ch[key])
    for key in ("items", "bars", "segments", "steps", "columns",
                "series", "rows", "points"):
        if isinstance(ch.get(key), list):
            items.extend(x for x in ch[key] if isinstance(x, dict))
    for key in ("after", "total", "end"):
        if isinstance(ch.get(key), dict):
            items.append(ch[key])
    return items


def _bc_is_generated(entry, shot):
    entry = entry if isinstance(entry, dict) else {}
    lic = str(entry.get("license") or "").lower()
    return "generated" in lic or str(shot.get("credit") or "") \
        == "Blueprint Error"


def check_authored_copy(v, shots, ep_num):
    """Structured on-screen copy (owner 2026-12-31): every QuoteCard
    callout is authored copy or a synced verbatim document line;
    narration is reused only phrase-whole, never sliced."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.text_fidelity'
    era = (f"structured copy (broadcast standard 2026-12-31, from "
           f"episode {BROADCAST_STANDARD_FROM_EPISODE})")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") != "QuoteCard":
            continue
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        q = props.get("quote")
        if not isinstance(q, dict) or not _bc_text(q):
            v.add(f"{sid}: {era}: QuoteCard callout has no authored "
                  f"copy — write props.quote {{text, origin}} in the "
                  f"shotlist", check_id=cid)
            continue
        origin = q.get("origin")
        if origin not in ("authored", "document"):
            v.add(f"{sid}: {era}: callout {q.get('text')!r} has no "
                  f"authored copy — declare props.quote.origin "
                  f"'authored' (typeset shotlist copy) or 'document' "
                  f"(a verbatim official line with source_ref and "
                  f"sync); narration is never sliced into a callout",
                  check_id=cid)
            continue
        if origin == "document":
            ref = q.get("source_ref")
            chip = props.get("source_chip")
            excerpt = props.get("source_excerpt")
            if not (isinstance(ref, str) and ref.strip()) \
                    and not isinstance(chip, dict) \
                    and not isinstance(excerpt, dict):
                v.add(f"{sid}: {era}: document quote needs "
                      f"quote.source_ref (document + page) or a "
                      f"source_chip naming where the line is printed",
                      check_id=cid)
            sync = q.get("sync")
            nar_words = set(_bc_words(_bc_narration(s)))
            if not isinstance(sync, dict) \
                    or not isinstance(sync.get("word"), str) \
                    or not isinstance(sync.get("cue"), str):
                v.add(f"{sid}: {era}: document quote needs quote.sync "
                      f"{{cue, word}} — the line appears on the exact "
                      f"spoken word", check_id=cid)
            else:
                cues = _bc_cue_ids(s)
                if cues and sync["cue"] not in cues:
                    v.add(f"{sid}: {era}: quote.sync cue "
                          f"{sync['cue']!r} is not one of the shot's "
                          f"cues {sorted(cues)}", check_id=cid)
                sw = _bc_words(sync["word"])
                if not sw or sw[0] not in nar_words:
                    v.add(f"{sid}: {era}: quote.sync word "
                          f"{sync['word']!r} is not spoken in the "
                          f"shot's narration", check_id=cid)
            continue
        # authored: a narration slice must be phrase-whole.
        copy = _bc_words(q.get("text"))
        nar = _bc_tokens(_bc_narration(s))
        n = len(copy)
        if n < 2 or n > len(nar):
            continue
        words = [w for w, _a, _b in nar]
        for i in range(len(words) - n + 1):
            if words[i:i + n] == copy:
                if not (nar[i][1] and nar[i + n - 1][2]):
                    v.add(f"{sid}: {era}: authored copy "
                          f"{q.get('text')!r} is narration sliced "
                          f"mid-phrase — write the callout as its own "
                          f"copy (a headline or label) or reuse the "
                          f"whole phrase", check_id=cid)
                break


def _bc_negation_scopes(narration):
    """[(negator, [content words in its scope])] — the up-to-four
    content words after each negator, stopping at a phrase boundary."""
    toks = _bc_tokens(narration)
    out = []
    for i, (w, _st, end) in enumerate(toks):
        neg = w in BC_NEGATORS or w.endswith("n't")
        if not neg or end:
            continue
        scope = []
        for w2, _s2, e2 in toks[i + 1:]:
            if w2 not in _BC_STOP and len(w2) >= 3:
                scope.append(w2)
            if e2 or len(scope) >= 4:
                break
        if scope:
            out.append((w, scope))
    return out


def check_copy_polarity(v, shots, ep_num):
    """Semantic polarity (owner 2026-12-31): negations survive onto
    the screen; status marks carry their polarity and agree with
    their words."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.text_fidelity'
    era = (f"polarity (broadcast standard 2026-12-31, from episode "
           f"{BROADCAST_STANDARD_FROM_EPISODE})")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") == "EndCard":
            continue
        sid = s.get("shot_id")
        scopes = _bc_negation_scopes(_bc_narration(s))
        for field, text, node in bc_screen_copy(s):
            words = set(_bc_words(text))
            negated = _bc_has_negation(text) or (
                isinstance(node, dict)
                and isinstance(node.get("status"), dict)
                and node["status"].get("polarity") == "negative")
            if not negated:
                for neg, scope in scopes:
                    hit = [w for w in scope if w in words]
                    if len(hit) >= min(2, len(scope)):
                        v.add(f"{sid}: {era}: {field} {text!r} drops "
                              f"the narration's negation ({neg!r} "
                              f"{' '.join(scope)!r}) — keep the "
                              f"negation verbatim on screen",
                              check_id=cid)
                        break
            if not isinstance(node, dict):
                continue
            st = node.get("status")
            has_neg = _bc_has_negation(text)
            neg_status = bool(words & BC_NEGATIVE_STATUS_WORDS) or (
                has_neg and bool(words & BC_POSITIVE_WORDS))
            if st is None:
                if neg_status:
                    v.add(f"{sid}: {era}: {field} {text!r} states a "
                          f"violation/omission/missing item — mark it "
                          f"status {{polarity: negative, mark: cross | "
                          f"stamp}}", check_id=cid)
                continue
            pol = st.get("polarity") if isinstance(st, dict) else None
            mark = st.get("mark") if isinstance(st, dict) else None
            if (pol, mark) not in (("positive", "check"),
                                   ("negative", "cross"),
                                   ("negative", "stamp")):
                v.add(f"{sid}: {era}: {field} status must be positive "
                      f"+ check or negative + cross | stamp (got "
                      f"{pol!r} + {mark!r})", check_id=cid)
                continue
            if pol == "positive" and (has_neg or neg_status):
                v.add(f"{sid}: {era}: polarity mismatch — {field} "
                      f"{text!r} carries a negation but a positive "
                      f"check mark", check_id=cid)
            if pol == "negative" and not has_neg and not neg_status:
                v.add(f"{sid}: {era}: polarity mismatch — {field} "
                      f"{text!r} carries a negative {mark} but no "
                      f"negative words (NOT QUALIFIED, MISSING, FAILED "
                      f"TO CLOSE)", check_id=cid)


def _bc_percent_changes(text):
    """Relative changes stated in a text: [N] for '+N%', 'N percent
    higher', 'overestimated by N percent', ..."""
    out = []
    raw = str(text or "")
    for m in re.finditer(r"([+−-])\s?(\d+(?:\.\d+)?)\s?%", raw):
        out.append(float(m.group(2)))
    toks = _nn.canonical_tokens(raw).tokens
    for i, t in enumerate(toks):
        m = re.fullmatch(r"num<([\d.]+)>", t)
        if not m or i + 1 >= len(toks) or toks[i + 1] != "percent":
            continue
        window = toks[max(0, i - 4):i + 6]
        if any(w.startswith(c) for w in window for c in _BC_CHANGE_WORDS):
            out.append(float(m.group(1)))
    return sorted(set(out))


def _bc_stated_counts(text):
    """[(N, noun)] for 'N NOUNS' / 'EIGHT FACTORS' in chart copy —
    never 'N OF M' (a part of a whole)."""
    out = []
    toks = _bc_words(text)
    for i, w in enumerate(toks[:-1]):
        n = int(w) if w.isdigit() else _BC_NUMBER_WORDS.get(w)
        if n is None or n < 2:
            continue
        nxt = toks[i + 1]
        if nxt == "of" or (i > 0 and toks[i - 1] == "of"):
            continue
        if len(nxt) >= 3 and nxt.endswith("s") and not nxt.isdigit():
            out.append((n, nxt))
    return out


def check_chart_quantities(v, shots, ep_num):
    """Accurate charts (owner 2026-12-31): labelled exact values on a
    titled true scale; relative changes drawn as two magnitudes;
    stated counts equal the items drawn."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    era = (f"accurate charts (broadcast standard 2026-12-31, from "
           f"episode {BROADCAST_STANDARD_FROM_EPISODE})")
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        tpl = s.get("template")
        if tpl not in BC_COMPARISON_TEMPLATES:
            continue
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        items = _bc_chart_items(s)
        title = _bc_text(props.get("title"))
        if not title or not title.strip():
            v.add(f"{sid}: {era}: {tpl} needs props.title naming the "
                  f"quantity and its unit — the scale's label",
                  check_id=cid)
        for i, it in enumerate(items):
            if not (isinstance(it.get("label"), str)
                    and it["label"].strip()):
                v.add(f"{sid}: {era}: {tpl} item {i} has no label",
                      check_id=cid)
            if isinstance(it.get("value"), (int, float)) \
                    and not (isinstance(it.get("valueText"), str)
                             and it["valueText"].strip()):
                v.add(f"{sid}: {era}: {tpl} item {i} "
                      f"{it.get('label')!r} draws {it['value']} with no "
                      f"exact valueText", check_id=cid)
        copy = " ".join(t for t in (
            title, _bc_text(props.get("caption")),
            _bc_text(props.get("label")),
            ch.get("countText") if isinstance(ch.get("countText"), str)
            else None) if t)
        values = [float(it["value"]) for it in items
                  if isinstance(it.get("value"), (int, float))
                  and not isinstance(it.get("value"), bool)]
        for pct in _bc_percent_changes(copy + " " + _bc_narration(s)):
            part_whole = (
                isinstance(ch.get("highlighted"), (int, float))
                and isinstance(ch.get("total"), (int, float))
                and abs(float(ch["highlighted"]) - pct) < 1e-6
                and abs(float(ch["total"]) - 100.0) < 1e-6) or (
                any(abs(x - pct) < 1e-6 for x in values)
                and any(abs(x - 100.0) < 1e-6 for x in values))
            ratios_ok = any(
                a > 0 and (abs(b / a - (1 + pct / 100.0)) <= 0.005
                           or abs(b / a - (1 - pct / 100.0)) <= 0.005)
                for a in values for b in values if a != b)
            if part_whole:
                v.add(f"{sid}: {era}: {tpl} draws the stated {pct:g}% "
                      f"change as {pct:g} of 100 — draw the two true "
                      f"magnitudes (base 100 vs {100 + pct:g})",
                      check_id=cid)
            elif not ratios_ok:
                v.add(f"{sid}: {era}: {tpl} does not draw the stated "
                      f"{pct:g}% change — its items must include two "
                      f"magnitudes in the ratio 1 +/- {pct / 100:g}",
                      check_id=cid)
        for n, noun in _bc_stated_counts(copy):
            total = sum(values) if values else None
            if n != len(items) and (total is None
                                    or abs(total - n) > 1e-6):
                v.add(f"{sid}: {era}: {tpl} copy states {n} {noun} but "
                      f"draws {len(items)} item(s) — the count in the "
                      f"copy equals the bars drawn", check_id=cid)


def check_spatial_orientation(v, shotlist, shots, ep_num):
    """Orientation lock (owner 2026-12-31): declared once per episode
    (shotlist.orientation {left, right}); no diagram mirrors it."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    era = (f"orientation lock (broadcast standard 2026-12-31, from "
           f"episode {BROADCAST_STANDARD_FROM_EPISODE})")
    lock = (shotlist or {}).get("orientation")
    spatial = []
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        texts = " ".join(t for _f, t, _n in bc_screen_copy(s)).upper()
        if s.get("template") == "MapShot" \
                or ch.get("kind") == "cross_section" \
                or any(re.search(rf"\b{c}\b", texts) for c in _BC_COMPASS):
            spatial.append(s)
    if not spatial:
        return
    if not (isinstance(lock, dict) and isinstance(lock.get("left"), str)
            and lock["left"].strip()
            and isinstance(lock.get("right"), str)
            and lock["right"].strip()):
        v.add(f"{spatial[0].get('shot_id')}: {era}: the episode shows "
              f"spatial diagrams but declares no shotlist orientation "
              f"{{left, right}} (e.g. SOUTH left, NORTH right)",
              check_id=cid)
        return
    left, right = lock["left"].strip().upper(), lock["right"].strip().upper()
    for s in spatial:
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        o = ch.get("orientation")
        if isinstance(o, dict) and (
                str(o.get("left", "")).strip().upper() != left
                or str(o.get("right", "")).strip().upper() != right):
            v.add(f"{sid}: {era}: cross-section orientation "
                  f"{o.get('left')!r}/{o.get('right')!r} mirrors the "
                  f"episode lock {left}/{right}", check_id=cid)
        dg = props.get("diagram")
        if isinstance(dg, dict) and isinstance(dg.get("nodes"), list):
            seq = [str(nd.get("text", "")).upper() + " "
                   + str(nd.get("sub", "")).upper()
                   for nd in dg["nodes"] if isinstance(nd, dict)]
            li = [i for i, t in enumerate(seq)
                  if re.search(rf"\b{re.escape(left)}\b", t)]
            ri = [i for i, t in enumerate(seq)
                  if re.search(rf"\b{re.escape(right)}\b", t)]
            if li and ri and min(li) > max(ri):
                v.add(f"{sid}: {era}: diagram reads {right} before "
                      f"{left} — mirrored against the locked "
                      f"orientation ({left} left, {right} right)",
                      check_id=cid)


def check_hero_anchors(v, shots, ep_num, pool_assets=None):
    """Episode anchors (owner 2026-12-31): 2-3 accurate hero
    cross-sections with member.source, plus real archival evidence
    (a licensed photo and a synced document quote)."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.template_contracts'
    era = (f"hero anchors (broadcast standard 2026-12-31, from episode "
           f"{BROADCAST_STANDARD_FROM_EPISODE})")
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    sections = {}
    photo = doc = False
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        if s.get("template") == "HeroObject" \
                and ch.get("kind") == "cross_section":
            member = ch.get("member") if isinstance(ch.get("member"), dict) \
                else {}
            if not (isinstance(member.get("source"), str)
                    and member["source"].strip()):
                v.add(f"{sid}: {era}: cross-section member "
                      f"{member.get('label')!r} needs member.source — "
                      f"the citation proving its real section profile",
                      check_id=cid)
            key = ch.get("section_id") or f"{sid}:{member.get('label')}"
            sections.setdefault(key, sid)
        if s.get("template") in VISUAL_PHOTO_TEMPLATES:
            entry = _pool_entry(s, pool_assets)
            if not _bc_is_generated(entry, s):
                photo = True
        q = props.get("quote")
        if s.get("template") == "QuoteCard" and isinstance(q, dict) \
                and q.get("origin") == "document" \
                and isinstance(q.get("sync"), dict):
            doc = True
    body = [s for s in shots or [] if isinstance(s, dict)
            and s.get("template") != "EndCard"]
    if not body:
        return
    first = body[0].get("shot_id")
    if not 2 <= len(sections) <= 3:
        v.add(f"{first}: {era}: the episode anchors on "
              f"{len(sections)} hero cross-section(s) "
              f"({sorted(sections)}) — anchor it on 2-3 accurate "
              f"HeroObject cross-sections (distinct chart.section_id)",
              check_id=cid)
    if not photo:
        v.add(f"{first}: {era}: no real archival photo — anchor the "
              f"episode on licensed photographs as well as diagrams",
              check_id=cid)
    if not doc:
        v.add(f"{first}: {era}: no synced document quote — highlight "
              f"the official line (origin 'document', quote.sync on the "
              f"spoken word)", check_id=cid)


def check_generic_metaphors(v, shots, ep_num, pool_assets=None):
    """Generic fallback metaphors (owner 2026-12-31): the maintained
    GENERIC_METAPHOR_RULES table, judged on generated backings and on
    every shot's own notes and screen copy."""
    if ep_num is None or ep_num < BROADCAST_STANDARD_FROM_EPISODE:
        return
    cid = 'validator.asset_binding_audit'
    era = (f"generic metaphor (broadcast standard 2026-12-31, from "
           f"episode {BROADCAST_STANDARD_FROM_EPISODE})")
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") == "EndCard":
            continue
        sid = s.get("shot_id")
        entry = _pool_entry(s, pool_assets)
        described = []
        if entry is not None and _bc_is_generated(entry, s):
            described += [str(entry.get(k) or "") for k in
                          ("file", "subject", "identity", "description",
                           "tags")]
            asset = s.get("asset")
            if isinstance(asset, dict):
                described.append(str(asset.get("file") or ""))
        described.append(str(s.get("notes") or ""))
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        dg = props.get("diagram")
        if isinstance(dg, dict):
            described += [str(nd.get("icon") or "")
                          for nd in dg.get("nodes") or []
                          if isinstance(nd, dict)]
        blob = " ".join(described).lower().replace("_", " ") \
            .replace("-", " ")
        context = (_bc_narration(s) + " " + " ".join(
            t for _f, t, _n in bc_screen_copy(s)) + " " + blob).lower()
        has_value = bool(re.search(r"\d", " ".join(
            t for _f, t, _n in bc_screen_copy(s))))
        for rule in GENERIC_METAPHOR_RULES:
            if not re.search(rule["match"], blob):
                continue
            if rule.get("context") and not re.search(rule["context"],
                                                     context):
                continue
            if rule.get("needs_value") and has_value:
                continue
            v.add(f"{sid}: {era} [{rule['id']}]: {rule['why']}",
                  check_id=cid)


# HERO SECTION STAGES (owner order 2026-12-30, Hero Object PR #2):
# a HeroObject cross_section that declares chart.section_id +
# chart.stage is one appearance of the episode's recurring hero
# member. Over the shotlist (shot order) the appearances of one
# section_id carry stages 1, 2, 3 ..., keep the same member and
# crack position, and are CUMULATIVE: every stage of the previous
# appearance is carried unchanged (same phase/label/figure, marked
# carried: true, no beat, standing complete from the first frame)
# and the appearance adds >= 1 new stage on its own beat, later in
# the canonical load -> stress -> crack -> failure order than
# anything carried. So load and stress never step back, the crack
# never shortens, and failure is terminal: nothing follows a failed
# member. (#27's grammar has no unload phase, so no documented
# unload exists to exempt.) check_id validator.template_caps_totals.
# ---------------------------------------------------------------------------
# E10 DELTA FIXES (owner order 2026-12-31, second PR after the broadcast
# standard; judged from DELTA_FIXES_FROM_EPISODE = 10 — E10 FIU Bridge is
# re-rendered under them, E09 and earlier are sealed and never re-judged).
# Each rule rides an existing core check id, so preflight exits 1.
#
#   1 ticks     unit order on chart copy is broadcast style: $2B, $1.5B,
#               200%, never "$B2" or "%200" (the renderer's one shared
#               axis formatter is src/format.mjs formatAxisTick).
#   2 slope     a slope chart is only for real change over time: both
#               endpoint labels name a time (year, month, quarter, FY,
#               day/week), they differ, and at least one line moves.
#   3 bars      no duplicate or synonymous items in one chart — the
#               maintained BAR_SYNONYM_GROUPS table folds synonyms.
#   4 centre    a single waffle (UnitGrid/UnitGrid2) is one centred group
#               in the 16:9 frame: chart.align 'center' (layout.mjs
#               unitGridOriginX); BarChart already spans the plot.
#   5 copy      no double qualifier ("OVER >$8B"), no dangling or
#               concatenated label ("TAKEN OVER"), no keyword-chunk box
#               ("INVESTORS MEANWHILE"), no spelled-out numeral subtitle
#               ("ONE HUNDRED EIGHTEEN %") — a numeral with concise
#               context instead ("118% OVER DESIGN").
#   6 archival  one archival photo appears at most ARCHIVAL_REUSE_MAX (2)
#               times; each use of a reused photo declares asset.line,
#               the spoken words it illustrates, found in that shot's
#               narration, and the uses carry different lines.
#   7 excerpt   a document QuoteCard shows its source as a readable
#               props.source_excerpt {lines, highlight, citation}
#               (highlighted line >= 36 px at 1080p, the owner's floor
#               being 30 px), not the tiny corner source_chip — this
#               amends RULES S23's source_chip from Episode 10.
# ---------------------------------------------------------------------------
DELTA_FIXES_FROM_EPISODE = 10
ARCHIVAL_REUSE_MAX = 2
EXCERPT_HIGHLIGHT_MIN_PX_AT_1080 = 30

_DX_UNIT_BEFORE_NUMBER = re.compile(
    r"(?<![A-Za-z0-9])(?:%\s*\d|[$£€¥]\s*[KMBTkmbt]\s*\d)")
_DX_TIME = re.compile(
    r"(?i)\b(?:1[5-9]\d\d|20\d\d|'\d\d|FY\s*\d{2,4}|Q[1-4]|H[12]|"
    r"JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUNE?|"
    r"JULY?|AUG(?:UST)?|SEPT?(?:EMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|"
    r"DEC(?:EMBER)?|DAY\s*\d+|WEEK\s*\d+|MONTH\s*\d+|YEAR\s*\d+|"
    r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{1,2}:\d{2})\b")

#: The maintained synonym table (owner 2026-12-31): labels whose
#: words fold to the same group ids are the same bar twice.
BAR_SYNONYM_GROUPS = (
    ("deaths", ("DEATH", "DEATHS", "FATALITY", "FATALITIES", "KILLED",
                "DEAD", "LIVES LOST")),
    ("injured", ("INJURED", "INJURY", "INJURIES", "HURT", "WOUNDED")),
    ("cost", ("COST", "COSTS", "PRICE", "SPEND", "SPENDING", "EXPENSE",
              "EXPENSES", "OUTLAY")),
    ("estimate", ("ESTIMATE", "ESTIMATED", "PROJECTED", "PROJECTION",
                  "FORECAST", "PREDICTED", "EXPECTED")),
    ("actual", ("ACTUAL", "REAL", "MEASURED", "OBSERVED", "TRUE")),
    ("workers", ("WORKERS", "WORKER", "EMPLOYEES", "EMPLOYEE", "STAFF",
                 "PERSONNEL", "WORKFORCE")),
    ("total", ("TOTAL", "OVERALL", "ALL", "SUM", "COMBINED")),
    ("loss", ("LOSS", "LOSSES", "DEFICIT", "SHORTFALL")),
    ("profit", ("PROFIT", "PROFITS", "EARNINGS", "GAIN", "GAINS")),
    ("revenue", ("REVENUE", "REVENUES", "SALES", "TURNOVER")),
    ("debt", ("DEBT", "DEBTS", "BORROWING", "BORROWINGS", "LIABILITIES")),
    ("investors", ("INVESTORS", "INVESTOR", "SHAREHOLDERS",
                   "SHAREHOLDER", "STOCKHOLDERS", "STOCKHOLDER")),
    ("start", ("START", "BEGINNING", "BEFORE", "INITIAL", "ORIGINAL",
               "PRIOR")),
    ("end", ("END", "FINAL", "AFTER", "ENDING")),
)
_DX_SYN = {}
for _gid, _words in BAR_SYNONYM_GROUPS:
    for _w in _words:
        _DX_SYN[_w] = _gid
_DX_LABEL_STOP = frozenset({"THE", "OF", "A", "AN", "IN", "ON", "AT",
                            "FOR", "TO", "AND", "&"})

_DX_QUAL_WORDS = ("MORE THAN", "LESS THAN", "FEWER THAN", "AT LEAST",
                  "AT MOST", "UP TO", "OVER", "UNDER", "ABOVE", "BELOW",
                  "NEARLY", "ALMOST", "ABOUT", "AROUND", "ROUGHLY",
                  "APPROXIMATELY", "APPROX", "CIRCA", "SOME", "JUST")
_DX_QUAL_SYMBOLS = (">", "<", "≥", "≤", "~", "≈", "+")
_DX_DANGLING_END = frozenset({
    "OVER", "UP", "OUT", "OFF", "DOWN", "IN", "ON", "BY", "TO", "OF",
    "FOR", "WITH", "FROM", "AT", "AND", "OR", "THE", "A", "AN", "INTO",
    "ONTO", "VIA", "THAN", "AS", "BUT"})
_DX_CONNECTIVES = frozenset({
    "MEANWHILE", "HOWEVER", "THEREFORE", "MOREOVER", "FURTHERMORE",
    "NEVERTHELESS", "NONETHELESS", "CONSEQUENTLY", "ADDITIONALLY",
    "INSTEAD", "THUS", "HENCE", "MEANTIME", "OTHERWISE", "LIKEWISE",
    "ACCORDINGLY", "BESIDES", "SUBSEQUENTLY", "ALTERNATIVELY"})
_DX_NUMBER_WORDS = frozenset({
    "ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN",
    "EIGHT", "NINE", "TEN", "ELEVEN", "TWELVE", "THIRTEEN", "FOURTEEN",
    "FIFTEEN", "SIXTEEN", "SEVENTEEN", "EIGHTEEN", "NINETEEN", "TWENTY",
    "THIRTY", "FORTY", "FIFTY", "SIXTY", "SEVENTY", "EIGHTY", "NINETY",
    "HUNDRED", "THOUSAND", "MILLION", "BILLION", "TRILLION"})


def _dx_judged(ep_num):
    return ep_num is not None and ep_num >= DELTA_FIXES_FROM_EPISODE


def _dx_era(what):
    return (f"{what} (e10 delta fixes 2026-12-31, from episode "
            f"{DELTA_FIXES_FROM_EPISODE})")


def _dx_strings(x, path="chart"):
    """Every (path, string) inside a nested chart prop."""
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, val in x.items():
            if k in ("claim", "sync", "cue", "reveal", "out"):
                continue
            yield from _dx_strings(val, f"{path}.{k}")
    elif isinstance(x, list):
        for i, val in enumerate(x):
            yield from _dx_strings(val, f"{path}[{i}]")


def check_axis_unit_order(v, shots, ep_num):
    """Fix 1: chart copy never puts the unit ahead of the number."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _dx_era("broadcast number format")
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        texts = list(_dx_strings(props.get("chart"), "chart"))
        texts += [(f, t) for f, t, _n in bc_screen_copy(s)
                  if f != "quote"]
        seen = set()
        for path, t in texts:
            if (path, t) in seen:
                continue
            seen.add((path, t))
            if _DX_UNIT_BEFORE_NUMBER.search(t):
                v.add(f"{s.get('shot_id')}: {era}: {path} {t!r} puts "
                      f"the unit before the number — write $2B, $1.5B, "
                      f"200%, never $B2 or %200", check_id=cid)


def check_slope_time(v, shots, ep_num):
    """Fix 2: a slope chart only for real change over time."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _dx_era("slope = change over time")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") not in (
                "SlopeChart", "SlopeChart2"):
            continue
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        b = str(ch.get("beforeLabel") or "")
        a = str(ch.get("afterLabel") or "")
        for side, lab in (("beforeLabel", b), ("afterLabel", a)):
            if not _DX_TIME.search(lab):
                v.add(f"{sid}: {era}: {side} {lab!r} names no time — "
                      f"a slope chart shows change between two moments "
                      f"(a year, month, quarter, FY, day); a comparison "
                      f"of categories is a BarChart or AreaCompare",
                      check_id=cid)
        if b and a and b.strip().upper() == a.strip().upper():
            v.add(f"{sid}: {era}: identical endpoints {b!r} — nothing "
                  f"changed over time", check_id=cid)
        lines = [ln for ln in ch.get("lines") or []
                 if isinstance(ln, dict)]
        if _r3_judged(ep_num):
            # Render #3 mirror (2027-01-01): decided PER LINE — any one
            # flat line (identical endpoints) is refused, not only an
            # all-flat chart.
            for ln in lines:
                if ln.get("before") == ln.get("after"):
                    v.add(f"{sid}: {_r3_era('no flat slope lines')}: line "
                          f"{ln.get('label')!r} is flat ({ln.get('before')!r}"
                          f" -> {ln.get('after')!r}) — a line with identical "
                          f"endpoints shows no change; drop it or state the "
                          f"number on a NumberCard2", check_id=cid)
        elif lines and all(ln.get("before") == ln.get("after")
                           for ln in lines):
            v.add(f"{sid}: {era}: every line is flat (before == after) "
                  f"— a slope chart with no change says nothing; use a "
                  f"NumberCard or a BarChart", check_id=cid)


def _dx_label_key(label):
    words = re.findall(r"[A-Za-z0-9]+", str(label or "").upper())
    text = " ".join(words)
    # fold multi-word synonyms first
    for w, gid in _DX_SYN.items():
        if " " in w and re.search(rf"\b{w}\b", text):
            text = re.sub(rf"\b{w}\b", f"@{gid}", text)
    key = []
    for w in text.split():
        if w in _DX_LABEL_STOP:
            continue
        if w.startswith("@"):
            key.append(w)
            continue
        if w in _DX_SYN:
            key.append("@" + _DX_SYN[w])
            continue
        if len(w) > 3 and w.endswith("S") and not w.endswith("SS"):
            w = w[:-1]
        key.append("@" + _DX_SYN[w] if w in _DX_SYN else w)
    return tuple(key)


def check_duplicate_bars(v, shots, ep_num):
    """Fix 3: no duplicate or synonymous bars in one chart."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _dx_era("distinct chart items")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") not in (
                BC_COMPARISON_TEMPLATES | {"BarChart"}):
            continue
        sid = s.get("shot_id")
        if s.get("template") == "AreaCompare" and _r3_judged(ep_num):
            n_items = len(_bc_chart_items(s))
            if n_items == 2:
                v.add(f"{sid}: {_r3_era('no 1-vs-1 AreaCompare')}: an "
                      f"AreaCompare of exactly two items is a filler "
                      f"comparison — say the two numbers (NumberCard2) or "
                      f"show the real mechanism", check_id=cid)
        seen = {}
        for it in _bc_chart_items(s):
            lab = it.get("label")
            if not isinstance(lab, str) or not lab.strip():
                continue
            key = _dx_label_key(lab)
            if not key:
                continue
            if key in seen:
                first = seen[key]
                how = "the same bar twice" if first.strip().upper() \
                    == lab.strip().upper() else "synonyms of one bar"
                v.add(f"{sid}: {era}: items {first!r} and {lab!r} are "
                      f"{how} (BAR_SYNONYM_GROUPS) — draw each quantity "
                      f"once", check_id=cid)
            else:
                seen[key] = lab


def check_single_chart_centered(v, shots, ep_num):
    """Fix 4: a single waffle is one group centred in the frame."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _dx_era("single chart centred")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") not in (
                "UnitGrid", "UnitGrid2"):
            continue
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        ch = props.get("chart") if isinstance(props.get("chart"), dict) \
            else {}
        if ch.get("align") != "center":
            v.add(f"{s.get('shot_id')}: {era}: {s.get('template')} is "
                  f"left-pinned — set chart.align 'center' so grid + "
                  f"readout sit as one group centred in the 16:9 frame",
                  check_id=cid)
        if _r3_judged(ep_num):
            why = waffle_unit_problem(ch)
            if why:
                v.add(f"{s.get('shot_id')}: {_r3_era('waffle = percentage')}"
                      f": {why}", check_id=cid)


def _dx_copy_problems(text):
    """[why] for one on-screen string (fix 5)."""
    out = []
    up = str(text or "").upper()
    # double qualifier: two qualifiers on one number
    toks = re.findall(r"MORE THAN|LESS THAN|FEWER THAN|AT LEAST|AT MOST|"
                      r"UP TO|[A-Z]+|[0-9][0-9.,]*|[>≥<≤~≈+$£€¥%]", up)
    i = 0
    quals = []
    for t in toks:
        if t in _DX_QUAL_WORDS or t in _DX_QUAL_SYMBOLS[:-1]:
            quals.append(t)
        elif t in ("BY", "$", "£", "€", "¥"):
            continue
        elif re.match(r"[0-9]", t):
            if len(quals) >= 2:
                out.append(f"double qualifier {' '.join(quals)!r} on one "
                           f"number — keep one")
            quals = []
        else:
            quals = []
    if re.search(r"(?:MORE THAN|LESS THAN|OVER|UNDER|ABOVE|BELOW|"
                 r"NEARLY|ALMOST|ABOUT|AROUND|UP TO|AT LEAST|[>≥~≈])\s*"
                 r"[$£€¥]?\s*[0-9][0-9.,]*\s*[KMBT%]?\s*\+", up):
        out.append("double qualifier: a qualifier word and a trailing "
                   "'+' on one number — keep one")
    words = re.findall(r"[A-Z0-9%$]+(?:['’][A-Z]+)?", up)
    nwords = len(words)
    if 1 <= nwords <= 4 and words[-1] in _DX_DANGLING_END \
            and not re.search(r"[0-9]", up):
        out.append(f"dangling label ending on {words[-1]!r} — a "
                   f"concatenated fragment, not a statement; give it "
                   f"its object or rewrite it")
    if 2 <= nwords <= 4 and any(w in _DX_CONNECTIVES for w in words):
        out.append("keyword-chunk box (a narration connective stuck to a "
                   "keyword) — write the point as a short statement")
    run = 0
    best = 0
    for w in words:
        run = run + 1 if w in _DX_NUMBER_WORDS else 0
        best = max(best, run)
    if best >= 2 or re.search(
            r"\b(?:" + "|".join(sorted(_DX_NUMBER_WORDS)) +
            r")\s*(?:%|PERCENT\b|PER CENT\b)", up):
        out.append("spelled-out numeral subtitle — put the numeral on "
                   "screen with concise context (118% OVER DESIGN)")
    return out


def check_copy_quality(v, shots, ep_num):
    """Fix 5: copy checks over every on-screen string except a
    verbatim/authored quote (the quote's own words are governed by
    check_authored_copy and the A3 text-fidelity gate)."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.text_fidelity'
    era = _dx_era("copy checks")
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") == "EndCard":
            continue
        for field, text, _node in bc_screen_copy(s):
            if field == "quote":
                continue
            for why in _dx_copy_problems(text):
                v.add(f"{s.get('shot_id')}: {era}: {field} {text!r}: "
                      f"{why}", check_id=cid)


def check_archival_reuse(v, shots, ep_num, pool_assets=None):
    """Fix 6: an archival photo appears at most twice per episode,
    each use of a reused photo linked to its spoken line."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.asset_binding_audit'
    era = _dx_era("archival reuse")
    uses = {}
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") == "EndCard":
            continue
        asset = s.get("asset")
        name = asset.get("file") if isinstance(asset, dict) else None
        if not name:
            continue
        entry = _pool_entry(s, pool_assets)
        if _bc_is_generated(entry, s):
            continue
        uses.setdefault(name, []).append(s)
    for name, ss in uses.items():
        if len(ss) > ARCHIVAL_REUSE_MAX:
            v.add(f"{ss[0].get('shot_id')}: {era}: archival photo "
                  f"{name!r} is used {len(ss)} times "
                  f"({', '.join(str(x.get('shot_id')) for x in ss)}) — "
                  f"at most {ARCHIVAL_REUSE_MAX} per episode",
                  check_id=cid)
        if len(ss) < 2:
            continue
        lines = {}
        for x in ss:
            sid = x.get("shot_id")
            line = x["asset"].get("line")
            if not (isinstance(line, str) and line.strip()):
                v.add(f"{sid}: {era}: reused archival photo {name!r} "
                      f"needs asset.line — the spoken words this use "
                      f"illustrates", check_id=cid)
                continue
            nar = " ".join(_bc_words(_bc_narration(x)))
            if " ".join(_bc_words(line)) not in nar:
                v.add(f"{sid}: {era}: asset.line {line!r} is not spoken "
                      f"in this shot's narration — each use links to "
                      f"its own narration line", check_id=cid)
            key = " ".join(_bc_words(line))
            if key in lines:
                v.add(f"{sid}: {era}: reused archival photo {name!r} "
                      f"carries the same line as {lines[key]} — a reuse "
                      f"must illustrate a different spoken line",
                      check_id=cid)
            lines.setdefault(key, sid)


def check_source_excerpt(v, shots, ep_num):
    """Fix 7: a readable highlighted excerpt replaces the corner
    source_chip (amends RULES S23 from Episode 10)."""
    if not _dx_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _dx_era("readable source excerpt")
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("shot_id")
        props = s.get("props") if isinstance(s.get("props"), dict) \
            else {}
        if props.get("source_chip") is not None:
            v.add(f"{sid}: {era}: props.source_chip (a tiny corner scan "
                  f"thumbnail) is replaced — show the passage as "
                  f"props.source_excerpt {{lines, highlight, citation}} "
                  f"(RULES S23 amended 2026-12-31)", check_id=cid)
        ex = props.get("source_excerpt")
        if ex is None:
            continue
        if s.get("template") != "QuoteCard":
            v.add(f"{sid}: {era}: source_excerpt rides only on a "
                  f"QuoteCard, not {s.get('template')}", check_id=cid)
            continue
        lines = ex.get("lines") if isinstance(ex, dict) else None
        if not (isinstance(lines, list) and 1 <= len(lines) <= 3
                and all(isinstance(t, str) and t.strip() for t in lines)):
            v.add(f"{sid}: {era}: source_excerpt.lines must be 1..3 "
                  f"non-empty lines of the printed passage", check_id=cid)
            continue
        hi = ex.get("highlight", 0)
        if isinstance(hi, str):
            pass  # text-locked form: judged by check_text_locked_highlights
        elif not isinstance(hi, int) or isinstance(hi, bool) \
                or not 0 <= hi < len(lines):
            v.add(f"{sid}: {era}: source_excerpt.highlight must index "
                  f"one of its lines", check_id=cid)
        if not (isinstance(ex.get("citation"), str)
                and ex["citation"].strip()):
            v.add(f"{sid}: {era}: source_excerpt.citation is required — "
                  f"the citation text stays", check_id=cid)


def check_delta_fixes(v, shots, ep_num, pool_assets=None):
    """The seven e10 delta fixes, in one call (wired in main())."""
    check_axis_unit_order(v, shots, ep_num)
    check_slope_time(v, shots, ep_num)
    check_duplicate_bars(v, shots, ep_num)
    check_single_chart_centered(v, shots, ep_num)
    check_copy_quality(v, shots, ep_num)
    check_archival_reuse(v, shots, ep_num, pool_assets=pool_assets)
    check_source_excerpt(v, shots, ep_num)
    check_render3_fixes(v, shots, ep_num)

# ---------------------------------------------------------------------------
# RENDER #3 MIRROR (owner order 2027-01-01): the Time And Ledger E38
# Render #3 fixes, mirrored. They bind from RENDER3_FIXES_FROM_EPISODE
# = 11 — E10 FIU Bridge already rendered (render run 53113295675 built
# all 19 chunks at 710fbe02), so E11 is the next unrendered episode;
# E10 and earlier are never newly failed. Each rule rides an existing
# core check id, so preflight exits 1.
#
#   a text lock  a highlight is locked to TEXT. A QuoteCard
#                source_excerpt.highlight is the exact quoted substring
#                (a string; one exact occurrence in the excerpt lines;
#                for a document quote it is the quote itself). A banded
#                DocPage carries props.text_lock {quote, words|ocr} and
#                its band_derived is the OCR word-box derivation of that
#                exact substring (tools/text_lock.py); no OCR words =
#                refused. Raw highlight pixel coordinates with no text
#                lock are refused.
#   b fatigue    quantitative charts (Bar, Line, Slope, AreaCompare,
#                Donut, Waffle by this repo's names) are at most 25 % of
#                the shots, never more than 2 in a row; a 1-vs-1
#                AreaCompare (exactly two items) is refused; a waffle is
#                a percentage or it is refused; a slope line with
#                identical endpoints is refused per line (extends
#                check_slope_time / check_duplicate_bars /
#                check_single_chart_centered).
# ---------------------------------------------------------------------------
RENDER3_FIXES_FROM_EPISODE = 11


#: Two-part seam continuity (port from Time And Ledger, owner 2027-01-01,
#: after E11 Pass 2 still reported a voice shift with the seed locked):
#: from this episode the packet carries build/vo-seam.json, a PASS
#: voice_hygiene seam record whose two part hashes are journal OK rows of
#: one sampling session (same seed, same temperature). E10 and earlier
#: are sealed and never newly fail.
VOICE_SEAM_FROM_EPISODE = 11


def _voice_hygiene():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]
                           / "SYSTEM" / "scripts" / "python"))
    import voice_hygiene as _vh
    return _vh


def check_voice_seam(v, ep_num, voice_rows, seam_record=None,
                     seam_seen=False):
    """From VOICE_SEAM_FROM_EPISODE: the measured, session-bound
    two-part seam (voice_hygiene.seam_record_problems)."""
    if ep_num is None or ep_num < VOICE_SEAM_FROM_EPISODE:
        return
    for p in _voice_hygiene().seam_record_problems(
            seam_record if seam_seen else None, voice_rows or []):
        v.add("voice seam: " + p + " (packet build/vo-seam.json)")
QUANT_CHART_TEMPLATES = frozenset({
    "BarChart", "LineChart", "AnimatedLineChart", "DualLineChart",
    "DualLineChart2", "SlopeChart", "SlopeChart2", "AreaCompare",
    "ShareDonut", "ShareDonut2", "UnitGrid", "UnitGrid2"})
QUANT_CHART_MAX_SHARE_PCT = 25.0
QUANT_CHART_MAX_CONSECUTIVE = 2
#: Highlight geometry keys that are raw pixel/fraction coordinates.
RAW_HIGHLIGHT_KEYS = ("highlight_box", "highlight_rect", "highlight_boxes",
                      "highlight_px", "box", "boxes", "rect", "band_derived")
_WAFFLE_NON_PERCENT_UNITS = re.compile(
    r"(?i)\b(?:SECONDS?|MINUTES?|HOURS?|DAYS?|WEEKS?|MONTHS?|YEARS?|"
    r"DECADES?|TONS?|TONNES?|FEET|FT|METERS?|MILES?|PEOPLE|WORKERS?|"
    r"DEATHS?|LIVES|FLIGHTS?|CYCLES?|LANES?|UNITS?|DOLLARS?|USD|\$)")
_QUOTE_MARKS = "\"'“”‘’…. "


def _r3_judged(ep_num):
    return ep_num is not None and ep_num >= RENDER3_FIXES_FROM_EPISODE


def _r3_era(what):
    return (f"{what} (render #3 mirror 2027-01-01, from episode "
            f"{RENDER3_FIXES_FROM_EPISODE})")


def waffle_unit_problem(ch):
    """Why a waffle (UnitGrid/UnitGrid2) chart is not a percentage, or
    None. A waffle cell is 1 %: total 100, a '%' (or chart.unit '%'/
    'percent') on its readout, and no other unit named."""
    if not isinstance(ch, dict):
        return "waffle chart props missing"
    states = [ch] + [x for x in (ch.get("states") or []) if isinstance(x, dict)]
    texts = []
    for st in states:
        for k in ("countText", "valueText", "label", "unit"):
            if isinstance(st.get(k), str):
                texts.append(st[k])
    total = ch.get("total")
    if total != 100:
        return (f"a waffle is a percentage (100 cells, 1 % each); total "
                f"{total!r} makes a cell mean something else — use a "
                f"NumberCard2 or a counted diagram")
    unit = str(ch.get("unit") or "").strip().lower()
    hit = next((t for t in texts if _WAFFLE_NON_PERCENT_UNITS.search(t)), None)
    if hit:
        return (f"waffle readout {hit!r} names a non-percentage unit — a "
                f"waffle of months/people/tons is refused; state it as a "
                f"NumberCard2")
    if unit not in ("%", "percent", "pct") and not any(
            "%" in t or re.search(r"(?i)\bper ?cent\b", t) for t in texts):
        return ("waffle readout carries no '%' (or chart.unit '%') — a "
                "waffle cell is 1 %; write '41%' or declare chart.unit '%'")
    return None


def check_chart_fatigue(v, shots, ep_num):
    """Fix b: quantitative charts <= 25 % of shots, never > 2 in a row."""
    if not _r3_judged(ep_num):
        return
    cid = 'validator.template_contracts'
    era = _r3_era("chart fatigue")
    seq = [s for s in shots or []
           if isinstance(s, dict) and s.get("template") != "EndCard"]
    if not seq:
        return
    quant = [s for s in seq if s.get("template") in QUANT_CHART_TEMPLATES]
    share = 100.0 * len(quant) / len(seq)
    if share > QUANT_CHART_MAX_SHARE_PCT + 1e-9:
        v.add(f"{quant[0].get('shot_id')}: {era}: {len(quant)} of "
              f"{len(seq)} shots ({share:.1f}%) are quantitative charts — "
              f"at most {QUANT_CHART_MAX_SHARE_PCT:.0f}%; replace the "
              f"weakest with the document, the mechanism or the people",
              check_id=cid)
    run = []
    for s in seq + [None]:
        if s is not None and s.get("template") in QUANT_CHART_TEMPLATES:
            run.append(s)
            continue
        if len(run) > QUANT_CHART_MAX_CONSECUTIVE:
            v.add(f"{run[0].get('shot_id')}: {era}: {len(run)} quantitative "
                  f"charts in a row ({', '.join(str(x.get('shot_id')) for x in run)})"
                  f" — never more than {QUANT_CHART_MAX_CONSECUTIVE} "
                  f"consecutive", check_id=cid)
        run = []


def _strip_quote(text):
    return _collapse_ws(str(text or "")).strip(_QUOTE_MARKS)


def _collapse_ws(text):
    return re.sub(r"\s+", " ", _unicodedata.normalize("NFC", text)).strip()


def _ocr_words(lock, base_dir=None):
    """(words, why) for a text_lock: inline words, else an OCR file."""
    words = lock.get("words")
    if isinstance(words, list):
        return words, None
    ocr = lock.get("ocr")
    if isinstance(ocr, str) and ocr.strip():
        path = Path(ocr)
        if not path.is_absolute() and base_dir is not None:
            path = Path(base_dir) / path
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return None, f"text_lock.ocr {ocr!r} unreadable ({exc})"
        words = doc.get("words") if isinstance(doc, dict) else doc
        return (words, None) if isinstance(words, list) else \
            (None, f"text_lock.ocr {ocr!r} holds no word list")
    return None, ("no OCR word boxes (text_lock.words or text_lock.ocr) — "
                  "a highlight on a scan derives from OCR words matching "
                  "the exact quote; without them it is refused")


def check_text_locked_highlights(v, shots, ep_num, base_dir=None):
    """Fix a: every highlight is locked to text, never to pixels."""
    if not _r3_judged(ep_num):
        return
    import text_lock as _tl
    era = _r3_era("text-locked highlight")
    for s in shots or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("shot_id")
        tpl = s.get("template")
        props = s.get("props") if isinstance(s.get("props"), dict) else {}
        lock = props.get("text_lock")
        # raw pixel coordinates with no text lock
        if not isinstance(lock, dict):
            for key in RAW_HIGHLIGHT_KEYS:
                if key in props:
                    v.add(f"{sid}: {era}: props.{key} is a raw highlight "
                          f"coordinate with no text lock — name the exact "
                          f"quoted words (props.text_lock) and derive the "
                          f"box from them", check_id='validator.docpage_band_derivation')
        ex = props.get("source_excerpt")
        if isinstance(ex, dict) and "highlight" in ex:
            hi = ex.get("highlight")
            if not isinstance(hi, str):
                v.add(f"{sid}: {era}: source_excerpt.highlight {hi!r} marks "
                      f"a whole line or a position — write the exact quoted "
                      f"substring as a string; only its words are "
                      f"highlighted", check_id='validator.template_contracts')
            else:
                try:
                    _tl.excerpt_spans(ex.get("lines"), hi)
                except _tl.TextLockError as exc:
                    v.add(f"{sid}: {era}: source_excerpt {exc}",
                          check_id='validator.template_contracts')
                q = props.get("quote")
                if isinstance(q, dict) and q.get("origin") == "document" \
                        and isinstance(q.get("text"), str) \
                        and _strip_quote(q["text"]) != _strip_quote(hi):
                    v.add(f"{sid}: {era}: the highlighted excerpt words "
                          f"{_strip_quote(hi)!r} are not the quoted words "
                          f"{_strip_quote(q['text'])!r} — a document quote "
                          f"highlights exactly what it quotes, verbatim",
                          check_id='validator.template_contracts')
        if tpl == "DocPage" and props.get("passage") is not None:
            if not isinstance(lock, dict):
                v.add(f"{sid}: {era}: banded DocPage carries no "
                      f"props.text_lock {{quote, words|ocr}} — the band is "
                      f"derived from the OCR words of the exact quote, not "
                      f"from ink lines or authored pixels",
                      check_id='validator.docpage_band_derivation')
                continue
            words, why = _ocr_words(lock, base_dir)
            if why:
                v.add(f"{sid}: {era}: {why}",
                      check_id='validator.docpage_band_derivation')
                continue
            try:
                want = _tl.derive_band(words, lock.get("quote"),
                                       lock.get("occurrence"))
            except _tl.TextLockError as exc:
                v.add(f"{sid}: {era}: {exc}",
                      check_id='validator.docpage_band_derivation')
                continue
            got = props.get("band_derived")
            same = isinstance(got, dict) and got.get("method") == want["method"] \
                and got.get("rect") == want["rect"] \
                and got.get("lines") == want["lines"]
            if not same:
                v.add(f"{sid}: {era}: props.band_derived is not the text-lock "
                      f"derivation of {want['quote']!r} — record exactly "
                      f"{json.dumps({k: want[k] for k in ('method', 'rect', 'lines')})}"
                      f" (tools/text_lock.py band)",
                      check_id='validator.docpage_band_derivation')


def check_render3_fixes(v, shots, ep_num, base_dir=None):
    """The render #3 mirror rules not already folded into the e10
    checks (wired in check_delta_fixes and main())."""
    check_chart_fatigue(v, shots, ep_num)
    check_text_locked_highlights(v, shots, ep_num, base_dir=base_dir)


def _hero_stage_key(st):
    return (st.get("phase"), st.get("label"), st.get("value"),
            st.get("valueText"), st.get("claim"))


def check_hero_section_stages(v, shots):
    cid = 'validator.template_caps_totals'
    order = ("load", "stress", "crack", "failure")
    seen = {}
    for s in shots or []:
        if not isinstance(s, dict) or s.get("template") != "HeroObject":
            continue
        chart = (s.get("props") or {}).get("chart")
        if not isinstance(chart, dict) \
                or chart.get("kind") != "cross_section":
            continue
        xid, stage = chart.get("section_id"), chart.get("stage")
        if xid is None and stage is None:
            continue
        sid = s.get("shot_id")
        if not (isinstance(xid, str) and xid.strip()) or not (
                isinstance(stage, int) and not isinstance(stage, bool)
                and stage >= 1):
            v.add(f"{sid}: HeroObject section_id (non-empty string) "
                  f"and stage (integer >= 1) are declared together",
                  check_id=cid)
            continue
        stages = [x for x in chart.get("stages") or []
                  if isinstance(x, dict)]
        member = chart.get("member") or {}
        member = (member.get("label"), member.get("profile"),
                  chart.get("crack_at", 0.62))
        prev = seen.get(xid)
        want = prev["stage"] + 1 if prev else 1
        if stage != want:
            v.add(f"{sid}: section {xid!r} appears at stage {stage}; "
                  f"its appearances run 1, 2, 3 ... in shot order, so "
                  f"this one is stage {want}", check_id=cid)
        if prev and prev["failed"]:
            v.add(f"{sid}: section {xid!r} failed in {prev['shot']} — "
                  f"failure is terminal: nothing follows a failed "
                  f"member", check_id=cid)
        if prev and member != prev["member"]:
            v.add(f"{sid}: section {xid!r} stage {stage} changes the "
                  f"member / crack position {prev['member']} -> "
                  f"{member} — one hero object keeps its section",
                  check_id=cid)
        carried = [_hero_stage_key(x) for x in stages
                   if x.get("carried") is True]
        old = prev["stages"] if prev else []
        for k in old:
            if k not in carried:
                v.add(f"{sid}: section {xid!r} stage {stage} drops or "
                      f"changes the {k[0]} stage {k[1]!r} from "
                      f"{prev['shot']} — every earlier stage is carried "
                      f"unchanged (carried: true)", check_id=cid)
        for k in carried:
            if k not in old:
                v.add(f"{sid}: section {xid!r} stage {stage} marks the "
                      f"{k[0]} stage {k[1]!r} carried, but no earlier "
                      f"appearance reached it — a new stage plays on "
                      f"its own beat", check_id=cid)
        reached = max((order.index(k[0]) for k in old if k[0] in order),
                      default=-1)
        for x in stages:
            if x.get("carried") is True or x.get("phase") not in order:
                continue
            if order.index(x["phase"]) <= reached:
                v.add(f"{sid}: section {xid!r} stage {stage} plays "
                      f"{x['phase']} again after {prev['shot']} reached "
                      f"{order[reached]} — the progression never "
                      f"regresses (load/stress never step back, the "
                      f"crack never shortens)", check_id=cid)
        seen[xid] = {"stage": stage, "member": member, "shot": sid,
                     "stages": [_hero_stage_key(x) for x in stages],
                     "failed": prev is not None and prev["failed"]
                     or any(x.get("phase") == "failure"
                            for x in stages)}


def hero_photo_problems(path):
    """[] or why the hero photo at `path` fails the quality
    floor: width >= HERO_MIN_WIDTH_PX, height >=
    HERO_MIN_HEIGHT_PX, >= HERO_MIN_GRAY_LEVELS
    populated grey levels (>= HERO_LEVEL_POPULATED_SHARE of the
    pixels each) and >= HERO_MIN_MIDTONE_SHARE of pixels in
    luminance HERO_MIDTONE_LO..HERO_MIDTONE_HI."""
    import numpy as _np
    from PIL import Image
    with Image.open(path) as im:
        width, height = im.width, im.height
        grey = im.convert("L")
        scale = max(grey.width, grey.height) / HERO_SAMPLE_MAX_PX
        if scale > 1:
            grey = grey.resize((max(1, int(grey.width / scale)),
                                max(1, int(grey.height / scale))),
                               Image.NEAREST)
        hist = _np.bincount(_np.asarray(grey).ravel(), minlength=256)
    total = float(hist.sum()) or 1.0
    out = []
    if width < HERO_MIN_WIDTH_PX:
        out.append(f"{width} px wide, under the {HERO_MIN_WIDTH_PX} px "
                   f"hero floor")
    if height < HERO_MIN_HEIGHT_PX:
        out.append(f"{height} px tall, under the {HERO_MIN_HEIGHT_PX} "
                   f"px hero floor")
    levels = int((hist >= max(1.0, HERO_LEVEL_POPULATED_SHARE * total))
                 .sum())
    if levels < HERO_MIN_GRAY_LEVELS:
        out.append(f"{levels} populated grey levels (each >= "
                   f"{HERO_LEVEL_POPULATED_SHARE:.1%} of pixels), "
                   f"under {HERO_MIN_GRAY_LEVELS} — a binarized/"
                   f"photocopy tone")
    mid = float(hist[HERO_MIDTONE_LO:HERO_MIDTONE_HI + 1].sum()) / total
    if mid < HERO_MIN_MIDTONE_SHARE:
        out.append(f"{mid:.1%} of pixels in the midtones "
                   f"({HERO_MIDTONE_LO}..{HERO_MIDTONE_HI}), under "
                   f"{HERO_MIN_MIDTONE_SHARE:.0%}")
    return out


def check_hero_photo_quality(v, shots, ep_num, pool_assets=None,
                             assets_dir=None):
    """Hero photo quality gate (5) from VISUAL_SPEC_FROM_EPISODE —
    the single photo-quality check: every photo-role raster
    (visual_photo_role) is judged once per file on disk
    (generated in-house cards are not judged). No --assets-dir,
    or a missing file, is INCOMPLETE, never a pass."""
    if ep_num is None or ep_num < VISUAL_SPEC_FROM_EPISODE:
        return
    era = (f"hero photo quality (owner 2026-12-30, from episode "
           f"{VISUAL_SPEC_FROM_EPISODE})")
    cid = 'validator.asset_binding_audit'
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}
    judged = set()
    for s in shots or []:
        if not isinstance(s, dict) \
                or visual_photo_role(s, pool_assets) != "photo":
            continue
        name, entry = _allowlist_asset(s, pool_assets)
        if str(entry.get("license") or "").strip().lower() \
                == "generated in-house" or name in judged:
            continue
        judged.add(name)
        sid = s.get("shot_id")
        if not assets_dir:
            v.add_incomplete(f"{sid}: {era}: {name} unmeasured — no "
                             f"--assets-dir; photo quality is never "
                             f"assumed", check_id=cid)
            continue
        f = Path(assets_dir) / name
        if not f.is_file():
            v.add_incomplete(f"{sid}: {era}: {name} not found under "
                             f"--assets-dir; photo quality unmeasured",
                             check_id=cid)
            continue
        try:
            probs = hero_photo_problems(f)
        except Exception:  # undecodable: the asset checks own it
            probs = []
        if probs:
            v.add(f"{sid}: {era}: {s.get('template')} photo {name}: "
                  f"{'; '.join(probs)} — re-source a sharper, "
                  f"full-tone copy, rebuild the line in code, or for "
                  f"a document scan use a QuoteCard props.source_excerpt",
                  check_id=cid)


# Silent EndCard HARD gate (Phase 2 section 5, EndCard part,
# 2026-12-26; docs/RULES.md S24). v2.7 Group F made a silent
# EndCard representable but optional; measured on the sealed
# shotlists of the predecessor kit (E27/E28) the card covered
# the final word, and Blueprint Error E01's closing caption
# 'That is Challenger.' runs about 6 s into its EndCard. From
# TEMPLATE_DIVERSITY_FROM_EPISODE (Episode 3; E01-E02 sealed): the last shot
# MUST be an EndCard, NO EndCard may carry cue_ids, and the
# EndCard starts at least ENDCARD_SILENCE_GAP_S after the last
# spoken word ends, read from the sealed narration alignment
# (token 'end', the ASR atoms' 'end'). Unmeasurable (no usable
# alignment, or its final token untimed) is INCOMPLETE, never a
# pass. check_id validator.narration_coverage_tiling (core,
# word_sync) — the coverage loop's silent-EndCard home.
SILENT_ENDCARD_FROM_EPISODE = TEMPLATE_DIVERSITY_FROM_EPISODE
ENDCARD_SILENCE_GAP_S = 0.8


def _last_word_end(alignment):
    """(end seconds of the last spoken word, None) from the
    narration alignment, or (None, why) when it cannot be
    measured."""
    toks = _alignment_tokens(alignment)
    if not toks:
        return None, "no usable narration alignment (tokens)"

    def _num(x):
        return x if isinstance(x, (int, float)) \
            and not isinstance(x, bool) else None

    last = toks[-1]
    if _num(last.get("end")) is None:
        return None, (f"the alignment's final token "
                      f"{last.get('token')!r} is untimed, so the "
                      f"last word's end is not measured")
    ends = [_num(t.get("end")) for t in toks]
    atoms = alignment.get("atoms") if isinstance(alignment, dict) \
        else None
    if isinstance(atoms, list):
        ends += [_num(a.get("end")) for a in atoms
                 if isinstance(a, dict)]
    return max(e for e in ends if e is not None), None


def check_silent_endcard(v, shots, ep_num, alignment=None):
    if ep_num is None or ep_num < SILENT_ENDCARD_FROM_EPISODE:
        return
    seq = [s for s in shots or [] if isinstance(s, dict)]
    if not seq:
        return
    cid = 'validator.narration_coverage_tiling'
    era = (f"silent EndCard (Phase 2, from episode "
           f"{SILENT_ENDCARD_FROM_EPISODE})")
    for s in seq:
        if s.get("template") == "EndCard" and _shot_cue_ids(s):
            v.add(f"{s.get('shot_id')}: {era}: the EndCard carries "
                  f"cue_ids {_shot_cue_ids(s)} — the card is "
                  f"silent; end the final cue on the last "
                  f"narrated shot", check_id=cid)
    last = seq[-1]
    if last.get("template") != "EndCard":
        v.add(f"{era}: the last shot {last.get('shot_id')} is "
              f"{last.get('template')}, not a silent EndCard — "
              f"every episode ends on one", check_id=cid)
        return
    end, why = _last_word_end(alignment)
    if end is None:
        v.add_incomplete(
            f"{last.get('shot_id')}: {era}: the EndCard's "
            f"{ENDCARD_SILENCE_GAP_S}s silence after the last word "
            f"cannot be verified — {why}", check_id=cid)
        return
    start = last.get("start")
    if not isinstance(start, (int, float)) or \
            start < end + ENDCARD_SILENCE_GAP_S - 1e-6:
        v.add(f"{last.get('shot_id')}: {era}: the EndCard starts at "
              f"{start} s but the last spoken word ends at "
              f"{end:.3f} s — it must start at least "
              f"{ENDCARD_SILENCE_GAP_S} s later (>= "
              f"{end + ENDCARD_SILENCE_GAP_S:.3f} s): pad the "
              f"final cue's span with the trailing silence",
              check_id=cid)


# E03 visual-defect gates (owner order 2026-12-26, after the E3
# render 7KAd6PmNUpY): four machine-verifiable refusals that the
# local preflight catches in about a second, before any render.
# From Episode 3; E01 and E02 are sealed and never re-judged.
#   1. ASSET CLONES — two or more shots whose asset files share
#      one base stem once a trailing -a/-b/-c/-d (or _a.._d)
#      suffix is stripped: one photo dressed up as several (E3:
#      "...-postcard-dpla-a/-b/-c.jpg"), with "— DETAIL" /
#      "— CLOSE-UP" captions on the repeats.
#   2. 1-BIT / XEROX SCANS — an asset file on disk (when
#      --assets-dir is given) whose grey pixels sit > 85% at the
#      extremes (< 20 or > 235) with almost no midtones (both
#      ends present: a binarized fax/CCITT scan such as the NTSB
#      HAR-71-01 figures), or whose frame is > 75% blank white.
#      Generated in-house cards are never judged by it. From
#      Episode 10 a photo-role raster that check_hero_photo_quality
#      already refuses is reported only there (one finding).
#   3. DUMMY MAPSHOT PATHS — two or more MapShots sharing the
#      exact same path.points (E3: [[0.2,0.75],[0.5,0.5],
#      [0.8,0.3]] on eight maps), or a path whose points all lie
#      on the straight chord between its ends (no route bend).
#   4. INTERNAL STRINGS ON SCREEN — "fact-check" (pipeline
#      provenance) in an on-screen source/credit, a "RECAP"
#      prefix on an on-screen title/label, and a repeated
#      AreaCompare with the same (before.value, after.value).
VISUAL_DEFECTS_FROM_EPISODE = 3
_CLONE_SUFFIX = _re.compile(r"[-_][a-d]$", _re.IGNORECASE)
_REPEAT_CAPTION = _re.compile(
    r"\s[—–-]+\s*(DETAIL|CLOSE[- ]?UP)\s*$", _re.IGNORECASE)
SCAN_EXTREME_DARK = 20
SCAN_EXTREME_LIGHT = 235
SCAN_EXTREME_SHARE = 0.85
SCAN_END_MIN_SHARE = 0.01   # both ends present: binarized, not a dark card
SCAN_WHITE_SHARE = 0.75
SCAN_SAMPLE_MAX_PX = 800    # NEAREST downsample keeps pixel values
MAP_CHORD_TOLERANCE = 0.025
_INTERNAL_CREDIT = _re.compile(r"fact[- ]?check", _re.IGNORECASE)
_RECAP = _re.compile(r"^\s*RECAP\b", _re.IGNORECASE)
_ONSCREEN_CREDIT_KEYS = ("source", "credit", "sourceText",
                         "creditText")
_ONSCREEN_TEXT_KEYS = ("title", "label", "headline", "caption",
                       "text", "kicker", "eyebrow")


def _shot_asset_file(shot, pool_assets=None):
    asset = shot.get("asset")
    name = asset.get("file") if isinstance(asset, dict) else None
    aid = shot.get("asset_id")
    if not name and aid and isinstance(pool_assets, dict):
        entry = pool_assets.get(aid)
        if isinstance(entry, dict):
            name = entry.get("file")
    name = name or aid
    return name if isinstance(name, str) and name.strip() else None


def _clone_stem(name):
    stem = Path(name).stem
    return _CLONE_SUFFIX.sub("", stem).lower()


def _onscreen_strings(node, keys, _key=None):
    """(key, string) pairs under any of `keys`, recursively;
    a string under a text-bearing dict inherits its parent key
    (props.title.text -> 'title')."""
    out = []
    if isinstance(node, dict):
        for k, val in node.items():
            kk = k if k in keys else (_key if k == "text" else None)
            if isinstance(val, str):
                if kk in keys:
                    out.append((kk, val))
            else:
                out += _onscreen_strings(val, keys,
                                         kk if kk in keys else None)
    elif isinstance(node, list):
        for val in node:
            out += _onscreen_strings(val, keys, _key)
    return out


def scan_tone_problem(path):
    """None, or why the image at `path` reads as a 1-bit /
    xerox scan or a blank white frame (see the module note)."""
    from PIL import Image
    with Image.open(path) as im:
        grey = im.convert("L")
        scale = max(grey.width, grey.height) / SCAN_SAMPLE_MAX_PX
        if scale > 1:
            grey = grey.resize((max(1, int(grey.width / scale)),
                                max(1, int(grey.height / scale))),
                               Image.NEAREST)
        hist = grey.histogram()
    total = float(sum(hist)) or 1.0
    dark = sum(hist[:SCAN_EXTREME_DARK]) / total
    light = sum(hist[SCAN_EXTREME_LIGHT + 1:]) / total
    if light > SCAN_WHITE_SHARE:
        return (f"{light:.0%} of the frame is blank white "
                f"(> {SCAN_EXTREME_LIGHT}); cap {SCAN_WHITE_SHARE:.0%}")
    if dark + light > SCAN_EXTREME_SHARE \
            and min(dark, light) >= SCAN_END_MIN_SHARE:
        return (f"{dark + light:.0%} of grey pixels sit at the "
                f"extremes (< {SCAN_EXTREME_DARK} or > "
                f"{SCAN_EXTREME_LIGHT}) with {1 - dark - light:.0%} "
                f"midtones — a 1-bit binarized / fax scan; cap "
                f"{SCAN_EXTREME_SHARE:.0%}")
    return None


def _path_points(shot):
    path = (shot.get("props") or {}).get("path")
    pts = path.get("points") if isinstance(path, dict) else None
    if not isinstance(pts, list) or len(pts) < 2:
        return None
    out = []
    for p in pts:
        if not (isinstance(p, (list, tuple)) and len(p) == 2
                and all(isinstance(c, (int, float))
                        and not isinstance(c, bool) for c in p)):
            return None
        out.append((float(p[0]), float(p[1])))
    return out


def _straight_path(pts):
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    length = (dx * dx + dy * dy) ** 0.5
    if length == 0:
        return True
    return all(abs(dx * (y - y0) - dy * (x - x0)) / length
               <= MAP_CHORD_TOLERANCE for x, y in pts)


def check_visual_defects(v, shots, ep_num, pool_assets=None,
                         assets_dir=None):
    if ep_num is None or ep_num < VISUAL_DEFECTS_FROM_EPISODE:
        return
    seq = [s for s in shots or [] if isinstance(s, dict)]
    era = (f"E03 visual-defect gate (from episode "
           f"{VISUAL_DEFECTS_FROM_EPISODE})")
    pool_assets = pool_assets if isinstance(pool_assets, dict) else {}

    # 1. asset clones (suffix stems) and DETAIL/CLOSE-UP repeats
    groups = {}
    for s in seq:
        name = _shot_asset_file(s, pool_assets)
        if name and s.get("template") != "EndCard":
            groups.setdefault(_clone_stem(name), []).append(
                (s.get("shot_id"), name))
    for stem, rows in groups.items():
        if len({n for _sid, n in rows}) > 1:
            v.add(f"{era}: asset clones — shots "
                  f"{[sid for sid, _n in rows]} use "
                  f"{sorted({n for _sid, n in rows})}, one photo "
                  f"(stem {stem!r}) split into -a/-b/-c copies; "
                  f"use one shot or a different real asset",
                  check_id='validator.asset_binding_audit')
    for s in seq:
        name = _shot_asset_file(s, pool_assets)
        stem = _clone_stem(name) if name else None
        for _k, text in _onscreen_strings(s.get("props") or {},
                                          ("caption", "label",
                                           "title")):
            if _REPEAT_CAPTION.search(text) and stem \
                    and len(groups.get(stem, [])) > 1:
                v.add(f"{s.get('shot_id')}: {era}: caption "
                      f"{text!r} repeats photo stem {stem!r} as a "
                      f"DETAIL/CLOSE-UP — a repeat of one photo is "
                      f"not a new shot",
                      check_id='validator.asset_binding_audit')

    # 2. 1-bit / xerox scans and blank white frames (on disk)
    if assets_dir:
        judged = set()
        for s in seq:
            if s.get("template") == "EndCard":
                continue
            entry = pool_assets.get(s.get("asset_id")) or {}
            if (str(entry.get("license") or "").strip().lower()
                    == "generated in-house"):
                continue
            name = _shot_asset_file(s, pool_assets)
            if not name or name in judged:
                continue
            judged.add(name)
            f = Path(assets_dir) / name
            if not f.is_file():
                continue
            try:
                why = scan_tone_problem(f)
                # From VISUAL_SPEC_FROM_EPISODE a photo-role raster
                # the hero photo floor already refuses is reported
                # there, once (owner 2026-12-30 dedupe).
                if why and ep_num >= VISUAL_SPEC_FROM_EPISODE \
                        and visual_photo_role(s, pool_assets) \
                        == "photo" and hero_photo_problems(f):
                    why = None
            except Exception:  # undecodable: the asset checks own it
                why = None
            if why:
                v.add(f"{s.get('shot_id')}: {era}: {name}: {why} — "
                      f"re-source a clean greyscale/photo copy",
                      check_id='validator.asset_binding_audit')

    # 3. dummy MapShot paths
    by_points = {}
    for s in seq:
        if s.get("template") != "MapShot":
            continue
        pts = _path_points(s)
        if pts is None:
            continue
        by_points.setdefault(tuple(pts), []).append(s.get("shot_id"))
        if _straight_path(pts):
            v.add(f"{s.get('shot_id')}: {era}: MapShot path.points "
                  f"{[list(p) for p in pts]} lie on one straight "
                  f"diagonal (within {MAP_CHORD_TOLERANCE} of the "
                  f"chord) — a placeholder, not a traced route",
                  check_id='validator.template_contracts')
    for pts, sids in by_points.items():
        if len(sids) > 1:
            v.add(f"{era}: MapShots {sids} share the exact same "
                  f"path.points {[list(p) for p in pts]} — a "
                  f"copy-pasted dummy path; trace each real route",
                  check_id='validator.template_contracts')

    # 4. internal credit leaks, RECAP titles, duplicate AreaCompare
    pairs = {}
    for s in seq:
        sid = s.get("shot_id")
        props = s.get("props") or {}
        credits = _onscreen_strings(props, _ONSCREEN_CREDIT_KEYS)
        if isinstance(s.get("credit"), str):
            credits.append(("credit", s["credit"]))
        for key, text in credits:
            if _INTERNAL_CREDIT.search(text):
                v.add(f"{sid}: {era}: on-screen {key} {text!r} leaks "
                      f"the internal 'fact-check' pipeline step — "
                      f"credit the real source",
                      check_id='validator.credit_checks')
        for key, text in _onscreen_strings(props, _ONSCREEN_TEXT_KEYS):
            if _RECAP.match(text):
                v.add(f"{sid}: {era}: on-screen {key} {text!r} carries "
                      f"a RECAP prefix — recap chart spam is refused",
                      check_id='validator.template_contracts')
        if s.get("template") == "AreaCompare":
            chart = props.get("chart") if isinstance(props.get("chart"),
                                                     dict) else {}
            b = (chart.get("before") or {}).get("value") \
                if isinstance(chart.get("before"), dict) else None
            a = (chart.get("after") or {}).get("value") \
                if isinstance(chart.get("after"), dict) else None
            if b is not None and a is not None:
                if (b, a) in pairs:
                    v.add(f"{sid}: {era}: AreaCompare repeats "
                          f"(before {b}, after {a}) already shown by "
                          f"{pairs[(b, a)]} — a duplicate chart",
                          check_id='validator.template_contracts')
                else:
                    pairs[(b, a)] = sid


# Owner-viewing root gates (correction round 2, 2026-12-15).
# The statement cap's ONE home is word_sync_audit
# (_wsa.STATEMENT_WORD_CAP, read here — this module imports
# it); the sync tolerance and overlap calibration live here.
SYNC_TOL_S = 0.25
OVERLAP_CONTENT_FRAC = 0.60
OVERLAP_TRANSCRIPT_MIN_WORDS = 7
# Tenth audit 2026-12-15: a 6-word verbatim run passed.
# E21 legit measured max (sealed overlap report, non-quote
# rows): label 5, question 5, headline 5 apart from two
# 6-word transcript headlines — so a >=6-word verbatim run
# is a transcript, a 5-word run still stands.
OVERLAP_VERBATIM_RUN_MIN = 6
OVERLAP_SHOT_SHARE_CAP = 0.15
_SYNC_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "in", "on",
    "at", "by", "for", "with", "from", "that", "this", "it",
    "its", "was", "were", "are", "is", "be", "been", "as",
    "into", "over", "under", "after", "before", "about",
    "than", "then", "them", "they", "their", "there",
    "when", "what", "where", "who", "how", "why", "did",
    "not", "no"})


def _sync_norm(word):
    return _re.sub(r"[^a-z0-9%$.'-]", "",
                   str(word or "").lower()).strip(".'-")


def _alignment_tokens(alignment):
    """Timed alignment tokens, or [] when the alignment is
    absent/misshapen. Tokens keep their list order; a token
    with onset None is an alignment hole (the canonicaliser
    dropped its timing, e.g. 'two dollars ninety') — its
    neighbours bound it, it never supplies an onset."""
    if not isinstance(alignment, dict):
        return []
    toks = alignment.get("tokens")
    if not isinstance(toks, list):
        return []
    return [t for t in toks if isinstance(t, dict)]


def _shot_alignment(shot, tokens):
    """Alignment tokens whose onset lies in the shot window
    (plus untimed tokens between timed neighbours inside it)."""
    lo, hi = shot.get("start") or 0.0, shot.get("end") or 0.0
    out = []
    for i, t in enumerate(tokens):
        onset = t.get("onset")
        if isinstance(onset, (int, float)) \
                and lo - 0.05 <= onset < hi + 0.05:
            out.append((i, t))
    return out


def _spoken_numbers(shot, tokens):
    """[(value, onset_rel, token)] for every number the
    narration actually speaks inside the shot, from the
    alignment's canonical num<> tokens. A num token with no
    onset (alignment hole) is NOT spoken evidence with a
    time — it returns onset None and callers must not judge
    timing from it."""
    lo = shot.get("start") or 0.0
    out = []
    for _i, t in _shot_alignment(shot, tokens):
        tok = str(t.get("token") or "")
        if tok.startswith("num<") and tok.endswith(">"):
            try:
                val = float(tok[4:-1])
            except ValueError:
                continue
            out.append((val, float(t["onset"]) - lo, t))
    return out


def _find_word_onset(shot, tokens, word):
    """Shot-relative onset of `word` in the alignment inside
    the shot, or (None, window) when the word is present
    only as an untimed alignment hole — window is the
    (prev_timed_onset, next_timed_onset) shot-relative bound
    the alignment itself supplies. (None, None) when the
    word is not spoken in the shot at all."""
    want = _sync_norm(word)
    if not want:
        return None, None
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    hole = None
    for i, t in enumerate(tokens):
        forms = {_sync_norm(t.get("token"))}
        for w in t.get("words") or []:
            forms.add(_sync_norm(w))
        if want not in forms:
            continue
        onset = t.get("onset")
        if isinstance(onset, (int, float)):
            if lo - 0.05 <= onset < hi + 0.05:
                # Shared-atom token ("from $2.90" one ASR
                # atom): onset is the atom start, so the
                # word's true onset is only bounded by the
                # atom span — judge as a window, never as
                # a point the producer must hit early.
                if i > 0 and t.get("atom_first") is not None \
                        and tokens[i - 1].get("atom_first") \
                        == t.get("atom_first") \
                        and isinstance(t.get("end"),
                                       (int, float)):
                    return None, (float(onset) - lo,
                                  float(t["end"]) - lo)
                return float(onset) - lo, None
            continue
        # Untimed token: bounded by timed neighbours. It is
        # in this shot only when both bounds straddle it.
        prev_on = next_on = None
        for u in reversed(tokens[:i]):
            if isinstance(u.get("onset"), (int, float)):
                prev_on = float(u["onset"])
                break
        for u in tokens[i + 1:]:
            if isinstance(u.get("onset"), (int, float)):
                next_on = float(u["onset"])
                break
        if prev_on is not None and next_on is not None \
                and lo - 0.05 <= prev_on and next_on < hi + 0.5:
            hole = (prev_on - lo, next_on - lo)
    return None, hole


def _content_stem(word):
    w = _sync_norm(word)
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    for suf in ("ing", "ed", "es"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            w = w[:-len(suf)]
            break
    else:
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
    if len(w) > 6 and w.endswith("er"):
        w = w[:-2]
    return w


def _own_word_onsets(shot, tokens, text):
    """Shot-relative onsets where a content word OF THE
    ELEMENT'S OWN TEXT is spoken (stem-matched: drivers/
    driver, grouped/grouping, importers/importing).
    Tenth audit: diagram nodes 15/41 and NumberCard labels
    7/9 revealed off their own word while the gate checked
    only the chosen anchor — the element's own text is now
    the binding, the anchor is cross-check only."""
    want = {_content_stem(w) for w in _re.findall(
        r"[a-z]{3,}", str(text or "").lower())
        if w not in _SYNC_STOPWORDS}
    if not want:
        return []
    lo = shot.get("start") or 0.0
    out = []
    for _i, t in _shot_alignment(shot, tokens):
        forms = [t.get("token")] + list(t.get("words") or [])
        spoken = {_content_stem(tok) for f in forms
                  for tok in _re.findall(
                      r"[a-z]+", str(f or "").lower())}
        if spoken & want:
            out.append(float(t["onset"]) - lo)
    return sorted(set(out))


def _display_base_value(value, text):
    """(base_value, tolerance) of a displayed figure at the
    scale its text declares ('6M' -> 6e6), or (None, None).
    A range text ('$2-3B') returns its upper bound — the
    range's spoken evidence is judged by the caller against
    both spoken bounds when they exist."""
    if isinstance(text, str) and text.strip():
        rng = _re.match(
            r"^\$?\s*([\d,]+(?:\.\d+)?)\s*[-–]\s*"
            r"\$?\s*([\d,]+(?:\.\d+)?)\s*([%MkKBxX]?)$",
            text.strip())
        if rng:
            scale = _ANCHOR_UNIT_SCALES.get(
                rng.group(3).upper())
            if scale is None:
                return None, None
            hi = float(rng.group(2).replace(",", "")) * scale
            dec = len(rng.group(2).split(".")[1]) \
                if "." in rng.group(2) else 0
            return hi, 0.51 * (10 ** (-dec)) * scale + 1e-9
        parsed = _parse_value_text(text)
        if parsed is not None:
            core, unit, dec = parsed
            scale = _ANCHOR_UNIT_SCALES.get(unit)
            if scale is None:
                return None, None
            if isinstance(value, (int, float)) \
                    and not isinstance(value, bool) \
                    and abs(float(value) - core) \
                    > 0.51 * (10 ** (-dec)) + 1e-9:
                # value field disagrees with its text: the
                # text is what the viewer reads.
                pass
            return core * scale, \
                0.51 * (10 ** (-dec)) * scale + 1e-9
    if isinstance(value, (int, float)) \
            and not isinstance(value, bool):
        return float(value), 0.51 + 1e-9
    return None, None


def check_owner_viewing(v, shots, ep_num, alignment=None,
                        cues=None, designated=None, pool=None):
    """Owner viewing root gates, blocking from E21 (open
    episode; closed never re-judged). Correction round 2
    (2026-12-15) replaced the string-match zero rule and the
    self-reported diagram onsets with alignment-bound gates:

    - On-screen text classes (the same five the
      text_overlap_report counts explicitly): headline
      (key claim), number (the important figure) and
      question are the statement classes; label surfaces
      (caption/label/title/attribution/source, card and
      diagram-element labels) are the document/name/date/
      source class; verbatim quote is the one exempt class
      (measured and listed in the report, never a
      transcript verdict). Statement text: per-shot cap
      _wsa.STATEMENT_WORD_CAP words even when headline:true
      (E21's longest headline is 6 words, so the cap is 8,
      not 12); film statement average cap kept;
      narration-overlap share cap — a transcript-run shot
      (>=60% content-word overlap with its cues AND >=7
      words or a >=6-word verbatim run — OVERLAP_VERBATIM_
      RUN_MIN, tightened tenth audit: E21 legit non-quote
      max run is 5) may be at most 15% of shots. A label
      carrying a >=6-word verbatim narration run is a
      transcript, not a document/name label, and blocks
      in the overlap report.
    - Numbers: every counter anchor, value reveal and
      compare item must bind to (a) a claim id whose
      designated values state the figure, or a number the
      narration speaks in the shot, AND (b) timing within
      SYNC_TOL_S of the spoken number's alignment onset —
      or, for a claim-sourced figure the narration does not
      speak as a number (the $2.90/$11.65 compare in a shot
      that only says 'quadrupled'), a declared sync word
      spoken in the shot whose alignment onset the reveal
      matches within SYNC_TOL_S. A fabricated origin (0,
      0.01, 1M before 6M) is neither spoken nor designated
      and blocks; no value==0 string match remains. The
      label reveals with its number, never at a fixed early
      offset, and the label reveal binds the label's OWN
      spoken content word (tenth audit: 7 of 9 NumberCard
      labels revealed off their own word) — never before
      its number, at its own word. Compare values not
      spoken in the shot are
      therefore claim-bound + sync-word-bound or they block
      (documented choice, round 2).
    - Diagrams: step_anchors must exist, match steps/nodes
      in length, never be None, name a distinct non-stopword
      spoken in the shot, and the step AND the declared
      onset must both match the alignment onset within
      SYNC_TOL_S (self-reported onsets are cross-checked,
      never trusted). Duplicate/borrowed anchors block.
      The step must also land on a content word of the
      node's OWN text/sub (tenth audit: 15 of 41 nodes
      revealed off their own word on a chosen anchor like
      'web'/'blurred' — the anchor alone never binds).
    - TimelineChart2/UnitGrid2: every event/milestone/state
      must carry a sync (or mechanism) binding whose word
      the alignment speaks in the shot, with a per-element
      reveal within SYNC_TOL_S of that onset; an element
      with no binding or no reveal window paints with the
      whole chart and blocks fail-closed.

    Without a usable alignment the timing legs cannot run:
    the caller records INCOMPLETE; here, alignment=None
    judges only what needs no timing (caps, presence,
    duplicates) and every timing-bound element blocks as
    unverifiable rather than passing."""
    if ep_num is None or ep_num < MOTION_MIX_FROM_EPISODE:
        return
    cid = 'validator.motion_checklist'
    cap = _wsa.STATEMENT_WORD_CAP
    tokens = _alignment_tokens(alignment)
    _stmt_words = sum(
        len(((s.get("props") or {}).get("statement") or {})
            .get("text", "").split()) for s in shots)
    if shots and _stmt_words > 2.5 * len(shots):
        v.add(f"on-screen statement text totals "
              f"{_stmt_words} words over {len(shots)} shots "
              f"(cap {2.5 * len(shots):.0f}) — narration "
              f"transcript covering the film; key claim/"
              f"number/question only", check_id=cid)
    transcript_runs = []
    for s in shots:
        sid = s.get("shot_id")
        props = s.get("props") or {}
        st = props.get("statement") or {}
        if st.get("text"):
            n_words = len(st["text"].split())
            if n_words > cap:
                v.add(f"{sid}: on-screen statement is "
                      f"{n_words} words (cap {cap}, headline "
                      f"or not) — key claim/number/question "
                      f"only, never a narration transcript",
                      check_id=cid)
            # Narration overlap, measured against the shot's
            # own cue text (alignment words as fallback).
            cue_ids = _shot_cue_ids(s)
            narr = " ".join(
                (cues or {}).get(c, {}).get("text", "")
                for c in cue_ids)
            if not narr.strip() and tokens:
                narr = " ".join(
                    str(t.get("token") or "")
                    for _i, t in _shot_alignment(s, tokens))
            if narr.strip():
                a_words = _re.findall(
                    r"[a-z0-9']+", st["text"].lower())
                b_words = _re.findall(
                    r"[a-z0-9']+", narr.lower())
                a_content = {w for w in a_words
                             if len(w) >= 3
                             and w not in _SYNC_STOPWORDS}
                b_content = {w for w in b_words
                             if len(w) >= 3
                             and w not in _SYNC_STOPWORDS}
                overlap = (len(a_content & b_content)
                           / len(a_content)) if a_content else 0.0
                run = 0
                for i in range(len(a_words)):
                    for j in range(len(b_words)):
                        k = 0
                        while i + k < len(a_words) \
                                and j + k < len(b_words) \
                                and a_words[i + k] == b_words[j + k]:
                            k += 1
                        run = max(run, k)
                if overlap >= OVERLAP_CONTENT_FRAC and (
                        n_words >= OVERLAP_TRANSCRIPT_MIN_WORDS
                        or run >= OVERLAP_VERBATIM_RUN_MIN):
                    transcript_runs.append(sid)
        if s.get("template") == "QuoteCard" and s.get("asset"):
            if (props.get("quote") or {}).get("zone") != "lower":
                v.add(f"{sid}: QuoteCard over a photo must "
                      f"seat plates lower-frame "
                      f"(quote.zone='lower') — centred plates "
                      f"cover eyes/mouth", check_id=cid)
            else:
                # Zone 'lower' alone passed while the plate
                # band (layout: centre 0.68H) could sit on a
                # low face (tenth audit). Validate the zone
                # against the recorded face box(es): shot
                # props.faces.boxes, else the pool asset's
                # face/faces. No box + no face_none record =
                # unvalidatable, fail closed.
                boxes = ((props.get("faces") or {})
                         .get("boxes") or [])
                asset_rec = ((pool or {}).get("assets")
                             or {}).get(
                                 s.get("asset_id") or "", {})
                if not boxes and isinstance(
                        asset_rec, dict):
                    if isinstance(asset_rec.get("face"),
                                  dict):
                        boxes = [asset_rec["face"]]
                    elif asset_rec.get("faces"):
                        boxes = asset_rec["faces"]
                if not boxes and not (
                        isinstance(asset_rec, dict)
                        and asset_rec.get("face_none")):
                    v.add(f"{sid}: QuoteCard zone='lower' "
                          f"cannot be validated — no face "
                          f"box (props.faces.boxes / pool "
                          f"face) and no face_none record; "
                          f"a zone label is not geometry",
                          check_id=cid)
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    y0, y1 = box.get("y0"), box.get("y1")
                    if isinstance(y0, (int, float)) and \
                            isinstance(y1, (int, float)) \
                            and y0 < 0.82 and y1 > 0.58:
                        v.add(
                            f"{sid}: QuoteCard lower plate "
                            f"band (0.58-0.82 of frame) "
                            f"intersects the recorded face "
                            f"box y {y0:.2f}-{y1:.2f} — "
                            f"zone='lower' would seat the "
                            f"quote over eyes/mouth; "
                            f"reframe or change backing",
                            check_id=cid)
                        break
        _check_number_sync(v, s, tokens, designated, cid)
        _check_diagram_sync(v, s, tokens, cid)
        _check_chart_element_sync(v, s, tokens, designated,
                                  cid)
    non_end = [s for s in shots
               if s.get("template") != "EndCard"]
    if non_end and len(transcript_runs) \
            > OVERLAP_SHOT_SHARE_CAP * len(non_end):
        v.add(f"narration-overlap: {len(transcript_runs)} "
              f"transcript-run statement shot(s) "
              f"{transcript_runs} of {len(non_end)} shots "
              f"(cap {OVERLAP_SHOT_SHARE_CAP:.0%}) — on-screen "
              f"text is reproducing the narration, not "
              f"headlining it", check_id=cid)


def _claim_states(designated, claim_id, base, tol):
    if not claim_id or not designated:
        return False
    vals = designated.get(str(claim_id).strip())
    if not vals:
        return False
    return any(abs(float(x) - base) <= tol for x in vals)


def _judge_number_timing(v, sid, what, at, base, tol, claim,
                         sync, shot, tokens, designated,
                         cid):
    """One displayed figure's value+timing binding. `at` is
    the shot-relative reveal/anchor time; `sync` is the
    declared {cue, word} binding or None."""
    if base is None:
        # Unsourced value: core claim evidence, not
        # motion style (round 3 #18).
        v.add(f"{sid}: {what} carries no readable figure — "
              f"an unbound number cannot reveal",
              check_id='validator.claim_value_binding')
        return
    if not isinstance(at, (int, float)) \
            or isinstance(at, bool):
        v.add(f"{sid}: {what} has no reveal/anchor time — "
              f"element/narration sync is unmeasurable",
              check_id=cid)
        return
    at = float(at)
    spoken = [(val, onset) for val, onset, _t
              in _spoken_numbers(shot, tokens)
              if abs(val - base) <= tol]
    sourced = _claim_states(designated, claim, base, tol)
    # A declared sync word is the timing authority when
    # present (range cards reveal at their first spoken
    # bound; claim-sourced compare values at their mention
    # word) — but the VALUE must still be spoken or
    # claim-designated, so a fabricated origin with a sync
    # word still blocks below.
    _sync_word = (sync or {}).get("word") if isinstance(
        sync, dict) else None
    if _sync_word and (spoken or sourced):
        onset, hole = _find_word_onset(shot, tokens,
                                       _sync_word)
        if onset is not None:
            if abs(at - onset) > SYNC_TOL_S + 1e-6:
                v.add(f"{sid}: {what} reveals at {at:.2f}s, "
                      f"sync word {_sync_word!r} spoken at "
                      f"{onset:.2f}s — sync offset "
                      f"{at - onset:+.2f}s (tolerance "
                      f"{SYNC_TOL_S}s)", check_id=cid)
            return
        if hole is not None:
            if not (abs(at - (hole[0] + hole[1]) / 2)
                    <= SYNC_TOL_S + 1e-6):
                v.add(f"{sid}: {what} reveals at {at:.2f}s, "
                      f"sync word {_sync_word!r} is an "
                      f"untimed alignment hole bounded "
                      f"[{hole[0]:.2f}, {hole[1]:.2f}]s",
                      check_id=cid)
            return
        v.add(f"{sid}: {what} sync word {_sync_word!r} is "
              f"not spoken in this shot (alignment) — "
              f"borrowed anchor", check_id=cid)
        return
    if spoken:
        onset = min(spoken, key=lambda p: abs(p[1] - at))[1]
        if abs(at - onset) > SYNC_TOL_S + 1e-6:
            v.add(f"{sid}: {what} reveals at {at:.2f}s, "
                  f"spoken number onset {onset:.2f}s — "
                  f"sync offset {at - onset:+.2f}s "
                  f"(tolerance {SYNC_TOL_S}s); the final "
                  f"number reveals when spoken, not at the "
                  f"word's end or before it", check_id=cid)
        return
    if not sourced:
        # Fabricated origin / unsourced value is a
        # claim-correctness defect (core gate), not
        # motion style: route to the core claim check,
        # not the subordinate motion_checklist id it
        # rode under to exit 0 (round 3 #18). Timing
        # findings below stay on cid (word-sync style).
        v.add(f"{sid}: {what} value {base:g} is neither "
              f"spoken in this shot nor designated by its "
              f"claim {claim!r} — a fabricated origin/value "
              f"(count only between real spoken or "
              f"claim-sourced values)",
              check_id='validator.claim_value_binding')
        return
    # Claim-sourced but not spoken as a number here: the
    # reveal must bind to a declared sync word spoken in
    # the shot, cross-checked against the alignment.
    word = (sync or {}).get("word") if isinstance(
        sync, dict) else None
    if not word:
        v.add(f"{sid}: {what} value {base:g} is claim-sourced "
              f"but not spoken in this shot and carries no "
              f"sync word binding — compare/counter values "
              f"not spoken in the shot block unless bound to "
              f"the narration mention that carries them",
              check_id=cid)
        return
    onset, hole = _find_word_onset(shot, tokens, word)
    if onset is not None:
        if abs(at - onset) > SYNC_TOL_S + 1e-6:
            v.add(f"{sid}: {what} reveals at {at:.2f}s, sync "
                  f"word {word!r} spoken at {onset:.2f}s — "
                  f"sync offset {at - onset:+.2f}s "
                  f"(tolerance {SYNC_TOL_S}s)", check_id=cid)
    elif hole is not None:
        if not (abs(at - (hole[0] + hole[1]) / 2)
                <= SYNC_TOL_S + 1e-6):
            v.add(f"{sid}: {what} reveals at {at:.2f}s, sync "
                  f"word {word!r} is an untimed alignment "
                  f"hole bounded [{hole[0]:.2f}, "
                  f"{hole[1]:.2f}]s — outside the bound",
                  check_id=cid)
    else:
        v.add(f"{sid}: {what} sync word {word!r} is not "
              f"spoken in this shot (alignment) — borrowed "
              f"anchor", check_id=cid)


def _check_number_sync(v, shot, tokens, designated, cid):
    sid = shot.get("shot_id")
    props = shot.get("props") or {}
    val = props.get("value") or {}
    if val:
        base, tol = _display_base_value(
            val.get("value"), val.get("text")
            or val.get("valueText"))
        anchors = val.get("anchors") or []
        if anchors:
            for i, anch in enumerate(anchors):
                if not isinstance(anch, dict):
                    v.add(f"{sid}: counter anchor {i} is not "
                          f"an object", check_id=cid)
                    continue
                # Anchor values are display-scale cores when
                # the card text carries a unit (6M anchors
                # would be 6); judge at the card's scale.
                a_base, a_tol = _display_base_value(
                    anch.get("value"), val.get("text")
                    or val.get("valueText"))
                if a_base is not None and base is not None \
                        and isinstance(anch.get("value"),
                                       (int, float)):
                    parsed = _parse_value_text(
                        val.get("text") or "")
                    if parsed is not None:
                        scale = _ANCHOR_UNIT_SCALES.get(
                            parsed[1], 1.0)
                        a_base = float(anch["value"]) * scale
                        a_tol = tol
                _judge_number_timing(
                    v, sid, f"counter anchor {i}",
                    anch.get("at"), a_base, a_tol,
                    val.get("claim"), anch.get("sync"),
                    shot, tokens, designated, cid)
            first_at = anchors[0].get("at") \
                if isinstance(anchors[0], dict) else None
        else:
            reveal = val.get("reveal") or []
            _judge_number_timing(
                v, sid, "value reveal",
                reveal[0] if reveal else None, base, tol,
                val.get("claim"), val.get("sync"),
                shot, tokens, designated, cid)
            first_at = reveal[0] if reveal else None
        label = props.get("label") or {}
        lab_reveal = label.get("reveal") or []
        if label.get("text"):
            if not lab_reveal or not isinstance(
                    first_at, (int, float)):
                v.add(f"{sid}: value label has no reveal "
                      f"bound to its number", check_id=cid)
            elif float(lab_reveal[0]) < float(first_at) \
                    - SYNC_TOL_S - 1e-6:
                v.add(f"{sid}: value label reveals at "
                      f"{float(lab_reveal[0]):.2f}s, before "
                      f"its number at {float(first_at):.2f}s "
                      f"— labels never precede the number "
                      f"they name", check_id=cid)
            else:
                # Own-word binding (tenth audit): the label
                # reveal must land on a spoken content word
                # of the label itself, not merely ride the
                # number's onset.
                own = _own_word_onsets(
                    shot, tokens, label["text"])
                if not own:
                    v.add(f"{sid}: value label "
                          f"{label['text']!r} has no content "
                          f"word spoken in this shot — its "
                          f"reveal binds nothing the viewer "
                          f"hears", check_id=cid)
                elif min(abs(float(lab_reveal[0]) - o)
                         for o in own) > SYNC_TOL_S + 1e-6:
                    v.add(f"{sid}: value label "
                          f"{label['text']!r} reveals at "
                          f"{float(lab_reveal[0]):.2f}s, off "
                          f"its own spoken word (onsets "
                          f"{[round(o, 2) for o in own]}s) — "
                          f"label reveal binds the label's "
                          f"spoken word, not only the number",
                          check_id=cid)
    compare = props.get("compare") or {}
    for i, item in enumerate(compare.get("items") or []):
        if not isinstance(item, dict):
            continue
        base, tol = _display_base_value(
            item.get("value"), item.get("text"))
        _judge_number_timing(
            v, sid, f"compare item {i} "
            f"({item.get('label')!r})", item.get("at"),
            base, tol, item.get("claim"),
            item.get("sync"), shot, tokens, designated, cid)
    delta = compare.get("delta") or {}
    if delta.get("text"):
        sync = delta.get("sync") or {}
        word = sync.get("word") if isinstance(sync, dict) \
            else None
        if not word:
            v.add(f"{sid}: compare delta {delta['text']!r} "
                  f"carries no sync word binding",
                  check_id=cid)
        else:
            onset, hole = _find_word_onset(shot, tokens, word)
            at = delta.get("at")
            if onset is not None and isinstance(
                    at, (int, float)) \
                    and abs(float(at) - onset) \
                    > SYNC_TOL_S + 1e-6:
                v.add(f"{sid}: compare delta reveals at "
                      f"{float(at):.2f}s, sync word {word!r} "
                      f"spoken at {onset:.2f}s",
                      check_id=cid)
            elif onset is None and hole is None:
                v.add(f"{sid}: compare delta sync word "
                      f"{word!r} is not spoken in this shot",
                      check_id=cid)


def _check_diagram_sync(v, shot, tokens, cid):
    sid = shot.get("shot_id")
    dg = (shot.get("props") or {}).get("diagram") or {}
    if not dg:
        return
    steps = dg.get("steps")
    nodes = dg.get("nodes") or []
    anchors = dg.get("step_anchors")
    if not isinstance(steps, list) or not steps:
        v.add(f"{sid}: diagram carries no steps — element "
              f"sync is unmeasurable", check_id=cid)
        return
    if not isinstance(anchors, list):
        v.add(f"{sid}: diagram step_anchors missing — every "
              f"node must bind to its spoken word",
              check_id=cid)
        return
    if len(anchors) != len(steps) or (
            nodes and len(nodes) != len(steps)):
        v.add(f"{sid}: diagram steps/nodes/step_anchors "
              f"length mismatch ({len(steps)}/{len(nodes)}/"
              f"{len(anchors)})", check_id=cid)
    shot_cues = _shot_cue_ids(shot)
    seen = {}
    for i, anch in enumerate(anchors):
        if anch is None or not isinstance(anch, dict):
            v.add(f"{sid}: diagram node {i} step_anchor is "
                  f"None — every node reveals on its own "
                  f"spoken word, never unbound",
                  check_id=cid)
            continue
        word = anch.get("word")
        cue = anch.get("cue")
        if cue is not None and shot_cues \
                and cue not in shot_cues:
            v.add(f"{sid}: diagram node {i} anchor cue "
                  f"{cue!r} is not one of this shot's cues "
                  f"{shot_cues} — borrowed anchor",
                  check_id=cid)
        if not word or _sync_norm(word) in _SYNC_STOPWORDS \
                or len(_sync_norm(word)) < 3:
            v.add(f"{sid}: diagram node {i} anchor word "
                  f"{word!r} is a stopword/short word — a "
                  f"node binds to its own content word",
                  check_id=cid)
            continue
        key = (cue, _sync_norm(word))
        if key in seen:
            v.add(f"{sid}: diagram nodes {seen[key]} and {i} "
                  f"share anchor {word!r} on cue {cue!r} — "
                  f"duplicate/borrowed anchor; each node "
                  f"reveals on its own spoken word",
                  check_id=cid)
        else:
            seen[key] = i
        if i >= len(steps):
            continue
        onset, hole = _find_word_onset(shot, tokens, word)
        step = steps[i]
        declared = anch.get("onset_s")
        if onset is not None:
            if isinstance(step, (int, float)) and abs(
                    float(step) - onset) > SYNC_TOL_S + 1e-6:
                v.add(f"{sid}: diagram node {i} reveals at "
                      f"{float(step):.2f}s, spoken word "
                      f"{word!r} at {onset:.2f}s "
                      f"(alignment) — sync offset "
                      f"{float(step) - onset:+.2f}s "
                      f"(tolerance {SYNC_TOL_S}s)",
                      check_id=cid)
            if isinstance(declared, (int, float)) and abs(
                    float(declared) - onset) \
                    > SYNC_TOL_S + 1e-6:
                v.add(f"{sid}: diagram node {i} declared "
                      f"onset_s {float(declared):.2f}s "
                      f"disagrees with alignment onset "
                      f"{onset:.2f}s for {word!r} — "
                      f"self-reported onsets are cross-checked",
                      check_id=cid)
        elif hole is not None:
            if isinstance(step, (int, float)) and not (
                    abs(float(step) - (hole[0] + hole[1]) / 2)
                    <= SYNC_TOL_S + 1e-6):
                v.add(f"{sid}: diagram node {i} reveals at "
                      f"{float(step):.2f}s outside the "
                      f"alignment hole bound "
                      f"[{hole[0]:.2f}, {hole[1]:.2f}]s "
                      f"for {word!r}", check_id=cid)
        else:
            v.add(f"{sid}: diagram node {i} anchor word "
                  f"{word!r} is not spoken in this shot "
                  f"(alignment) — borrowed anchor",
                  check_id=cid)
        # Own-word binding (tenth audit): the anchor is a
        # chosen word; the node's own text/sub content word
        # must be spoken at the step. A node whose text is
        # never spoken, or spoken elsewhere, blocks however
        # clean its anchor is.
        node = nodes[i] if i < len(nodes) else None
        if isinstance(node, dict) and isinstance(
                step, (int, float)):
            node_text = " ".join(str(node.get(k) or "")
                                 for k in ("text", "sub",
                                           "label", "title"))
            own = _own_word_onsets(shot, tokens, node_text)
            if not own:
                v.add(f"{sid}: diagram node {i} "
                      f"{node_text.strip()!r} has no content "
                      f"word spoken in this shot — anchor "
                      f"{word!r} cannot bind a node the "
                      f"narration never names",
                      check_id=cid)
            elif min(abs(float(step) - o) for o in own) \
                    > SYNC_TOL_S + 1e-6:
                v.add(f"{sid}: diagram node {i} "
                      f"{node_text.strip()!r} reveals at "
                      f"{float(step):.2f}s, off its own "
                      f"spoken word (onsets "
                      f"{[round(o, 2) for o in own]}s) — "
                      f"node content binds to alignment, "
                      f"not the chosen anchor {word!r}",
                      check_id=cid)


def _check_chart_element_sync(v, shot, tokens, designated,
                              cid):
    sid = shot.get("shot_id")
    tpl = shot.get("template")
    if tpl not in ("TimelineChart2", "UnitGrid2"):
        return
    chart = (shot.get("props") or {}).get("chart") or {}
    if tpl == "TimelineChart2":
        elements = [("event", i, e) for i, e in
                    enumerate(chart.get("events") or [])] + \
                   [("milestone", i, e) for i, e in
                    enumerate(chart.get("milestones") or [])]
    else:
        elements = [("state", i, e) for i, e in
                    enumerate(chart.get("states") or [])]
        if not elements and chart.get("highlighted") \
                is not None:
            elements = [("state", 0, chart)]
    if not elements:
        v.add(f"{sid}: {tpl} carries no elements — element "
              f"sync is unmeasurable", check_id=cid)
        return
    for kind, i, el in elements:
        if not isinstance(el, dict):
            continue
        label = el.get("label") or el.get("countText") or ""
        what = f"{tpl} {kind} {i} ({label!r})"
        sync = el.get("sync") if isinstance(
            el.get("sync"), dict) else None
        word = (sync or {}).get("word") or el.get("anchor")
        reveal = el.get("reveal") or []
        if not word:
            v.add(f"{sid}: {what} carries no sync binding — "
                  f"every {tpl} element binds to its spoken "
                  f"word (fail-closed from E2)",
                  check_id=cid)
            continue
        # Anchor may be a phrase ('sixty-four percent'):
        # its first word carries the onset.
        first_word = str(word).split()[0]
        onset, hole = _find_word_onset(
            shot, tokens, first_word)
        if onset is None and hole is None:
            # A numeric anchor phrase may be spoken as a
            # num token whose words differ; try the value.
            base, tol = _display_base_value(
                el.get("value", el.get("highlighted")),
                el.get("valueText") or el.get("countText"))
            spoken = [(val, on) for val, on, _t
                      in _spoken_numbers(shot, tokens)
                      if base is not None
                      and abs(val - base) <= tol]
            if spoken:
                onset = spoken[0][1]
        if onset is None and hole is None:
            v.add(f"{sid}: {what} sync word {word!r} is not "
                  f"spoken in this shot (alignment) — "
                  f"borrowed anchor", check_id=cid)
            continue
        if not reveal:
            v.add(f"{sid}: {what} has a sync binding but no "
                  f"per-element reveal window — it paints "
                  f"with the whole chart, before its spoken "
                  f"word (fail-closed from E2)",
                  check_id=cid)
            continue
        at = reveal[0]
        if onset is not None and isinstance(
                at, (int, float)) and abs(
                float(at) - onset) > SYNC_TOL_S + 1e-6:
            v.add(f"{sid}: {what} reveals at "
                  f"{float(at):.2f}s, spoken word {word!r} "
                  f"at {onset:.2f}s (alignment) — sync "
                  f"offset {float(at) - onset:+.2f}s",
                  check_id=cid)
        declared = (sync or {}).get("onset_s", el.get(
            "anchor_onset_s"))
        if onset is not None and isinstance(
                declared, (int, float)) and abs(
                float(declared) - onset) > SYNC_TOL_S + 1e-6:
            v.add(f"{sid}: {what} declared onset "
                  f"{float(declared):.2f}s disagrees with "
                  f"alignment onset {onset:.2f}s",
                  check_id=cid)

def check_direction(v, shots, ep_num, director=None,
                        voice_rows=None, pool=None):
    """Scene-director gate (owner 2026-12-14): from E21 a
    shotlist without a director pass does not seal
    scene_sample. director is the structured shotlist
    `director_pass` {chapters:[{title,question,hero_shot}],
    seam:{shot_id,hold_s}} or the packet director-pass.md
    text carrying Chapter/Seam/Hero-hold declarations.
    Metrics are asset_mix.director_metrics (one home)."""
    if ep_num is None or ep_num < MOTION_MIX_FROM_EPISODE:
        return
    cid = 'validator.motion_checklist'
    chapters = seam = None
    if isinstance(director, dict):
        chapters = director.get("chapters")
        seam = director.get("seam")
    elif isinstance(director, str) and director.strip():
        import re as _re
        chapters = _re.findall(r"(?im)^#+\s*chapter\b.*$",
                               director)
        m = _re.search(
            r"(?im)^.*seam.*?(E\d+[_-]\d+).*?"
            r"(\d+(?:\.\d+)?)\s*s\b", director)
        seam = ({"shot_id": m.group(1),
                 "hold_s": float(m.group(2))} if m else None)
        if not _re.search(r"(?im)hero hold", director):
            chapters = None
    if not chapters or len(chapters) < 2:
        v.add("director pass: no chapter map declared "
              "(>=2 chapters with question + hero hold) — "
              "a shotlist without a director pass does not "
              "seal scene_sample (docs/RULES.md S24)",
              check_id=cid)
    # Seam is DERIVED from the voice record (split time +
    # measured breath), never trusted from declaration.
    # A declared seam that disagrees with the derived one
    # is a defect; no voice record = fail closed.
    derived = _asset_mix.derive_seam(voice_rows, shots) \
        if voice_rows is not None else None
    if voice_rows is not None:
        if derived is None or not derived["shot_id"] \
                or not derived["asset_backed"] \
                or not (1.4 <= derived["breath_s"] <= 1.8):
            v.add("director pass: derived narration seam "
                  f"{derived} is not a chapter beat "
                  "(asset-backed seam shot, measured "
                  "breath 1.4-1.8s; 5s is dead air) — "
                  "the split must read as a new chapter, "
                  "never a splice", check_id=cid)
        elif isinstance(seam, dict) and seam.get("shot_id") \
                and seam["shot_id"] != derived["shot_id"]:
            v.add("director pass: declared seam shot "
                  f"{seam['shot_id']} disagrees with the "
                  f"voice-record seam {derived['shot_id']} "
                  f"(split {derived['split_s']}s)",
                  check_id=cid)
    else:
        _hold = float(seam.get("hold_s") or 0) \
            if isinstance(seam, dict) else 0
        if not isinstance(seam, dict) \
                or not seam.get("shot_id") \
                or not (1.4 <= _hold <= 1.8):
            v.add("director pass: narration seam has no "
                  "chapter beat (seam shot with "
                  "photo/question/music breath, 1.4-1.8s "
                  "hold; 5s is dead air)", check_id=cid)
    # Pull list: direction.json images must exist in the
    # pool before pool seal — direction without sourced
    # images is a wish list.
    if isinstance(director, dict) and pool is not None:
        _assets = (pool.get("assets") or {}) \
            if isinstance(pool, dict) else {}
        _files = {e.get("file") for e in _assets.values()
                  if isinstance(e, dict)}
        for img in director.get("images") or []:
            name = img.get("file") or img.get("id") \
                if isinstance(img, dict) else img
            if name not in _assets and name not in _files:
                v.add(f"director pass: pull-list image "
                      f"{name!r} is not in the pool — "
                      f"direction images must exist "
                      f"before pool seal", check_id=cid)
    m = _asset_mix.director_metrics(shots)
    # The >=55% asset-backed (archival) runtime floor binds only
    # before VISUAL_SPEC_FROM_EPISODE: the positive visual spec
    # (owner 2026-12-30) makes coded visuals ~80% of the film.
    if ep_num < VISUAL_SPEC_FROM_EPISODE \
            and m["asset_backed_runtime_pct"] < 55.0:
        v.add(f"director pass: asset-backed runtime "
              f"{m['asset_backed_runtime_pct']:.1f}% < 55% "
              f"— real photo/document is the base, motion "
              f"layered on it", check_id=cid)
    if m["text_on_matte_pct"] > 12.0:
        v.add(f"director pass: bare text-on-matte "
              f"{m['text_on_matte_pct']:.1f}% of shots > "
              f"12% cap", check_id=cid)
    if m["diagram_shots"] > 12:
        v.add(f"director pass: {m['diagram_shots']} diagram "
              f"shots > 12 — diagrams are seasoning for "
              f"number/flow/time/place, not the film",
              check_id=cid)
    if m["max_same_template_run"] > 3:
        v.add(f"director pass: same-template run "
              f"{m['max_same_template_run']} > 3 — no "
              f"metronome grammar", check_id=cid)
    for sid in m["diagram_purpose_violations"]:
        v.add(f"{sid}: diagram purpose must be declared "
              f"number|flow|time|place — diagrams only "
              f"for number/flow/time/place, never "
              f"decoration", check_id=cid)
    # Folded motion-checklist caps (one direction_check;
    # check_motion_checklist deleted as duplicate gate).
    _n = len(shots)
    if _n:
        _motion = sum(
            1 for s in shots
            if s.get("template") in MOTION_TEMPLATES
            or _asset_mix.has_qualifying_event(s))
        if _motion < 6 or _motion / _n < 0.15:
            v.add(f"direction: only {_motion}/{_n} animated "
                  f"motion/data-viz shots (need >=6 and "
                  f">=15%)", check_id=cid)
        _dg = [bool(((s.get("props") or {}).get("diagram")
                     or {}).get("layout")) for s in shots]
        if sum(_dg) / _n > 0.40:
            v.add(f"direction: diagram scenes "
                  f"{sum(_dg)}/{_n} >40% — repetitive "
                  f"diagram grammar", check_id=cid)
        _run = 0
        for s, is_dg in zip(shots, _dg):
            _run = _run + 1 if is_dg else 0
            if _run >= 3:
                v.add(f"{s.get('shot_id')}: direction: 3+ "
                      f"consecutive diagram scenes",
                      check_id=cid)
                break
        _run = 0
        for s in shots:
            _slide = _asset_mix.is_slideshow(s) and s.get(
                "template") in ("KineticStatement",
                                "QuoteCard")
            _run = _run + 1 if _slide else 0
            if _run >= 4:
                v.add(f"{s.get('shot_id')}: direction: 4+ "
                      f"consecutive text-slide shots "
                      f"(PowerPoint run)", check_id=cid)
                break
    for sid in m["transition_violations"]:
        v.add(f"{sid}: transition kind outside the small "
              f"vocabulary cut|dissolve|wipe",
              check_id=cid)


MOTION_TEMPLATES = {"MoneyFlow2","AnimatedLineChart","HeroObject","MapShot","UnitGrid2","ShareDonut2","TimelineChart2","WaterfallChart2","SlopeChart2","DualLineChart2","TimeBreakdown2","AreaCompare","LineChart"}
def _parse_value_text(text):
    """(numeric core, unit suffix, decimals) of a valueText, or
    None. The unit is the scale suffix (M/B/K or % or x); a
    $-prefix is currency, not a unit."""
    if not isinstance(text, str):
        return None
    p = parse_declared_text(text)
    if p is None:
        return None
    _prefix, numeric, suffix = p
    try:
        core = float(numeric.replace(",", ""))
    except ValueError:
        return None
    if "-" in _prefix:
        core = -abs(core)
    unit = (suffix or "").strip().upper()
    return core, unit, _value_text_decimals(text)


#: Prefix/suffix shapes of a string that IS a declared
#: value (as opposed to prose that merely CONTAINS a
#: number): parse_declared_text extracts a number from
#: 'In 1893 the chain tightened.' with prefix 'In ' and
#: suffix ' the chain tightened.' — a declared value's
#: prefix is only currency/sign and its suffix only a
#: scale or unit.
_VALUE_PREFIXES = {"", "$", "-", "-$", "$-"}
_VALUE_SUFFIXES = {"", "%", "M", "B", "K", "X", "MILLION",
                   "BILLION", "THOUSAND"}


def _strict_value_text(text):
    """_parse_value_text, strict: the WHOLE string must be
    the declared value ('$41,340,181', '-$50', '25%',
    '$65.0M'), not prose containing a number. Returns the
    (core, unit, decimals) tuple or None."""
    if not isinstance(text, str):
        return None
    p = parse_declared_text(text)
    if p is None:
        return None
    prefix, _numeric, suffix = p
    if prefix.strip().upper() not in _VALUE_PREFIXES:
        return None
    if (suffix or "").strip().upper() not in _VALUE_SUFFIXES:
        return None
    return _parse_value_text(text)


def _display_core(value, value_text):
    """The number a component DISPLAYS: its valueText's core
    when it carries one, else its value."""
    parsed = _parse_value_text(value_text)
    if parsed is not None:
        return parsed[0]
    if isinstance(value, (int, float)) \
            and not isinstance(value, bool):
        return float(value)
    return None


import csv as _csv
import io as _io


def _claim_bound_elements(shot):
    """Every payload element of a shot that carries a claim
    binding: a dict under the shot's props with a non-empty
    string 'claim' field — INCLUDING the props dict itself
    (external verification round, 2026-12-05: the walk
    below never returns the prop root, so a claim key the
    author placed at props level produced ZERO bindings
    and the value it bound was never judged; the binding
    now judges wherever in the props tree the key sits).
    Returns [(path, element)]."""
    out = []
    props = shot.get("props")
    if isinstance(props, dict):
        cid = props.get("claim")
        if isinstance(cid, str) and cid.strip():
            out.append(("props", props))
        for path, el in _payload_elements(props):
            cid = el.get("claim")
            if isinstance(cid, str) and cid.strip():
                out.append((path, el))
    return out


def _element_display_number(el):
    """The (value, valueText) a claim-bound element displays:
    its own value/valueText pair, or — the NumberCard shape —
    the numeric core of a value dict's text. Round-3 P10:
    an element that IS a value dict (its own 'text' parses
    as a declared value) displays that number — until this
    round a NumberCard's value dict could carry a claim id
    that resolved but never verified, because no branch
    read the dict's own text (the report set E14_04's card
    to $65,000,000 and nothing fired). Prose texts do not
    parse as declared values, so statement/label dicts are
    never misread as figures."""
    val = el.get("value")
    vtext = el.get("valueText")
    if not isinstance(vtext, str):
        vtext = None
    if isinstance(val, dict):
        t = val.get("text")
        if isinstance(t, str):
            p = _parse_value_text(t)
            if p is not None:
                return p[0], t
        return None, vtext
    if isinstance(val, (int, float)) \
            and not isinstance(val, bool):
        return float(val), vtext
    if vtext is not None:
        p = _parse_value_text(vtext)
        if p is not None:
            return p[0], vtext
    own = el.get("text")
    if isinstance(own, str):
        p = _strict_value_text(own)
        if p is not None:
            return p[0], own
    # Verification round 2, item 7: an element whose
    # figure lives in its LABEL (a timeline milestone —
    # '$74.1M · JAN 1894' — or a PhotoCard title/subline)
    # displays that figure; until this round such an
    # element could carry a claim id yet read as 'no
    # readable numeric value', so a milestone 'can't bind
    # at all'. The label's figure is returned with its
    # own figure text, so the scale matcher reads it at
    # the scale the label declares.
    for key in ("label", "title", "subline"):
        fig = _label_figure(el.get(key))
        if fig is not None:
            return fig[0], fig[1]
    return None, vtext


#: Ledger row statuses that may BIND (round-3 P10, as a
#: deny-list; verification round 2, 2026-12-05, item 5,
#: as an ALLOWLIST). Round 3 refused a named set —
#: dropped / contradicted / rejected / removed /
#: withdrawn / unresolved — and everything else bound.
#: The second verification round showed the set omitted
#: the literal recorded status 'superseded': a row
#: recorded 'superseded' bound clean. Absence is never
#: a pass, so the rule is inverted: a row binds only
#: when its recorded status AFFIRMATIVELY stands. The
#: ledgers annotate the standing word ('verified (Gate
#: 2: …)', 'verified incl. rates (…)'), so the standing
#: word is the status's first token; the bindable
#: vocabulary is the one the real ledgers record for
#: rows that stand — verified, confirmed, corrected (a
#: corrected row binds its correction, never the values
#: it supersedes), supported. A ledger with no status
#: recorded for the row ('' — the pre-status-column
#: shape) binds as before. EVERY other status refuses
#: BY NAME: dropped, contradicted, unresolved,
#: press-only, secondary, superseded, and any status a
#: future ledger invents.
_CLAIM_BINDABLE_STATUS_HEADS = {"verified", "confirmed",
                                "corrected", "supported"}


def _status_head(status):
    """The standing word of a recorded status: its first
    token, lower-cased and stripped of punctuation (the
    annotation that follows it — '(Gate 2: …)', 'incl.
    rates (…)' — is commentary on the standing word,
    not a different status). '' when no status is
    recorded."""
    s = (status or "").strip().lower()
    if not s:
        return ""
    return s.split()[0].strip("(),;")

#: The episode from which claim binding runs in
#: DESIGNATED mode (round-3 fix 1): the ledger's
#: claim_value column designates the row's binding
#: value SET (one value, or several ';'-separated —
#: designated-mode value sets: a row like E15 C02
#: binds 1,350 / 2,293 / 1,453, one per chart point).
#: A ledger that predates the column designates
#: through a sidecar instead (load_claim_designations
#: — the E15 bridge); a ledger with neither cannot
#: run the designated check.
CLAIM_DESIGNATED_FROM_EPISODE = 2  # era skip removed 2026-12-25

_CORRECTED_SPLIT = re.compile(r"-\s*CORRECTED\b", re.I)

#: Bound qualifiers (external verification round,
#: 2026-12-05, item 3; strictness sharpened by the
#: second extension): a ledger row may state its value
#: as a BOUND, not an exact figure — E14 C18 states the
#: Sherman-note total issued to July 15 1893 as 'more
#: than $147,000,000'. The bare-number binding reduced
#: the row to 147000000, so an EXACT counter landing on
#: $147,000,000 validated against a lower bound: the
#: qualifier was modelled nowhere. The vocabulary is
#: deliberately small — the five bound phrases the
#: ledgers record — and each maps to the screen forms
#: a card label may carry. The forms preserve the
#: bound's STRICTNESS: 'more than' excludes equality,
#: so its forms are OVER / MORE THAN — 'OR MORE'
#: includes equality and WEAKENS a more-than bound
#: (it is the correct form for 'at least', which
#: includes equality). A label carrying a weaker form
#: fails exactly like a label carrying none.
_QUALIFIER_PHRASES = (("more than", "more_than"),
                      ("at least", "at_least"),
                      ("nearly", "nearly"),
                      ("over", "over"),
                      ("under", "under"))

_QUALIFIER_SCREEN_FORMS = {
    "more_than": ("OVER", "MORE THAN"),
    "over": ("OVER", "MORE THAN"),
    "at_least": ("AT LEAST", "OR MORE"),
    "nearly": ("NEARLY",),
    "under": ("UNDER", "OR LESS", "LESS THAN"),
}

_QUALIFIER_RE = re.compile(
    r"\b(more than|at least|nearly|over|under)\s+"
    r"(?:about\s+|around\s+)?\$?\s*"
    r"(\d[\d,]*(?:\.\d+)?)\s*"
    r"(million|billion|thousand|%|[mbk]\b)?", re.I)

_QUALIFIER_SCALES = {"million": 10 ** 6,
                     "billion": 10 ** 9,
                     "thousand": 10 ** 3,
                     "m": 10 ** 6, "b": 10 ** 9,
                     "k": 10 ** 3}


def _row_qualifiers(row):
    """The (value, qualifier-key) pairs a ledger row
    states, parsed from the row's recorded value texts:
    its CLAIM text and its claim_value cell. (Never the
    source column — its prose quotes other documents
    and is not the row's own assertion.)"""
    texts = [row.get("claim") or ""]
    cell = (row.get("claim_value") or "").strip()
    if cell:
        texts.append(cell)
    out = []
    for text in texts:
        for m in _QUALIFIER_RE.finditer(text):
            key = next(k for p, k in _QUALIFIER_PHRASES
                       if p == m.group(1).lower())
            num = float(m.group(2).replace(",", ""))
            scale = _QUALIFIER_SCALES.get(
                (m.group(3) or "").lower())
            if scale:
                num *= scale
            out.append((num, key))
    return out


def _shot_label_texts(shot):
    """Every label text a shot renders, for the
    qualifier binding: any 'label' field under the
    props — a plain string, or a text dict's 'text'
    (the NumberCard shape: props.label.text, where
    E14_33 carries 'OR MORE BY JULY 15, 1893')."""
    out = []

    def walk(node):
        if isinstance(node, dict):
            lab = node.get("label")
            if isinstance(lab, str):
                out.append(lab)
            elif isinstance(lab, dict) \
                    and isinstance(lab.get("text"), str):
                out.append(lab["text"])
            for val in node.values():
                walk(val)
        elif isinstance(node, list):
            for val in node:
                walk(val)

    props = shot.get("props")
    if isinstance(props, dict):
        walk(props)
    return out


def _row_numbers(row):
    """Every number a ledger row states, from the WHOLE
    row's text (see _parse_claim_ledger)."""
    parts = []
    for val in row.values():
        if isinstance(val, list):
            parts.extend(str(x) for x in val if x)
        elif val:
            parts.append(str(val))
    return _anchor_numbers(",".join(parts)), ",".join(parts)


_QUALIFIER_LEAD_RE = re.compile(
    r"^(?:more than|at least|nearly|over|under)\s+"
    r"(?:about\s+|around\s+)?", re.I)


def _designated_form_value(form):
    """The number ONE designated value form names, or
    None when the form is not a declared value: a
    leading bound qualifier ('more than $147,000,000' —
    the qualifier itself binds through _row_qualifiers)
    is stripped, then the WHOLE remainder must parse
    as a declared value at its own declared scale
    (_strict_value_text read through
    _ANCHOR_UNIT_SCALES — the same declared-text
    language the display side is judged in, so a form
    and a display can never disagree about scale)."""
    text = _QUALIFIER_LEAD_RE.sub("", (form or "").strip())
    parsed = _strict_value_text(text)
    if parsed is None:
        return None
    core, unit, _dec = parsed
    scale = _ANCHOR_UNIT_SCALES.get(unit)
    if scale is None:
        return None
    return core * scale


def _designated_cell_values(cid, cell):
    """The VALUE SET a claim_value cell designates
    (designated-mode value sets): the cell lists the
    row's binding values separated by ';' — the
    ledger's own list punctuation (E15 C02's claim text
    states its three suspensions '1,350 in 1930; 2,293
    in 1931; 1,453 in 1932'). Each item must be one
    declared value or the ledger is misshapen
    (ValueError): a cell whose items name no parseable
    value designates nothing, and an unparseable item
    must not pass silently as prose."""
    vals = set()
    for item in cell.split(";"):
        item = item.strip()
        if not item:
            continue
        val = _designated_form_value(item)
        if val is None:
            raise ValueError(
                f"ledger row {cid}: claim_value item "
                f"{item!r} is not a declared value — a "
                f"designated cell lists the row's binding "
                f"values, one declared value per "
                f"';'-separated item")
        vals.add(val)
    if not vals:
        raise ValueError(
            f"ledger row {cid}: claim_value {cell!r} "
            f"designates no value")
    return vals


def _parse_claim_ledger(text):
    """The full ledger parse: (numbers, dups, designated,
    status, superseded, qualifiers).

    numbers: {claim_id: [numbers the row states]} —
    extracted from the whole row's text via the anchor
    machinery (_anchor_numbers: digit forms and
    number-words alike, scales folded), because the
    recorded ledgers carry unquoted commas inside
    figures ($41,340,181 in E11's C13 spills across CSV
    fields); joining the row's values on commas restores
    the figure as written.

    designated: when the ledger carries a claim_value
    column, {claim_id: the row's designated binding
    value SET (a set of numbers — one for the common
    single-value cell, several for a ';'-separated
    cell), or None for a row whose cell is empty};
    every cell item must be one declared value or the
    ledger is misshapen (ValueError). None (the map
    itself) when the column does not exist — the
    legacy format; a column-less ledger designates
    through a sidecar instead (load_claim_designations
    returns this same map shape).

    status: {claim_id: the row's recorded status,
    lower-cased} ('' when the ledger has no status
    column or the cell is empty).

    qualifiers: {claim_id: [(value, qualifier-key)]}
    — the BOUNDS the row states (verification round,
    item 3: 'more than $147,000,000'), parsed by
    _row_qualifiers from the claim text and the
    claim_value cell.

    superseded: for a row whose status is 'corrected'
    and whose claim text carries the recorded split
    marker ('- CORRECTED…' — the Gate 1 form: 'Briefs:
    <wrong> - CORRECTED: <right>'), ALL the numbers the
    BRIEF half states — the brief half is the wrong
    statement of the row's quantity and validates
    nothing (round-3 P10). Not brief-minus-standing:
    E14 C12's correction half re-mentions $65M (as the
    Jul 1894 reserve and the contract gold — different
    quantities), so a set difference left the rejected
    figure valid; the brief half's figures are refused
    as the brief's assertion, and the correction half's
    own figures validate through the standing text."""
    rows = list(_csv.DictReader(_io.StringIO(text)))
    if not rows:
        raise ValueError("the ledger carries no rows")
    if "claim_id" not in rows[0]:
        raise ValueError("the ledger carries no claim_id column")
    has_designated = "claim_value" in rows[0]
    has_status = "status" in rows[0]
    ledger, dups = {}, []
    designated = {} if has_designated else None
    status, superseded = {}, {}
    qualifiers = {}
    for row in rows:
        cid = (row.get("claim_id") or "").strip()
        if not cid:
            continue
        nums, joined = _row_numbers(row)
        if cid in ledger:
            dups.append(cid)
        ledger[cid] = nums
        qualifiers[cid] = _row_qualifiers(row)
        st = ((row.get("status") or "").strip().lower()
              if has_status else "")
        status[cid] = st
        if has_designated:
            cell = (row.get("claim_value") or "").strip()
            if not cell:
                designated[cid] = None
            else:
                designated[cid] = _designated_cell_values(
                    cid, cell)
        if st == "corrected":
            # The split runs on the CLAIM text, not the
            # joined row: the joined text carries the
            # claim id itself ('C12' extracts as 12) and
            # the source column's figures, which are not
            # values the row states or supersedes.
            claim_text = row.get("claim") or joined
            m = _CORRECTED_SPLIT.search(claim_text)
            if m:
                superseded[cid] = set(_anchor_numbers(
                    claim_text[:m.start()]))
    if not ledger:
        raise ValueError("the ledger carries no claim rows")
    return ledger, dups, designated, status, superseded, \
        qualifiers


def load_claim_ledger(path):
    """Parse an episode claim ledger (claim-ledger.csv) into
    ({claim_id: [numbers the row states]}, [duplicate ids]).
    Read-only: the ledger is evidence and is never written
    by this tool. Raises ValueError on an unreadable or
    misshapen ledger. (The full parse — designated
    values, statuses, superseded values, qualifiers — is
    load_claim_ledger_full.)"""
    ledger, dups, _d, _s, _x, _q = _parse_claim_ledger(
        Path(path).read_text(encoding="utf-8"))
    return ledger, dups


def load_claim_ledger_full(path):
    """The full ledger parse (round-3 fix 1 + P10;
    verification round item 3 added qualifiers):
    (numbers, dups, designated, status, superseded,
    qualifiers) — see _parse_claim_ledger."""
    return _parse_claim_ledger(
        Path(path).read_text(encoding="utf-8"))


def _standing_claim_text(row):
    """The text of a ledger row that STANDS: for a
    'corrected' row, the half after the recorded split
    marker (the brief half is the wrong statement of
    the row's quantity and designates nothing — the
    round-3 P10 discipline, applied to designation);
    otherwise the whole claim text. Never the source
    column: its prose quotes other documents and is
    not the row's own assertion."""
    claim_text = row.get("claim") or ""
    if _status_head(row.get("status") or "") == "corrected":
        m = _CORRECTED_SPLIT.search(claim_text)
        if m:
            return claim_text[m.end():]
    return claim_text


def _form_appears_verbatim(form, text):
    """A designated form appears in a row's standing
    claim text AS ITSELF — not as a fragment of a
    larger figure: '25' inside '250' is not the row
    stating 25, and '34' inside '15.34' is not the row
    stating 34. The form must stand with no digit,
    thousands comma or decimal point fused to either
    side of it."""
    pat = (r"(?<![0-9,.])" + re.escape(form) +
           r"(?![0-9,])(?!\.[0-9])")
    return re.search(pat, text) is not None


def load_claim_designations(ledger_path, sidecar_path):
    """The designated map for a ledger that predates
    the claim_value column, built from a DESIGNATIONS
    SIDECAR (designated-mode value sets — the E15
    bridge): a JSON object {claim_id: [written forms]}
    authored from the sealed ledger. Every form must
    (a) name a real row of the ledger, (b) appear
    VERBATIM in that row's own standing claim text —
    the sidecar designates only what the sealed row
    itself states, so it cannot invent a value the
    Gate 1 record never made — and (c) parse as one
    declared value at its declared scale. The returned
    map covers every ledger row: a row the sidecar
    does not name designates nothing (None), exactly
    an empty claim_value cell. Raises ValueError on
    any violation — a misshapen or unfaithful sidecar
    fails closed, like a misshapen ledger. A ledger
    that already carries the claim_value column
    refuses a sidecar outright: two designation
    sources for one row are a conflict, never a merge."""
    ledger_text = Path(ledger_path).read_text(
        encoding="utf-8")
    rows = list(_csv.DictReader(_io.StringIO(ledger_text)))
    if not rows or "claim_id" not in rows[0]:
        raise ValueError(
            "the ledger carries no claim_id column")
    if "claim_value" in rows[0]:
        raise ValueError(
            "the claim ledger already designates through "
            "its claim_value column — a designations "
            "sidecar beside it is a second, conflicting "
            "designation source")
    try:
        sidecar = json.loads(
            Path(sidecar_path).read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(
            f"the designations sidecar is not valid "
            f"JSON: {exc}") from exc
    if not isinstance(sidecar, dict):
        raise ValueError(
            "the designations sidecar must be a JSON "
            "object {claim_id: [written forms]}")
    by_id = {}
    for row in rows:
        cid = (row.get("claim_id") or "").strip()
        if cid:
            by_id[cid] = row
    designated = {cid: None for cid in by_id}
    for cid, forms in sidecar.items():
        if cid not in by_id:
            raise ValueError(
                f"designations sidecar: claim {cid!r} is "
                f"not a row of the episode claim ledger")
        if not isinstance(forms, list) or not forms \
                or any(not isinstance(f, str)
                       or not f.strip() for f in forms):
            raise ValueError(
                f"designations sidecar: claim {cid} must "
                f"map to a non-empty list of written "
                f"forms")
        standing = _standing_claim_text(by_id[cid])
        vals = set()
        for form in forms:
            form = form.strip()
            if not _form_appears_verbatim(form, standing):
                raise ValueError(
                    f"designations sidecar: form {form!r} "
                    f"does not appear verbatim in claim "
                    f"{cid}'s standing claim text — the "
                    f"sidecar may designate only what the "
                    f"sealed row itself states")
            val = _designated_form_value(form)
            if val is None:
                raise ValueError(
                    f"designations sidecar: form {form!r} "
                    f"for claim {cid} is not a declared "
                    f"value at a declared scale")
            vals.add(val)
        designated[cid] = vals
    return designated


def check_claim_bindings(v, shot, ledger, designated=None,
                         status=None, superseded=None,
                         episode_num=None, qualifiers=None):
    """ROOT-FIX BATCH 2, ITEM 1 — claims-value binding;
    ROUND-3 fix 1 + P10 — designated values and status.

    Every element that CARRIES a claim binding (a 'claim' id)
    must (a) resolve to a real row of the episode's claim
    ledger and (b) display the number that row DESIGNATES
    — the plotted value must equal the ledger row's value
    at the displayed precision (the anchor matcher's
    scale/precision family: $41.3M satisfies a row stating
    $41,340,181; a one-digit alteration does not).

    Two binding modes:
      DESIGNATED (episode >= CLAIM_DESIGNATED_FROM_EPISODE,
      the format for new packets): the row's claim_value
      column designates the value SET the row binds —
      one value, or several ';'-separated values for a
      row whose design displays more than one of its
      figures (E15 C02's three suspension counts, one
      per chart point). Whole-row matching let any
      number ANYWHERE in a row's text validate — the
      statute date 1890 in E14 C01's text ('Act of
      July 14 1890') passed as C01's value. A row
      carrying no designated value refuses bindings in
      this mode. A ledger that predates the column
      designates through a sidecar instead
      (load_claim_designations — the E15 bridge: the
      sealed ledger is never edited, and every
      designated form must appear verbatim in its
      row's own standing claim text). When a packet
      has NEITHER source, the caller reports the run
      INCOMPLETE (the designated check cannot run)
      and elements are counted here but not
      value-checked.
      LEGACY (pre-existing rows and episodes): whole-row
      matching, the recorded behaviour — MINUS the values
      a 'corrected' row supersedes and MINUS every value
      of a row whose status refuses it (round-3 P10: a
      dropped/contradicted/unresolved row validates
      nothing, in either mode — E14 C27 'dropped' stated
      25% and C12's brief half stated $65M, and both
      validated against the rows that reject them).

    QUALIFIERS (verification round, item 3): a value the
    row states as a BOUND (more than / at least / over /
    nearly / under — _row_qualifiers) binds together
    with its qualifier: the shot's labels must carry the
    bound's screen form at full strictness, or the
    rendering misstates the claim even when the number
    matches.

    COVERAGE, stated honestly: this binds ONLY elements
    that declare a claim id; from episode 15 the coverage
    check (check_claim_coverage) makes an undeclared
    plotted figure INCOMPLETE, so on new packets every
    plotted/displayed figure is bound. An EPISODE
    shotlist whose elements carry claim ids but for which
    no ledger was supplied (--claims) is INCOMPLETE,
    never a pass (the A-F4/F-31 discipline); episode-less
    lab/grid/fixture shotlists carry claim ids as
    template-grammar data with no ledger in existence,
    and for them the binding engages only when a ledger
    is supplied. Returns the number of bindings found."""
    sid = shot.get("shot_id")
    bound = _claim_bound_elements(shot)
    designated_mode = episode_num is not None and \
        episode_num >= CLAIM_DESIGNATED_FROM_EPISODE
    for path, el in bound:
        cid = el["claim"].strip()
        if ledger is None:
            continue  # counted here; reported once, globally
        label = (f"{sid}: element {path} (claim {cid})")
        if cid not in ledger:
            v.add(f"{label}: claim id {cid!r} does not "
                  f"resolve to any row of the episode claim "
                  f"ledger — a plotted value bound to a claim "
                  f"that does not exist (root-fix batch 2, "
                  f"item 1)", check_id='validator.claim_value_binding')
            continue
        st = (status or {}).get(cid, "")
        if st and _status_head(st) not in \
                _CLAIM_BINDABLE_STATUS_HEADS:
            v.add(f"{label}: claim {cid} is recorded "
                  f"{st!r} in the episode claim ledger — "
                  f"only a row whose status affirmatively "
                  f"stands (verified / confirmed / "
                  f"corrected / supported) validates a "
                  f"displayed value; every other recorded "
                  f"status refuses by name (round-3 P10; "
                  f"verification round 2, item 5 — the "
                  f"deny-list this replaces omitted the "
                  f"recorded status 'superseded', which "
                  f"bound clean)", check_id='validator.claim_value_binding')
            continue
        value, vtext = _element_display_number(el)
        if value is None:
            v.add(f"{label}: carries a claim binding but no "
                  f"readable numeric value/valueText — the "
                  f"binding cannot be verified (root-fix "
                  f"batch 2, item 1)", check_id='validator.claim_value_binding')
            continue
        if designated_mode:
            if designated is None:
                continue  # the caller reports the run
                # INCOMPLETE: neither a claim_value
                # column nor a designations sidecar, so
                # the designated check cannot run
            dv = designated.get(cid)
            if not dv:
                v.add(f"{label}: claim {cid} carries no "
                      f"designated claim_value in the "
                      f"ledger — from episode "
                      f"{CLAIM_DESIGNATED_FROM_EPISODE} a "
                      f"bound row must designate the "
                      f"value(s) it binds (round-3 fix 1; "
                      f"value sets: designated-mode "
                      f"value-set fix)", check_id='validator.claim_value_binding')
                continue
            candidates = sorted(dv)
        else:
            sup = (superseded or {}).get(cid) or set()
            if sup and _numeric_anchor_match(
                    value, vtext, sorted(sup)):
                # Refused through the SAME scale/precision
                # matcher the acceptance uses: the ledger
                # extracts a superseded '$65M' as 65, and
                # only the matcher sees that a displayed
                # 65,000,000 IS that figure. A mantissa
                # collision refuses too — fail-closed by
                # design: binding to a corrected row is
                # exactly where a wrong figure hides.
                v.add(f"{label}: displayed value "
                      f"{vtext if vtext is not None else value!r} "
                      f"is a value claim {cid} SUPERSEDES — "
                      f"the row's correction replaced it, so "
                      f"it validates nothing (round-3 P10)", check_id='validator.claim_value_binding')
                continue
            candidates = [n for n in ledger[cid]
                          if n not in sup]
        if not _numeric_anchor_match(value, vtext,
                                     candidates):
            v.add(f"{label}: displayed value "
                  f"{vtext if vtext is not None else value!r} "
                  f"is not the value the claim row "
                  f"{'designates' if designated_mode else 'states'}"
                  f" — the plotted value must equal the "
                  f"ledger row's value at the displayed "
                  f"precision (root-fix batch 2, item 1; "
                  f"round-3 fix 1/P10)", check_id='validator.claim_value_binding')
            continue
        # Verification round, item 3 — the QUALIFIER
        # binding: when the row states THIS value as a
        # bound ('more than $147,000,000'), the shot's
        # labels must carry the bound's screen form at
        # full strictness (OVER / MORE THAN for a
        # more-than bound; 'OR MORE' weakens it and
        # fails like a missing qualifier). An exact
        # count of a qualified value, or a weakened
        # rendering of it, misstates the claim.
        qkey = next(
            (k for qn, k in (qualifiers or {}).get(cid)
             or [] if _numeric_anchor_match(
                 value, vtext, [qn])), None)
        if qkey is not None:
            forms = _QUALIFIER_SCREEN_FORMS[qkey]
            joined = " ".join(
                _shot_label_texts(shot)).upper()
            if not any(re.search(
                    r"\b" + re.escape(form) + r"\b",
                    joined) for form in forms):
                v.add(f"{label}: claim {cid} states "
                      f"this value as a bound "
                      f"('{qkey.replace('_', ' ')}') but "
                      f"no label on the shot carries its "
                      f"screen form "
                      f"({' / '.join(forms)}) — an exact "
                      f"count, or a weaker form, "
                      f"misstates a qualified value "
                      f"(verification round, item 3)", check_id='validator.claim_value_binding')
    return len(bound)


#: The episode from which every plotted/displayed
#: figure must carry a claim id (round-3 fix 1b).
CLAIM_COVERAGE_FROM_EPISODE = 2  # era skip removed 2026-12-25

#: Payload subtrees that are NOT displayed-figure
#: surfaces for the coverage walk: narration word/group
#: timing data (a number WORD in a statement's word list
#: is narration, not a plotted figure) and count anchors
#: (a card's count keyframes belong to the card's one
#: figure — its value dict — not separate figures).
_COVERAGE_SKIP_KEYS = {"words", "groups", "anchors"}

_MONEY_FIGURE = re.compile(r"\$\s?\d")

_MONTH_TOKENS = {"jan", "january", "feb", "february",
                 "mar", "march", "apr", "april", "may",
                 "jun", "june", "jul", "july", "aug",
                 "august", "sep", "sept", "september",
                 "oct", "october", "nov", "november",
                 "dec", "december"}


def _label_figure(label):
    """The data figure a label presents, as (core, figure
    text) — the number AS WRITTEN and the exact substring
    stating it ('$74.1M', '503', '$147,000,000') — or
    None (verification round 2, item 7).

    A label presents a figure when it carries a $ figure
    anywhere ('THE RESERVE: $41,340,181'), or LEADS with
    a count followed by what it counts ('503 BANKS
    SUSPENDED', '158 NATIONAL BANKS'). The recorded
    discipline for incidental tokens holds: a bare number
    with nothing after it (a folio 'p. 47' carries its
    number mid-string and never leads), a bare year, a
    year-led label ('1893 · THE READING FAILS'), and a
    number followed by a month name ('1894 JAN') are
    DATE markers, not data figures — they are not
    flagged."""
    if not isinstance(label, str):
        return None
    t = label.strip()
    if not t:
        return None
    m = re.search(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[MBK%]?",
                  t)
    if m:
        digits = re.search(r"\d[\d,]*(?:\.\d+)?",
                           m.group(0))
        try:
            core = float(digits.group(0).replace(",", ""))
        except (ValueError, AttributeError):
            return None
        return core, m.group(0).strip()
    m = re.match(r"(\d[\d,]*(?:\.\d+)?)\s?([MBK])?\b", t)
    if not m:
        return None
    digits = m.group(1)
    try:
        core = float(digits.replace(",", ""))
    except ValueError:
        return None
    if m.group(2):
        return core, m.group(0)
    rest = t[m.end():].strip(" ·•—–-:,")
    if not rest:
        return None
    first = rest.split()[0].strip("·•—–-:,.").lower()
    if first in _MONTH_TOKENS:
        return None
    if core == int(core) and 1000 <= core <= 2099 \
            and "," not in digits and "." not in digits:
        return None
    return core, m.group(0)


def _figure_elements(props):
    """Every payload element that DISPLAYS a figure, as
    (path, element): a dict carrying a numeric 'value'
    (chart points, segments, steps, totals); a value dict
    whose own 'text' parses as a declared value (the
    NumberCard shape); a slope line's numeric
    before/after pair; a timeline milestone whose label
    presents a figure ($ or count — _label_figure; dates
    in labels are not figures and never match); and a
    card whose title or subline presents a figure (the
    PhotoCard shape — verification round 2, item 7: until
    this round those figures were invisible to coverage,
    so from episode 15 they would never even have been
    flagged INCOMPLETE)."""
    out = []

    def walk(node, path):
        if isinstance(node, dict):
            val = node.get("value")
            if isinstance(val, (int, float)) \
                    and not isinstance(val, bool):
                out.append((path, node))
            elif isinstance(node.get("text"), str) \
                    and _strict_value_text(
                        node["text"]) is not None:
                out.append((path, node))
            elif any(isinstance(node.get(k), (int, float))
                     and not isinstance(node.get(k), bool)
                     for k in ("before", "after")):
                out.append((path, node))
            elif isinstance(node.get("label"), str) \
                    and _label_figure(
                        node["label"]) is not None:
                out.append((path, node))
            elif (isinstance(node.get("title"), str)
                  and _label_figure(node["title"])
                  is not None) \
                    or (isinstance(node.get("subline"), str)
                        and _label_figure(node["subline"])
                        is not None):
                out.append((path, node))
            for k, val2 in node.items():
                if k in _COVERAGE_SKIP_KEYS:
                    continue
                walk(val2, f"{path}.{k}" if path else k)
        elif isinstance(node, list):
            for i, val2 in enumerate(node):
                walk(val2, f"{path}[{i}]")

    if isinstance(props, dict):
        for k, val in props.items():
            if k in _COVERAGE_SKIP_KEYS:
                continue
            walk(val, k)
    return out


def check_claim_coverage(v, shot):
    """ROUND-3 FIX 1b — claim coverage, from episode
    CLAIM_COVERAGE_FROM_EPISODE on: every plotted or
    displayed figure must carry a claim id, so every
    on-screen figure is ledger-bound by construction.
    E14's real charts declare zero claim ids (their
    figures were verified by the Gate 4 factual rounds
    instead — recorded in DECISIONS); the era key keeps
    that history untouched and binds new packets. An
    uncovered figure makes the run INCOMPLETE — the
    binding check cannot verify what was never declared
    — never a violation of the figure itself and never
    a silent pass. Returns the number of uncovered
    figures."""
    sid = shot.get("shot_id")
    props = shot.get("props")
    if not isinstance(props, dict):
        return 0
    uncovered = [(p, el) for p, el in _figure_elements(props)
                 if not (isinstance(el.get("claim"), str)
                         and el["claim"].strip())]
    if uncovered:
        paths = ", ".join(p for p, _e in uncovered[:6])
        v.add_incomplete(
            f"{sid}: {len(uncovered)} plotted/displayed "
            f"figure(s) carry no claim id ({paths}) — "
            f"from episode {CLAIM_COVERAGE_FROM_EPISODE} "
            f"every on-screen figure is bound to a claim "
            f"ledger row (round-3 fix 1b)", check_id='validator.claim_coverage')
    return len(uncovered)


_NUMW_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19}
_NUMW_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90}
_NUMW_SCALES = {"thousand": 10 ** 3, "million": 10 ** 6,
                "billion": 10 ** 9, "trillion": 10 ** 12}

_ABBREV_SCALES = {"k": "thousand", "m": "million",
                  "b": "billion"}


def _numbers_to_digits(t):
    """Spelled-out numbers to digits (round-3 fix 5):
    'five hundred' -> '500', 'one hundred and five
    thousand' -> '105000'. A phrase starts at a unit/tens
    word and composes hundred/scale words; 'and' is
    tolerated inside a phrase but never ends one. Words
    that are not part of a number phrase pass through
    untouched ('hundreds of banks' is not a phrase: the
    plural is a different token, and a bare scale word
    never starts one)."""
    words = [(m.group(0), m.start(), m.end())
             for m in _re.finditer(r"[a-z]+", t)]
    out = []
    last = 0
    i = 0
    while i < len(words):
        w = words[i][0]
        if w not in _NUMW_UNITS and w not in _NUMW_TENS:
            i += 1
            continue
        total, current, j, end_word = 0, 0, i, i
        while j < len(words):
            if j > i:
                gap = t[words[j - 1][2]:words[j][1]]
                if gap not in (" ", "-"):
                    break
            wj = words[j][0]
            if wj in _NUMW_UNITS:
                current += _NUMW_UNITS[wj]
            elif wj in _NUMW_TENS:
                current += _NUMW_TENS[wj]
            elif wj == "hundred":
                current = max(current, 1) * 100
            elif wj in _NUMW_SCALES:
                total += max(current, 1) * _NUMW_SCALES[wj]
                current = 0
            elif wj == "and" and j > i:
                j += 1
                continue
            else:
                break
            end_word = j
            j += 1
        value = total + current
        out.append(t[last:words[i][1]])
        out.append(str(value))
        last = words[end_word][2]
        i = end_word + 1
    out.append(t[last:])
    return "".join(out)


#: Round 8 (re-attack 3, N5/N8): the optional space sits
#: INSIDE the dollar group. The old form — (\$?)\s?(\d…)
#: — let the space before a bare figure be eaten whenever
#: the character before that space was not a letter or
#: digit, i.e. after ", ", ": ", "; " or "(": the figure
#: token then glued onto the punctuated word
#: ('house,num<435>') and no figure pattern could match
#: it, so 'In the House, 435 to nothing' escaped every
#: wording of B2. A separator space now survives unless
#: it follows a literal '$' ('$ 65' keeps its form).
_SCAN_NUMBER_RE = _re.compile(
    r"(?<![a-z\d])(\$\s?)?(\d+(?:\.\d+)?)\s?"
    r"(million|billion|thousand|percent|%)?(?![a-z])")


def _canon_number_token(m):
    """Canonical token(s) for a number expression
    (verification round 2, item 8ii): '65,000,000',
    '$65M' and '65 million' all carry '$num<65000000>'
    (the $ rides along only when the text carries it, so
    a $ pattern still requires a $ text), and a percent
    keeps its marker ('24 percent' and '24%' both become
    'num<24>%'). The closing '>' anchors the value's end:
    num<6500000> is never a substring of num<65000000>,
    and num<24.5>% never equals num<24>%.

    A SCALED expression emits TWO tokens — the bare core
    first, then the folded value ('$4.34 million' ->
    '$num<4.34> $num<4340000>') — because a pattern may
    state either form: B4's 'profit of $4.34' must still
    fire on a text stating the aggregate '$4.34 million'
    (the round-3 P10 standing test), while a scaled
    pattern matches the folded token (and, via
    _scan_pattern_forms' collapsed variant, a text that
    states the full number)."""
    core = float(m.group(2))
    unit = (m.group(3) or "").lower()
    prefix = "$" if m.group(1) else ""

    def fmt(x):
        return str(int(x)) if x == int(x) else repr(x)

    if unit in _NUMW_SCALES:
        scaled = core * _NUMW_SCALES[unit]
        return (f"{prefix}num<{fmt(core)}> "
                f"{prefix}num<{fmt(scaled)}>")
    tok = f"{prefix}num<{fmt(core)}>"
    if unit in ("percent", "%"):
        tok += "%"
    return tok


def _scan_pattern_forms(match):
    """The normal forms a banned pattern is tried in:
    its own normalisation, plus — when it states a
    scaled number (which normalises to a bare+folded
    token pair) — the collapsed form carrying only the
    folded token, so the pattern also matches a text
    that states the full number ('$65,000,000'), which
    normalises to the folded token alone."""
    n = _scan_normalise(match)
    collapsed = _re.sub(
        r"\$?num<[\d.]+> (?=\$?num<[\d.]+>)", "", n)
    forms = [n]
    if collapsed != n:
        forms.append(collapsed)
    return forms


def _scan_normalise(text):
    """Normal form for the banned-claims scan: lowercase,
    unicode dashes folded to '-', scale abbreviations
    expanded ('$65m' -> '$65 million' — round-3 P2: the
    abbreviated forms produced zero hits where the full
    form hit), spelled-out numbers folded to digits
    ('five hundred' -> '500' — round-3 fix 5), commas
    inside figures removed, whitespace collapsed, and
    every number expression canonicalised to ONE token
    (verification round 2, item 8ii: the full-number form
    '$65,000,000' escaped the '$65 million' patterns
    because the two normal forms never met).
    Patterns and texts pass through the same
    normalisation, so a pattern authored once matches
    its assertion across typographic drift and number
    form."""
    t = str(text or "").lower()
    t = t.replace("—", "-").replace("–", "-")
    # Round 8 (re-attack 3, N6): curly quotes fold to
    # their straight forms — a quote typeset with
    # ‘’“” is the same sentence as its recorded
    # straight-quoted form, and the curly marks are not
    # in _SCAN_TOKEN_EDGE, so an unfolded curly quote
    # glued itself to the neighbouring words and the
    # covered run never stood contiguous (a false
    # refusal of a recorded, refuted quote).
    t = t.replace("‘", "'").replace("’", "'")
    t = t.replace("“", '"').replace("”", '"')
    t = _re.sub(r"(\d(?:\.\d+)?)\s*([mkb])\b",
                lambda m: f"{m.group(1)} "
                          f"{_ABBREV_SCALES[m.group(2)]}",
                t)
    t = _numbers_to_digits(t)
    t = _re.sub(r"(?<=\d),(?=\d)", "", t)
    t = _SCAN_NUMBER_RE.sub(_canon_number_token, t)
    return " ".join(t.split())


def load_banned_claims(path):
    """Parse a packet's banned-claims.json into
    (patterns, refutations): patterns [{id, match,
    negated_by}], refutations [{id, sentence,
    refuting_sentence}] — the per-occurrence refutation
    records the post-era scanner requires (round-3
    amendment). Raises ValueError on a misshapen file —
    a banned list that cannot be read must fail closed,
    never scan as an empty list."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    pats = doc.get("patterns") if isinstance(doc, dict) \
        else None
    if not isinstance(pats, list) or not pats:
        raise ValueError("banned-claims file carries no "
                         "patterns list")
    out = []
    for i, p in enumerate(pats):
        if not isinstance(p, dict) \
                or not isinstance(p.get("match"), str) \
                or not p["match"].strip():
            raise ValueError(f"banned-claims pattern {i} "
                             f"carries no match phrase")
        neg = p.get("negated_by") or []
        if not isinstance(neg, list) \
                or not all(isinstance(x, str) for x in neg):
            raise ValueError(f"banned-claims pattern {i} "
                             f"negated_by is not a string list")
        out.append({"id": str(p.get("id") or f"P{i}"),
                    "match": p["match"], "negated_by": neg})
    refs = doc.get("refutations") or []
    if not isinstance(refs, list):
        raise ValueError("banned-claims refutations is "
                         "not a list")
    refutations = []
    for i, r in enumerate(refs):
        if not isinstance(r, dict) \
                or not isinstance(r.get("id"), str) \
                or not r["id"].strip() \
                or not isinstance(r.get("sentence"), str) \
                or not r["sentence"].strip() \
                or not isinstance(
                    r.get("refuting_sentence"), str) \
                or not r["refuting_sentence"].strip():
            raise ValueError(
                f"banned-claims refutation {i} is "
                f"misshapen: a record names the pattern "
                f"id, the exact occurrence sentence and "
                f"its refuting sentence")
        refutations.append(
            {"id": r["id"], "sentence": r["sentence"],
             "refuting_sentence": r["refuting_sentence"]})
    return out, refutations


def _prop_strings(node, out):
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, dict):
        for val in node.values():
            _prop_strings(val, out)
    elif isinstance(node, list):
        for val in node:
            _prop_strings(val, out)


#: The episode from which a banned-pattern occurrence
#: is excused ONLY by a per-occurrence refutation record
#: (round-3 amendment): sentence-level marker heuristics
#: cannot judge refutation — the proven variant '500
#: banks failed; the record does not say whether that is
#: accurate' carries a marker and refutes nothing.
BANNED_RECORDS_FROM_EPISODE = 2  # era skip removed 2026-12-25


def _scan_sentences(text):
    """The text's sentences, scan-normalised. Sentence
    splitting is DECIMAL-AWARE (round-3 P10): the naive
    '.' split cut '$4.34' in half, so the B4 pattern
    ('profit of $4.34') could never fire on any text —
    a decimal point between digits is protected before
    the split and restored after. A NEWLINE is not a
    sentence boundary (verification round 2, item 8i):
    the earlier split on [.!?\\n] let a banned claim
    split across a line break escape — the narration's
    lines are one text, so newlines fold to spaces
    before the split."""
    protected = _re.sub(
        r"(\d)\.(\d)",
        lambda m: m.group(1) + "\x00" + m.group(2),
        str(text or ""))
    protected = protected.replace("\n", " ")
    out = []
    for sent in _re.split(r"[.!?]+", protected):
        ns = _scan_normalise(sent.replace("\x00", "."))
        if ns:
            out.append(ns)
    return out


_SCAN_FIGURE_TOKEN_RE = _re.compile(r"^\$?num<[\d.]+>%?$")

#: Punctuation that clings to a token's edges in prose
#: (',', ';', '(', ...) — part of the sentence, never of
#: the word or figure it touches. Token comparison runs
#: on edge-stripped cores: the old substring test was
#: blind to a trailing comma ('500 banks failed, despite
#: ...' matched '500 banks failed'), and the token test
#: must keep that blindness exactly, on both sides.
_SCAN_TOKEN_EDGE = ",;:()[]{}\"'"


def _scan_form_hit(ns, form):
    """The char offset of a normalised pattern form's
    first match in the normalised sentence ns, or -1.

    Two arrangements match:
      (a) the form's tokens in written order, contiguous
          — the historical substring test, token-aligned;
      (b) WORD-ORDER SWAP (library remainder, 2026-12-05):
          when the form carries a figure (one contiguous
          run of num<...> tokens), the figure and the rest
          of the phrase also match on EITHER side of each
          other — the figure run contiguous, the remaining
          tokens contiguous in their written order,
          anything else in the sentence allowed between
          them. Number normalisation had already
          canonicalised the figure to one token, but
          matching stayed a written-order substring, so
          'the reserve was $65,000,000' escaped the
          '$65 million reserve' pattern while
          '$65,000,000 reserve' hit — an author had to
          enumerate a banned figure's word orders by hand
          (E14's B3 carries three). A form whose figure
          tokens are not one contiguous run keeps
          arrangement (a) only.
    The returned offset is the earliest matched
    component's start — what the refutation-marker rule
    compares against (a marker must precede the claim)."""
    tokens = [t.strip(_SCAN_TOKEN_EDGE)
              for t in ns.split(" ")]
    form_tokens = [t.strip(_SCAN_TOKEN_EDGE)
                   for t in form.split(" ")]
    offsets = []
    pos = 0
    for t in ns.split(" "):
        offsets.append(pos)
        pos += len(t) + 1

    def find_run(hay, needle):
        n = len(needle)
        for i in range(len(hay) - n + 1):
            if hay[i:i + n] == needle:
                return i
        return -1

    i = find_run(tokens, form_tokens)
    if i >= 0:
        return offsets[i]
    fig = [k for k, t in enumerate(form_tokens)
           if _SCAN_FIGURE_TOKEN_RE.match(t)]
    if not fig or fig != list(range(fig[0], fig[-1] + 1)):
        return -1
    figure = form_tokens[fig[0]:fig[-1] + 1]
    rest = form_tokens[:fig[0]] + form_tokens[fig[-1] + 1:]
    if not rest:
        return -1
    fi = find_run(tokens, figure)
    ri = find_run(tokens, rest)
    if fi < 0 or ri < 0:
        return -1
    return min(offsets[fi], offsets[ri])


def _scan_tokens(normalised_sentence):
    """A normalised sentence's tokens, edge-stripped as
    in _scan_form_hit."""
    return [t.strip(_SCAN_TOKEN_EDGE)
            for t in normalised_sentence.split(" ")]


def _run_in(hay, needle):
    """True iff needle's tokens stand contiguously in
    hay's."""
    n = len(needle)
    if n == 0 or n > len(hay):
        return False
    return any(hay[k:k + n] == needle
               for k in range(len(hay) - n + 1))


def _cue_sentence_map(n_sents, cue_texts):
    """Narration sentence index -> the cue that carries
    it (round 8, re-attack 3, item 1). The two texts are
    aligned as TOKEN STREAMS (a monotone matching-blocks
    alignment): the narration file carries material no
    cue carries (markdown headers — one heading stands
    glued to E15's first body sentence), and a cue may
    split or share a sentence, so a strict
    sentence-by-sentence walk breaks on the first
    divergence and never recovers. Each narration
    sentence takes the cue owning the majority of its
    aligned tokens; a sentence with no aligned token
    maps to None — fragments of it then excuse nothing
    (fail closed)."""
    out = [None] * len(n_sents)
    if not cue_texts:
        return out
    import difflib
    from collections import Counter
    n_toks, n_owner = [], []
    for i, s in enumerate(n_sents):
        toks = _scan_tokens(s)
        n_toks.extend(toks)
        n_owner.extend([i] * len(toks))
    c_toks, c_owner = [], []
    for cid, text in cue_texts:
        for s in _scan_sentences(text):
            toks = _scan_tokens(s)
            c_toks.extend(toks)
            c_owner.extend([cid] * len(toks))
    votes = {}
    matcher = difflib.SequenceMatcher(
        a=n_toks, b=c_toks, autojunk=False)
    for blk in matcher.get_matching_blocks():
        for off in range(blk.size):
            si = n_owner[blk.a + off]
            votes.setdefault(si, Counter())[
                c_owner[blk.b + off]] += 1
    for si, ctr in votes.items():
        out[si] = ctr.most_common(1)[0][0]
    return out


def _source_identity(label, shot_cues):
    """A scan source's position identity (round 8):
    ('narration', None), ('cue', cue id), ('shot', shot
    id) or ('other', None). Shot labels are the shot id,
    bare or with a joined-source suffix the CLI appends
    (' (displayed, joined)', ' (displayed, joined,
    swapped)')."""
    if label == "narration":
        return "narration", None
    if label.startswith("cue "):
        return "cue", label[4:]
    shots = shot_cues or {}
    if label in shots:
        return "shot", label
    for suffix in (" (displayed, joined, swapped)",
                   " (displayed, joined)"):
        if label.endswith(suffix) \
                and label[:-len(suffix)] in shots:
            return "shot", label[:-len(suffix)]
    return "other", None


def _fragment_excused(ns_tokens, occ):
    """Whether a fragment sentence presents the covered
    occurrence occ (round 8): the sentence itself; a
    contiguous piece of it (a quote split across a
    card's own lines — re-attack 3, N4); or a longer
    fragment whose covered run stands contiguously and
    whose every remaining token belongs to the covered
    sentence or its refutation (the joined sources glue
    the pair's own words around the quote). Any other
    word in the fragment — an affirming clause's, above
    all (re-attack 3, N2) — makes it a different
    sentence, not the recorded occurrence."""
    cov = occ["tokens"]
    if ns_tokens == cov:
        return True
    if _run_in(cov, ns_tokens):
        return True
    if _run_in(ns_tokens, cov) and \
            set(ns_tokens) <= set(cov) | set(occ["ref_tokens"]):
        return True
    return False


def _occurrence_excused(occ, src_kind, src_id, sent_idx,
                        ns_tokens, shot_cues):
    """The position test (round 8, re-attack 3, I4): a
    covered occurrence excuses only its own position —
    the narration at its sentence index, the cue that
    carries it, a shot bound to that cue — and only in
    a fragment form _fragment_excused admits. An
    identical twin at any other position is a new,
    unrecorded occurrence."""
    if src_kind == "narration":
        # The narration presents whole sentences, never
        # fragments: at the covered index the sentence
        # must BE the covered sentence — a superset
        # standing there (the quote with an affirming
        # clause, re-attack 3, N2) is not the occurrence
        # the record covers.
        return sent_idx == occ["idx"] \
            and ns_tokens == occ["tokens"]
    if occ["cue"] is None:
        return False
    if src_kind == "cue":
        if src_id != occ["cue"]:
            return False
    elif src_kind == "shot":
        if occ["cue"] not in (shot_cues or {}).get(
                src_id, []):
            return False
    else:
        return False
    return _fragment_excused(ns_tokens, occ)


def check_banned_claims(v, sources, patterns,
                        refutations=None, episode_num=None,
                        narration_text=None, cue_texts=None,
                        shot_cues=None):
    """ROOT-FIX BATCH 2, ITEM 2 — banned-claims scan;
    ROUND-3 fix 5 + amendment + P2/P10 — number forms,
    marker order, refutation records, decimal-aware
    splitting.

    The episode's Gate 1 record names the claims that must
    NOT reach the screen (E14's B1-B9: "over 500 banks
    failed", "the Dow fell 24%", "$65M reserve", ...). The
    packet carries them as banned-claims.json — {patterns:
    [{id, match, negated_by}]} — and this scan runs over
    the sealed narration text, the cue texts and every
    string in every shot's props (plus, per shot, the
    joined string of its prop texts — the displayed unit
    as rendered, round-3 P10).

    Matching is a normalised token test per SENTENCE
    (decimal-aware: '$4.34' is one figure, not a sentence
    boundary): the pattern form's tokens in written order,
    or — for a figure-bearing form — the figure and the
    rest of the phrase on either side of each other
    (_scan_form_hit's word-order swap, 2026-12-05). An
    occurrence is excused only when it is a refutation,
    and the excuse rule is era-split:
      PRE-ERA (interim): one of the pattern's recorded
      refutation markers (negated_by — "will tell you",
      "does not say") appears in the same sentence BEFORE
      the banned phrase. A marker after the phrase excuses
      nothing ('The truth is that 500 banks failed,
      despite what others will tell you' FAILS). E14's
      real refutation — 'Most tellings of this story will
      tell you that 500 banks failed.' — carries its
      marker before the phrase and still passes.
      POST-ERA (episode >= BANNED_RECORDS_FROM_EPISODE):
      markers never excuse. An occurrence is excused only
      by a per-occurrence refutation RECORD in the packet
      file ({id, sentence, refuting_sentence}) quoting
      the exact occurrence sentence and its refuting
      sentence — the excuse is a reviewed record, not a
      string heuristic. The record binds the occurrence
      IN THE SEALED NARRATION: it covers the occurrence
      only when the narration itself carries the quoted
      sentence with the quoted refutation as its very
      next sentence — the refutation is the narration's
      own next breath after the quote. A covered
      occurrence is excused in the scan sources that
      present THAT occurrence: the narration at its own
      sentence index, the cue that carries it, and the
      shots bound to that cue (ROUND 8, re-attack 3, I4:
      the ed38748 form recognised an occurrence by its
      tokens alone, so a word-for-word twin of the quote
      anywhere else — a later cue, a far card — inherited
      the excuse; coverage now binds the occurrence's
      POSITION, and an identical twin at any other
      position fails in every source). Within its own
      position a fragment of the occurrence is excused
      in the fragment forms the rendering produces: the
      sentence itself; a contiguous piece of it (a quote
      split across a card's lines, round 8 item 10); or
      a longer fragment whose covered run stands
      contiguously and whose every remaining token
      belongs to the covered sentence or its refutation
      (a joined source glues the pair's own words around
      the quote — E15_28's swapped join runs the reversed
      word fields straight into the statement text). A
      fragment carrying ANY other word — an affirming
      clause appended to the quote (round 8, N2) — is
      not the recorded occurrence and is not excused.
      Callers that supply no position map (cue_texts /
      shot_cues) get the narration-index excuse only:
      fragments then excuse nothing (fail closed). A
      record whose refutation does not actually follow
      the quote in the narration — absent, earlier, or
      separated from it — excuses nothing, in any source.
      When no narration text is supplied, the standalone
      discipline applies instead: the refuting sentence
      must appear in the same source as the occurrence.
    Any other hit is a violation. Banned claims that have
    no literal assertion form (E14's B8 — "any precise
    figure for the Europe shipments") cannot be scanned
    and stay with the fresh-eyes pass; the format records
    them as judgement-only in the packet file's notes, not
    as patterns."""
    record_mode = episode_num is not None and \
        episode_num >= BANNED_RECORDS_FROM_EPISODE
    refutations = refutations or []
    # Post-era coverage, computed ONCE against the sealed
    # narration (see the docstring): {pattern id: [the
    # covered occurrences]} for every record whose quoted
    # sentence stands in the narration with its quoted
    # refutation as the very next sentence. An occurrence
    # records its POSITION (round 8): the narration
    # sentence index, the cue the sentence map assigns
    # it, its own tokens and its refutation's tokens —
    # the excuse binds all four. Records are consumed in
    # order: two records quoting the same sentence cover
    # two successive occurrences, never the same one
    # twice. The record quotes sentences WITH their
    # terminal punctuation; the scan's sentences carry
    # none (the split consumed it) — strip it on the
    # record side before comparing. None when no
    # narration text was supplied: the per-source
    # discipline then applies.
    covered = None
    if record_mode and narration_text is not None:
        n_sents = _scan_sentences(narration_text)
        sent_cue = _cue_sentence_map(n_sents, cue_texts)
        covered = {}
        consumed = set()
        for r in refutations:
            s_norm = _scan_normalise(
                r["sentence"]).rstrip(".!?")
            r_norm = _scan_normalise(
                r["refuting_sentence"]).rstrip(".!?")
            if not s_norm or s_norm == r_norm:
                continue
            for i, s in enumerate(n_sents):
                if i in consumed:
                    continue
                if s == s_norm and i + 1 < len(n_sents) \
                        and n_sents[i + 1] == r_norm:
                    consumed.add(i)
                    covered.setdefault(r["id"], []).append({
                        "idx": i, "cue": sent_cue[i],
                        "tokens": _scan_tokens(s_norm),
                        "ref_tokens": _scan_tokens(r_norm)})
                    break
    for label, text in sources:
        src_kind, src_id = _source_identity(label,
                                            shot_cues)
        sentences = _scan_sentences(text)
        for sent_idx, ns in enumerate(sentences):
            # One report per claim per sentence: a claim's
            # patterns are wordings of ONE assertion (E14's
            # B3 carries three), and the word-order swap
            # makes them overlap by design — the same
            # occurrence reported under two wordings is
            # one violation, not two. An EXCUSED wording
            # never shields another wording of the claim:
            # only a reported id enters the set.
            reported = set()
            for p in patterns:
                hit = -1
                for pf in _scan_pattern_forms(p["match"]):
                    h = _scan_form_hit(ns, pf)
                    if h >= 0 and (hit < 0 or h < hit):
                        hit = h
                if hit < 0:
                    continue
                if record_mode:
                    if covered is not None:
                        # The narration-bound rule (round
                        # 8 form): the excuse binds the
                        # occurrence's POSITION — see
                        # _occurrence_excused. The token
                        # containment the ed38748 form
                        # used excused any identical twin
                        # anywhere (re-attack 3, I4).
                        ns_tokens = _scan_tokens(ns)
                        excused = any(
                            _occurrence_excused(
                                occ, src_kind, src_id,
                                sent_idx, ns_tokens,
                                shot_cues)
                            for occ in covered.get(
                                p["id"], []))
                    else:
                        # Standalone discipline (no
                        # narration supplied): the record
                        # quotes sentences WITH their
                        # terminal punctuation; the scan's
                        # sentences carry none (the split
                        # consumed it) — strip it on the
                        # record side before comparing.
                        excused = any(
                            r["id"] == p["id"]
                            and _scan_normalise(
                                r["sentence"]).rstrip(".!?")
                            == ns
                            and _scan_normalise(
                                r["refuting_sentence"]
                                ).rstrip(".!?") != ns
                            and _scan_normalise(
                                r["refuting_sentence"]
                                ).rstrip(".!?") in sentences
                            for r in refutations)
                else:
                    excused = any(
                        0 <= ns.find(_scan_normalise(g)) < hit
                        for g in p["negated_by"])
                if excused:
                    continue
                if p["id"] in reported:
                    continue
                reported.add(p["id"])
                v.add(f"{label}: banned claim {p['id']} "
                      f"reaches the screen: "
                      f"{p['match']!r} — the episode's Gate 1 "
                      f"banned list forbids this assertion "
                      f"(root-fix batch 2, item 2; round-3 "
                      f"fix 5)", check_id='validator.banned_claims_scan')
    return len(patterns)


#: The Creative Commons versions that EXIST (external
#: verification round, 2026-12-05): the round-3 grammar's
#: version token was ^\d+(\.\d+)?$ — ANY number — so
#: 'CC BY 9.9', 'CC BY-SA 9.9' and 'CC BY 999999' all
#: resolved to their families and a licence that does
#: not exist validated. The token is now pinned to the
#: real versions: 1.0, 2.0, 2.5, 3.0, 4.0.
_CC_VERSIONS = {"1.0", "2.0", "2.5", "3.0", "4.0"}

#: CC0 exists in exactly one version, 1.0: it is
#: admitted bare ('CC0') or as 'CC0 1.0' only.
_CC0_VERSIONS = {"1.0"}

#: The public-domain family's heads (round-3 P3): the
#: canonical identifier and the holding institutions' own
#: no-rights statements, as recorded verbatim in the real
#: pools (E11 carries 'No known restrictions' on 11
#: assets; the Library of Congress and Flickr Commons
#: publish those exact words for material they hold no
#: rights in — the PD family's documentary form).
_LICENSE_PD_HEADS = {"public domain", "pd",
                     "no known restrictions",
                     "no restrictions"}

#: Prose rights statements verified in the real pools
#: and allowed EXACTLY as written (round-3 P3): each was
#: read and classified when enumerated; a new prose
#: statement fails until a deliberate change enumerates
#: it the same way. The syndicate-book statement names a
#: pre-1900 printed book (a public-domain work) carried
#: as the channel's own scan — classified PD.
_LICENSE_ENUMERATED = {
    "syndicate book scan (morgan library arc 108), as "
    "carried in episode 11's pool": "PD",
    # E13's 1933 newspaper (verification round 2, item 1
    # extended): the string is NOT a rights clearance —
    # it records the owner's 2026-12-02 decision to use
    # the item as evidence inside the video only, never
    # as thumbnail or promotion, with the renewal-era
    # copyright undocumented. It is admitted EXACTLY as
    # written, under its own family, so the grammar
    # passes it for its actual reason and no loosening
    # of the general grammar follows from it.
    "1933 us newspaper via internet archive microfilm "
    "collection; renewal-era copyright not documented "
    "— owner decision 2026-12-02: evidence use inside "
    "the video only, never thumbnail/promotion":
        "owner-decision evidence use (enumerated)",
}

#: Words that turn a trailing parenthetical from
#: PROVENANCE into a RIGHTS or UNCERTAINTY statement
#: (verification round 2, item 1 extended): the strip
#: admitted 'CC BY 4.0 (NonCommercial)',
#: 'Public domain (probably)' and 'CC0 (pending
#: confirmation)' — the parenthetical changed the
#: licence's meaning and was never read. A parenthetical
#: carrying any of these refuses. Word-boundary matching
#: keeps real provenance clean: 'National Numismatic
#: Collection' carries no 'nc' token.
#:
#: WS6 (migration round, 2026-12-10) — the qualifier
#: vocabulary and its matching, made explicit because a
#: bypass presents as zero catches (red-team verdict 6,
#: attack 5): the parenthetical is matched after
#: separator normalisation ('_', '/' and '-' read as
#: spaces, so 'non_commercial', 'not-cleared' and
#: 'unverified_rights' cannot slip the word boundaries),
#: and the vocabulary covers the rights statements a
#: provenance note never carries — copyright, reserved,
#: restricted, proprietary, permission, editorial,
#: commercial in any form, derivatives, reuse, rights,
#: licence/license, 'only'. A parenthetical carrying
#: non-ASCII text refuses outright: real provenance in
#: every pool to hand is ASCII (institution, photographer,
#: year), and a homoglyph qualifier ('noncommerciаl'
#: with a Cyrillic а) is not provenance.
_LICENSE_PAREN_FORBIDDEN = _re.compile(
    r"\b(noncommercial|non commercial|nc|nd|"
    r"noderivatives|no derivatives|derivative|"
    r"derivatives|probably|pending|unverified|"
    r"uncertain|uncertainty|claim|claims|unknown|"
    r"unclear|not cleared|copyright|reserved|"
    r"restricted|restriction|restrictions|proprietary|"
    r"permission|editorial|commercial|reuse|rights|"
    r"licence|license|only|confidential|unconfirmed|"
    r"watermark|fair|resale|doubt|doubted|assumed|"
    r"believed|likely|presumably|supposed|alleged|"
    r"status|terms|conditions|agreement|embargo)\b")


_PROVENANCE_CONNECTORS = {
    "of", "the", "via", "by", "and", "object", "held",
    "coin", "photograph", "ca.", "for",
}
_PROVENANCE_CLAUSE_FORMS = tuple(_re.compile(pat) for pat in (
    # Recorded real-pool provenance clauses, exactly in
    # form (E15/E16): a new clause form fails until it
    # is enumerated here deliberately.
    r"^(early [a-z-]+ )?photograph(,| dated) ca\. "
    r"\d{4}s?, held by (the )?[A-Z].*$",
    r"^no restrictions stated on the source page$",
    r"^no known restrictions, per LOC rights advisory "
    r"for FSA/OWI photographs$",
    r"^CC0 stated on the object page$",
    r"^Unrestricted$",
))


def _provenance_clause_ok(clause):
    clause = clause.strip().strip(",")
    if not clause:
        return False
    if any(pat.match(clause)
           for pat in _PROVENANCE_CLAUSE_FORMS):
        return True
    # Proper-noun phrase: institution / person / holding
    # body, with lowercase connectors only. A lowercase
    # qualifier clause ("unconfirmed", "fair use",
    # "not for resale") is not provenance — the
    # denylist this replaces admitted 39/39 crafted
    # strings (seventh verdict D); the grammar is now
    # an allowlist, with the forbidden vocabulary as a
    # second layer over proper-noun form.
    norm = _re.sub(r"[_\-/]+", " ", clause.lower())
    if _LICENSE_PAREN_FORBIDDEN.search(
            " ".join(norm.split())):
        return False
    tokens = clause.replace(",", " ").split()
    if not tokens:
        return False
    for tok in tokens:
        if tok in _PROVENANCE_CONNECTORS or tok == "&":
            continue
        if _re.fullmatch(r"[A-Z][A-Za-z.'-]*", tok):
            continue
        if _re.fullmatch(r"[A-Z]{2,}", tok):
            continue
        if _re.fullmatch(r"\d{3,4}s?|\d+", tok):
            continue
        if _re.fullmatch(r"[A-Z]/[A-Z0-9.]+", tok):
            continue
        if _re.fullmatch(r"[A-Z]\.[A-Z]\.", tok):
            continue
        return False
    # At least one proper noun: connectors alone are
    # not provenance.
    return any(tok[:1].isupper() for tok in tokens)


def _license_paren_is_provenance(paren):
    """Whether a trailing parenthetical is provenance
    under the allowlist grammar above. Clauses split on
    ';' and em/en dashes (the real pools' separators);
    every clause must match a provenance form. Other
    non-ASCII text refuses (homoglyph qualifiers)."""
    stripped = paren.replace("\u2014", ";").replace(
        "\u2013", ";")
    if not stripped.isascii():
        return False
    clauses = [c for c in stripped.split(";")]
    return bool(clauses) and all(
        _provenance_clause_ok(c) for c in clauses)


def _license_family(lic):
    """The D4 family of a recorded license string, or
    None (round-3 fix 3 + P3: EXACT identifiers).

    The prefix matcher this replaces accepted any string
    STARTING with an allowed prefix — 'CC BY THIS IS NOT
    A LICENSE' passed as CC BY. The grammar now is: an
    optional ONE trailing parenthetical provenance note
    (the real pools record the holding institution that
    way — 'Public domain (Library of Congress)'), then
    exact token identity:
      PD heads: 'public domain', 'pd', 'no known
        restrictions', 'no restrictions';
      CC0: 'cc0' plus an optional strict version token;
      CC BY: 'cc by' plus an optional version;
      CC BY-SA: 'cc by sa' plus an optional version;
      the NC/ND token families return their own name so
        the allowlist refuses them by name;
      'generated in house' exact;
      and the enumerated prose statements of
      _LICENSE_ENUMERATED, matched on the full string.
    A version token, when present, must be a REAL
    Creative Commons version (1.0, 2.0, 2.5, 3.0, 4.0;
    CC0 only 1.0) — the external verification round
    (2026-12-05) showed the earlier any-number token
    admitted invented versions ('CC BY 9.9'). Anything
    else — extra words, a second parenthetical, a
    qualifier like 'claim, unverified' or 'NoDerivatives'
    spelled out — is not an identifier and fails.

    Semantics, stated once (WS6, 2026-12-10): the match
    is EXACT-token after NORMALISATION (NFKC, format
    characters stripped, case folded, whitespace
    collapsed, '-'/'_'/dash variants read as token
    separators in the head) and QUALIFIER-AWARE (the one
    trailing parenthetical must be provenance under
    _license_paren_is_provenance; a rights or
    uncertainty qualifier anywhere refuses). It is never
    a prefix or substring match: a string that merely
    CARRIES an allowlisted token ('CC BY 4.0 (all rights
    reserved)', 'CC BY THIS IS NOT A LICENSE') is not
    that licence. The enumerated prose statements match
    the full normalised string exactly and nothing else."""
    import unicodedata as _ud
    raw = _ud.normalize("NFKC", str(lic or ""))
    raw = "".join(c for c in raw
                  if _ud.category(c) != "Cf")
    cased = " ".join(raw.split())
    t = cased.lower()
    if not t:
        return None
    if t in _LICENSE_ENUMERATED:
        return _LICENSE_ENUMERATED[t]
    head = t
    if t.endswith(")") and " (" in t:
        paren = cased[cased.rindex(" (") + 2:-1]
        if not _license_paren_is_provenance(paren):
            return None  # the parenthetical is not
            # provenance under the allowlist grammar
            # (seventh verdict D: exact identifier +
            # provenance forms, never a denylist)
        head = t[:t.rindex(" (")]
        if "(" in head or ")" in head:
            return None  # a second provenance group is
            # not the recorded form
    tokens = head.replace("-", " ").replace("_", " ") \
        .replace("—", " ").replace("–", " ").split()
    norm = " ".join(tokens)
    if norm == "generated in house":
        return "generated in-house"
    if norm in _LICENSE_PD_HEADS:
        return "PD"
    if tokens and tokens[0] == "cc0":
        rest = tokens[1:]
        if not rest or (len(rest) == 1
                        and rest[0] in _CC0_VERSIONS):
            return "CC0"
        return None
    if tokens[:2] == ["cc", "by"]:
        rest = tokens[2:]
        if not rest or (len(rest) == 1
                        and rest[0] in _CC_VERSIONS):
            return "CC BY"
        if rest[:1] == ["sa"]:
            tail = rest[1:]
            if not tail or (len(tail) == 1
                            and tail[0] in _CC_VERSIONS):
                return "CC BY-SA"
            return None
        if rest[:1] in (["nc"], ["nd"]):
            return "CC BY-NC/ND"
        return None
    return None


_LICENSE_ALLOWLIST = {"PD", "CC0", "CC BY", "CC BY-SA",
                      "generated in-house",
                      "owner-decision evidence use "
                      "(enumerated)"}


#: The episode from which a pool must carry a license on
#: EVERY asset (root-fix batch 2, item 5). E14 is the first
#: episode produced wholly after the allowlist check
#: existed; its pool carries a license on all 74 assets
#: (verified). Earlier pools are sealed history — E8's
#: carries licenses on 4 of 61 assets — and the
#: closed-packet ruling reserves sealed packets to
#: hash-only verdicts, so completeness is era-keyed on the
#: shotlist's declared episode number, never retro-applied.
LICENSE_COMPLETENESS_FROM_EPISODE = 2  # era skip removed 2026-12-25
#: Exact licence identifier (was E18), original-page provenance
#: required (was E22), BarChart ban (was E13) — all from E2.
LICENCE_EXACT_FROM_EPISODE = 2
PROVENANCE_REQUIRED_FROM_EPISODE = 2
BARCHART_BAN_FROM_EPISODE = 2


def _episode_number(shotlist):
    """The declared episode number from the shotlist's
    episode slug ('e14-panic-1893' -> 14), or None when the
    shotlist declares no parseable episode identity (lab
    and fixture shotlists)."""
    ep = (shotlist or {}).get("episode")
    if not isinstance(ep, str):
        return None
    m = re.match(r"e(\d+)\b", ep.strip().lower())
    return int(m.group(1)) if m else None


def _shot_id_episode(shotlist):
    """The episode number the shot ids themselves declare:
    the single consistent E## prefix of the shotlist's
    E##_## shot ids, or None when the ids carry no
    consistent episode prefix (lab/fixture ids like T1)."""
    nums = set()
    for s in (shotlist or {}).get("shots") or []:
        sid = s.get("shot_id") if isinstance(s, dict) \
            else None
        if isinstance(sid, str):
            m = re.match(r"E(\d+)[_-]", sid)
            if m:
                nums.add(int(m.group(1)))
    return nums.pop() if len(nums) == 1 else None


def _packet_episode(shotlist_path):
    """Episode number from the packet path itself
    (.../e21-petrodollar/... or .../episode/e21/...), or
    None. Identity must not rest on shot ids / the episode
    field alone: renaming ids to lab shape must not disengage
    template bans on a real packet (fail closed)."""
    if not shotlist_path:
        return None
    parts = Path(shotlist_path).parts
    for i, part in enumerate(parts):
        m = re.match(r"e(\d+)(?:[-_]|$)", part.lower())
        if m and i > 0 and parts[i - 1] in ("task", "episode"):
            return int(m.group(1))
        if part == "episode" and i + 1 < len(parts):
            m = re.match(r"e(\d+)$", parts[i + 1].lower())
            if m:
                return int(m.group(1))
    return None


def _episode_number_checked(v, shotlist):
    """The ENGAGED episode number (round-3 fix 4 + P5):
    the declared number cross-checked against the shot-id
    prefixes. The episode field is free text — mangling
    'e14-panic-1893' to 'e14panic-1893', or deleting the
    field outright, silently disengaged every
    episode-scoped requirement (the ledger INCOMPLETE,
    licence completeness, the BarChart ban, the untitled-
    EndCard FAIL). Now the identity is fail-closed:
      - ids declare an episode and the field parses to a
        DIFFERENT number: a hard violation (the data
        contradicts itself — defective, not merely
        unchecked) and the requirements engage with the
        ids' number;
      - ids declare an episode and the field is absent
        or unparseable: INCOMPLETE (the identity cannot
        be established, so no episode-scoped verdict can
        be certified) and the requirements engage with
        the ids' number;
      - no episode-shaped ids: the declared number (or
        None) stands, as before — lab/fixture shotlists
        are untouched."""
    declared = _episode_number(shotlist)
    from_ids = _shot_id_episode(shotlist)
    if from_ids is None or declared == from_ids:
        return declared if declared is not None else from_ids
    if declared is None:
        v.add_incomplete(
            "episode identity (round-3 P5) cannot be "
            "established: the shot ids declare episode "
            f"{from_ids} but the shotlist's episode field "
            "is absent or unparseable — every "
            "episode-scoped requirement (claim ledger, "
            "licence completeness, template bans, banned "
            "scan) keys on that identity and cannot be "
            "certified without it", check_id='validator.episode_identity')
    else:
        v.add(
            "episode identity (round-3 fix 4): the "
            f"shotlist declares episode "
            f"{shotlist.get('episode')!r} (number "
            f"{declared}) but its shot ids consistently "
            f"declare episode {from_ids} — the identity "
            "contradicts itself; the episode-scoped "
            "requirements engage with the shot ids' "
            "number", check_id='validator.episode_identity')
    return from_ids


def check_license_allowlist(v, pool, shotlist=None,
                            episode_num=None):
    """ROOT-FIX BATCH 2, ITEM 5 — the D4 license allowlist.

    STAGE_RULES D4 limits episode imagery to licensed
    published content (PD, CC0, CC BY, CC BY-SA) and was an
    attestation: the pool recorded a license string per
    asset and nothing compared it to the allowlist, so a
    'CC BY-NC' asset — non-commercial, unusable on a
    monetised channel — passed every gate. Every pool
    asset's recorded license must now resolve to an
    allowlist family (the pre-existing 'generated in-house'
    special case rides along: channel-made mattes carry no
    third-party rights).

    Two halves, two scopes:
      - A PRESENT license outside the allowlist fails in
        every pool, whenever the data is judged — a
        recorded NC/ND string is a positive rights defect,
        not an era artefact.
      - A MISSING license (completeness) is enforced from
        episode 14 on (LICENSE_COMPLETENESS_FROM_EPISODE):
        E14's pool is complete (74/74), while sealed pools
        predate license discipline (E8: 4/61) and are never
        retro-failed — the era discipline every other
        machine rule in this system follows. Lab/fixture
        shotlists declare no episode number and are outside
        the completeness half for the same reason."""
    assets = (pool or {}).get("assets") or {}
    # The engaged episode number (round-3 fix 4): the
    # caller passes the identity cross-checked against
    # the shot ids; a direct caller falls back to the
    # declared number alone.
    ep_num = episode_num if episode_num is not None \
        else _episode_number(shotlist)
    completeness = ep_num is not None and \
        ep_num >= LICENSE_COMPLETENESS_FROM_EPISODE
    _missing_licence = 0
    for aid, entry in assets.items():
        lic = (entry or {}).get("license")
        if not str(lic or "").strip():
            _missing_licence += 1
            if completeness:
                v.add(f"pool asset {aid}: license is "
                      f"missing — from episode "
                      f"{LICENSE_COMPLETENESS_FROM_EPISODE} "
                      f"on, every pool asset must carry its "
                      f"D4 license (unproven rights may not "
                      f"reach the screen; root-fix batch 2, "
                      f"item 5)", check_id='validator.licence_allowlist')
            continue
        fam = _license_family(lic)
        if fam == "owner-decision evidence use " \
                "(enumerated)" and not (
                ep_num == 13
                and aid == "doc-postdispatch-19330405"
                and (entry or {}).get("file")
                == "doc-postdispatch-19330405.jpg"):
            # Seventh verdict D: the E13 exception is
            # keyed on (episode, asset, file) — the same
            # string on any other asset/episode is not
            # the owner's recorded decision. (The pool
            # entry carries no sha256; file identity is
            # the strongest key the record holds.)
            fam = None
        if ep_num is not None and ep_num >= LICENCE_EXACT_FROM_EPISODE \
                and "(" in str(lic):
            # From E18 the licence is an exact
            # identifier; provenance lives in its own
            # license_provenance field, never inside
            # the licence string.
            v.add(f"pool asset {aid}: license {lic!r} "
                  "carries a parenthetical — from "
                  "episode 2 the licence is an exact "
                  "identifier and provenance is recorded "
                  "in license_provenance",
                  check_id='validator.licence_allowlist')
            continue
        prov = (entry or {}).get("license_provenance")
        if prov is not None and not (
                isinstance(prov, str) and prov.strip()):
            v.add(f"pool asset {aid}: "
                  "license_provenance is present but "
                  "empty/malformed",
                  check_id='validator.licence_allowlist')
            continue
        # From Episode 22 provenance is REQUIRED (it was
        # optional here while the episode-state seal required
        # it — the weaker consumer let a licence with no
        # original-page locator through design time), and an
        # Arkivism locator never counts: discovery only, the
        # licence binds from the ORIGINAL source page.
        if ep_num is not None and ep_num >= PROVENANCE_REQUIRED_FROM_EPISODE \
                and fam != "generated in-house":
            if not (isinstance(prov, str) and prov.strip()):
                v.add(f"pool asset {aid}: license_provenance "
                      f"is missing — from episode 2 every "
                      f"licence binds from its original source "
                      f"page locator",
                      check_id='validator.licence_allowlist')
                continue
            if "arkivism" in prov.casefold():
                v.add(f"pool asset {aid}: license_provenance "
                      f"points at Arkivism — discovery only; "
                      f"bind the licence from the original "
                      f"source page",
                      check_id='validator.licence_allowlist')
                continue
        if fam is None or fam not in _LICENSE_ALLOWLIST:
            v.add(f"pool asset {aid}: license {lic!r} is "
                  f"not on the D4 allowlist (Public domain, "
                  f"CC0, CC BY, CC BY-SA, or the "
                  f"generated in-house special case) — "
                  f"unproven or non-commercial rights may "
                  f"not reach the screen (root-fix batch 2, "
                  f"item 5)", check_id='validator.licence_allowlist')
    if _missing_licence and ep_num is None and \
            not (pool or {}).get("synthetic"):
        # WS3: licence completeness keys on the episode
        # identity; with no identity it must not switch
        # off silently over a real pool — the run aborts
        # INCOMPLETE naming the missing identity.
        v.add_incomplete(
            "episode identity is missing: "
            f"{_missing_licence} pool asset(s) record no "
            "license and the shotlist declares no episode "
            "identity, so licence completeness cannot "
            "engage (WS3 honest producer)",
            check_id='validator.episode_identity')


def check_display_precision(v, shot):
    """A4: display precision + residual + unit rule for the
    totals family (MoneyFlow, ShareDonut, TimeBreakdown,
    WaterfallChart), on EVERY name, bound or not. The claim's
    precision wins; a nonzero residual is SHOWN as a declared
    residual element, never redistributed; units never mix."""
    sid = shot.get("shot_id")
    tpl = shot.get("template")
    base = (tpl or "").rstrip("2") \
        if tpl in SUCCESSOR_TEMPLATES else tpl
    if base not in _TOTALS_FAMILY:
        return
    prop = _chart_prop(shot)
    if prop is None:
        return
    # Rows, uniformly: ([(value, valueText), ...] components,
    # total value, total valueText). TimeBreakdown carries two
    # rows and its total texts are optional in the legacy shape.
    def pairs(dicts):
        return [(c.get("value"), c.get("valueText"))
                for c in dicts if isinstance(c, dict)]

    rows = []
    if base == "MoneyFlow":
        tgt = prop.get("target") or {}
        rows.append((pairs(prop.get("sources") or []),
                     tgt.get("value"), tgt.get("valueText")))
    elif base == "ShareDonut":
        tot = prop.get("total") or {}
        rows.append((pairs(prop.get("segments") or []),
                     tot.get("value"), tot.get("valueText")))
    elif base == "WaterfallChart":
        comps = ([prop.get("start")] if isinstance(
            prop.get("start"), dict) else []) \
            + list(prop.get("steps") or [])
        tot = prop.get("total") or {}
        rows.append((pairs(comps),
                     tot.get("value"), tot.get("valueText")))
    elif base == "TimeBreakdown":
        segs = [sg for sg in (prop.get("segments") or [])
                if isinstance(sg, dict)]
        for side in ("before", "after"):
            rows.append((
                [(sg.get(side), sg.get(f"{side}Text"))
                 for sg in segs],
                prop.get(f"{side}Total"),
                prop.get(f"{side}TotalText")))
    # (a) unit rule: every valueText in the chart (components,
    # totals, and TimeBreakdown's before/after texts) must
    # carry the same unit suffix.
    all_texts = []

    def collect(node):
        if isinstance(node, dict):
            for k, val in node.items():
                if k in ("valueText", "beforeText", "afterText") \
                        and isinstance(val, str):
                    all_texts.append(val)
                else:
                    collect(val)
        elif isinstance(node, list):
            for val in node:
                collect(val)

    collect(prop)
    units = set()
    for t in all_texts:
        parsed = _parse_value_text(t)
        if parsed is not None:
            units.add(parsed[1])
    if len(units) > 1:
        v.add(f"{sid}: LABFIX-A4 mixed-units: {tpl} valueTexts "
              f"mix unit suffixes {sorted(units)} — a chart "
              f"renders at one common precision or splits into "
              f"two shots; it never mixes units (fix-design v2, "
              f"A4/ND-29)", check_id='validator.display_precision')
    for comp_pairs, total_value, total_text in rows:
        if not isinstance(total_text, str):
            continue  # (b) skipped silently: no precision
            # authority exists yet; (a) already applied.
        parsed_total = _parse_value_text(total_text)
        if parsed_total is None:
            continue
        total_core, _unit, prec = parsed_total
        # Display cores in DIFFERENT units are not summable:
        # the mixed-units violation above already names that
        # defect, and a residual computed across units would
        # be a second, meaningless number.
        row_units = {_unit}
        for _cv, _ct in comp_pairs:
            _pc = _parse_value_text(_ct)
            if _pc is not None:
                row_units.add(_pc[1])
        if len(row_units) > 1:
            continue
        shown = 0.0
        ok = True
        for cval, ctxt in comp_pairs:
            if isinstance(ctxt, str):
                pc = _parse_value_text(ctxt)
                if pc is not None and pc[2] > prec:
                    v.add(f"{sid}: LABFIX-A4 component-precision: "
                          f"component valueText {ctxt!r} shows "
                          f"{pc[2]} decimals, finer than the "
                          f"total's claim precision of {prec} "
                          f"decimals ({total_text!r}) — "
                          f"components are shown at the claim's "
                          f"precision (fix-design v2, A4)", check_id='validator.display_precision')
            core = _display_core(cval, ctxt)
            if core is None:
                ok = False
                break
            shown += round(core, prec)
        if not ok:
            continue
        residual = round(total_core - shown, prec)
        if residual != 0:
            decl = prop.get("residual")
            decl_core = None
            if isinstance(decl, dict):
                pd = _parse_value_text(decl.get("valueText"))
                if pd is not None:
                    decl_core = round(pd[0], prec)
            if decl_core != residual:
                v.add(f"{sid}: LABFIX-A4 residual-unshown: "
                      f"displayed components sum to "
                      f"{round(shown, prec)} at the claim "
                      f"precision of {prec} decimals but the "
                      f"displayed total is {total_core} — the "
                      f"residual {residual} must be SHOWN as a "
                      f"declared residual element "
                      f"({{'valueText': ...}} on the chart/flow "
                      f"prop), never redistributed into "
                      f"components (fix-design v2, A4)", check_id='validator.display_precision')


def check_mandatory_by_condition(v, shot, cues):
    """A10 mandatory-by-condition (successor names only) + the
    S6 gate (every chart name)."""
    sid = shot.get("shot_id")
    tpl = shot.get("template")
    prop = _chart_prop(shot)
    if tpl == "UnitGrid2" and prop is not None:
        bound_cues = {e.get("cue") for _, e in
                      _bound_elements(prop)
                      if isinstance(e.get("cue"), str)}
        states = prop.get("states")
        if len(bound_cues) >= 2 and not (
                isinstance(states, list) and len(states) >= 2):
            v.add(f"{sid}: LABFIX-A10 unitgrid-states: the "
                  f"shot's bound elements span "
                  f"{len(bound_cues)} cues (a second highlight "
                  f"beat is narrated) but the chart prop carries "
                  f"no 'states' list with >= 2 entries — the "
                  f"second state is mandatory when the narration "
                  f"carries the beat (fix-design v2, A10/M13)", check_id='validator.mandatory_by_condition')
    if tpl == "ShareDonut2" and prop is not None:
        segs = [sg for sg in (prop.get("segments") or [])
                if isinstance(sg, dict)
                and isinstance(sg.get("value"), (int, float))]
        vals = [float(sg["value"]) for sg in segs]
        proper_sums = set()
        n = len(vals)
        for mask in range(1, (1 << n) - 1):
            if bin(mask).count("1") < 2:
                continue  # a single segment is not a group
            proper_sums.add(round(sum(
                vals[i] for i in range(n) if mask & (1 << i)), 9))
        if proper_sums and "callout" not in prop:
            bound_cues = []
            for _, e in _bound_elements(prop):
                if isinstance(e.get("cue"), str) \
                        and e["cue"] not in bound_cues:
                    bound_cues.append(e["cue"])
            hit = None
            for cue_id in bound_cues:
                cue = cues.get(cue_id) or {}
                for av in _anchor_numbers(cue.get("text") or ""):
                    for e in (0, 3, 6, 9, -3, -6, -9):
                        if round(av / (10 ** e), 9) in proper_sums:
                            hit = (cue_id, av)
                            break
                    if hit:
                        break
                if hit:
                    break
            if hit:
                v.add(f"{sid}: LABFIX-A10 donut-callout: cue "
                      f"{hit[0]} names {hit[1]}, a sum of a "
                      f"proper subset of the donut's segments — "
                      f"the punchline figure is narrated but the "
                      f"chart prop carries no 'callout' to "
                      f"display it (fix-design v2, A10/M10)", check_id='validator.mandatory_by_condition')


def check_s6_gate(v, shot, pool, synthetic=False):
    """S6 gate (A10): a chart/NumberCard shot whose
    backing's pool record shows numeric content in its
    text block is refused. The shotlist's own
    plate_treatment 'covers_data_area' declaration is
    NOT evidence and does not exit the gate (red-team
    landed 1). Absence is never a pass (round 3 #17):
    a backing with no text_block, or an incomplete
    numeric declaration, is INCOMPLETE on this core
    check — the caller pre-marks it ran, so returning
    clean read PASS unmeasured. Measured evidence
    passes only on source-bound verified measurement:
    the measurer's tool id + source_sha256 + line_boxes
    inventory (empty, or beside OCR text with no
    digits). A bare numeric=False / empty text / any
    other tool name is a self-declaration, not
    evidence (CodeRabbit 6434664890).
    Synthetic lab shape (edge-grid fixtures) is exempt
    from the unmeasured INCOMPLETE only — measured
    numeric content still FAILs there."""
    sid = shot.get("shot_id")
    tpl = shot.get("template")
    if tpl not in CHART_TEMPLATES \
            and tpl not in SUCCESSOR_TEMPLATES \
            and tpl not in NUMBERCARD_TEMPLATES:
        return
    asset_id = shot.get("asset_id")
    if not asset_id:
        return  # asset-free: no backing plate exists
    entry = ((pool or {}).get("assets") or {}).get(
        asset_id)
    tb = entry.get("text_block") \
        if isinstance(entry, dict) else None
    if not isinstance(tb, dict):
        if synthetic:
            return
        v.add_incomplete(
            f"{sid}: LABFIX-S6 plate-over-numeric "
            f"unmeasured: backing {asset_id} has no "
            f"pool text_block record, so numeric "
            f"content under the plate is unproven — "
            f"measure the backing at pool stage "
            f"(fix-design v2, A10/S6)",
            check_id='validator.s6_plate_over_numeric')
        return
    texts = [tb[k] for k in
             ("text", "content", "ocr_text",
              "transcript")
             if isinstance(tb.get(k), str)]
    numeric = tb.get("numeric") is True or any(
        _re.search(r"\d", t) for t in texts)
    if numeric:
        v.add(f"{sid}: LABFIX-S6 plate-over-numeric: backing "
              f"{asset_id}'s pool record shows numeric content in "
              f"its text block, under the chart plate's data area — "
              f"choose another backing (a plate_treatment "
              f"declaration in the shotlist is not evidence of "
              f"coverage) (fix-design v2, A10/S6)", check_id='validator.s6_plate_over_numeric')
        return
    # CodeRabbit 6434664890: only source-bound verified
    # measurement clears S6 — the measurer's own tool id,
    # the source hash it measured, and its line inventory
    # (empty = no text lines; non-empty needs OCR text
    # with no digits, judged above). Bare declarations
    # ({numeric: False, text: ""}, {tool: "anything"})
    # are self-attestation: INCOMPLETE.
    _src = tb.get("source_sha256")
    _entry_sha = entry.get("sha256") or entry.get(
        "source_sha256")
    _bound = (
        isinstance(tb.get("tool"), str)
        and tb["tool"].startswith("measure_text_block/")
        and isinstance(_src, str)
        and re.fullmatch(r"[0-9a-f]{64}", _src)
        and isinstance(tb.get("line_boxes"), list)
        and _entry_sha is not None and _entry_sha == _src)
    measured = bool(_bound and (
        tb.get("line_boxes") == []
        or (texts and any(t.strip() for t in texts))))
    if measured or synthetic:
        return
    v.add_incomplete(
        f"{sid}: LABFIX-S6 plate-over-numeric "
        f"unmeasured: backing {asset_id}'s text_block "
        f"carries no measured numeric evidence "
        f"(no OCR text, no numeric=False beside "
        f"measured text, no empty measurer line "
        f"inventory) — a bare declaration is not "
        f"evidence (fix-design v2, A10/S6)",
        check_id='validator.s6_plate_over_numeric')

def derivation_tuple():
    """A7: the derivation tuple bound into the preflight
    receipt by still_preflight — both resolutions, the
    font-metrics hash, and the layout (kit) version."""
    src_dir = Path(__file__).resolve().parent.parent / "src"
    fm = src_dir / "font-metrics.json"
    digest = None
    if fm.exists():
        digest = _hashlib.sha256(fm.read_bytes()).hexdigest()
    version = None
    try:
        repo = Path(__file__).resolve().parent.parent.parent.parent
        r = _subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            version = r.stdout.strip() or None
    except Exception:
        version = None
    return {"resolutions": [[1920, 1080], [960, 540]],
            "font_metrics_sha256": digest,
            "layout_version": version}


LABFIX_DERIVATION_TUPLE = None


def check_dual_resolution(v, shotlist_path, shots):
    """A7: for every caption-scaffold chart shot (UnitGrid /
    AreaCompare) carrying caption or title text, run the
    layout's own manifest build for THAT SHOT at BOTH
    resolutions. A text field is legal only if it fits at
    both. Per-shot builds keep the verdict scoped to the
    shots A7 governs: a failure in an unrelated shot never
    surfaces as a caption violation, and the failing shot is
    always named. Missing node / missing script is an
    INCOMPLETE, never a pass."""
    global LABFIX_DERIVATION_TUPLE
    targets = []
    for s in shots:
        if s.get("template") not in CAPTION_SCAFFOLD_TEMPLATES:
            continue
        props = s.get("props") or {}
        texts = []
        for key in ("caption", "title"):
            node_ = props.get(key)
            if isinstance(node_, dict) \
                    and isinstance(node_.get("text"), str) \
                    and node_["text"].strip():
                texts.append(node_["text"])
        if texts:
            targets.append(s)
    if not targets:
        return
    LABFIX_DERIVATION_TUPLE = derivation_tuple()
    node_bin = _shutil.which("node")
    script = Path(__file__).resolve().parent / "build_manifest.mjs"
    if not node_bin or not script.exists():
        v.add_incomplete(
            "LABFIX-A7 dual-resolution envelope did not run: "
            f"node={'found' if node_bin else 'MISSING'}, "
            f"build_manifest.mjs="
            f"{'found' if script.exists() else 'MISSING'} — a "
            f"caption-carrying chart shot cannot be cleared "
            f"without the layout's own fit at both resolutions "
            f"(fix-design v2, A7)", check_id='validator.dual_resolution')
        return
    try:
        doc = json.loads(Path(shotlist_path).read_text())
    except Exception as exc:
        v.add_incomplete(
            f"LABFIX-A7 dual-resolution envelope did not run: "
            f"the shotlist could not be re-read for per-shot "
            f"builds ({type(exc).__name__}: {exc}) "
            f"(fix-design v2, A7)", check_id='validator.dual_resolution')
        return
    for s in targets:
        sid = s.get("shot_id")
        one = dict(doc)
        one["shots"] = [s]
        for (w, h) in ((1920, 1080), (960, 540)):
            try:
                with _tempfile.TemporaryDirectory() as td:
                    one_path = str(Path(td) / "shot.json")
                    Path(one_path).write_text(json.dumps(one))
                    out_path = str(Path(td) / "manifest.json")
                    r = _subprocess.run(
                        [node_bin, str(script), one_path,
                         out_path, str(w), str(h), "30"],
                        capture_output=True, text=True, timeout=300)
            except Exception as exc:
                v.add_incomplete(
                    f"LABFIX-A7 dual-resolution envelope did "
                    f"not run for {sid} at {w}x{h}: "
                    f"{type(exc).__name__}: {exc} "
                    f"(fix-design v2, A7)", check_id='validator.dual_resolution')
                continue
            if r.returncode == 0:
                continue
            output = ((r.stdout or "") + (r.stderr or "")).strip()
            first = output.splitlines()[0] if output else "manifest failed"
            v.add(f"{sid}: LABFIX-A7 dual-resolution: the "
                  f"layout's own fit rejects this "
                  f"caption-scaffold shot at {w}x{h} — a "
                  f"caption-path text field must fit at BOTH "
                  f"1920x1080 and 960x540 ({first}) "
                  f"(fix-design v2, A7)", check_id='validator.dual_resolution')


# ------------------------------------------------------------------
# v2.7 Group A3 — build-time text fidelity gate (owner directive
# 2026-11-25: spelling/grammar/text-fidelity errors are caught at
# SHOTLIST BUILD, on data, before a single frame renders — E9's
# were caught after renders). Every statement (words/groups mode)
# and every QuoteCard quote is aligned token-by-token against the
# shot's LOCKED cue texts. Word order and spelling come from the
# word-sync norm/expansion machinery (shared with the audit);
# CASE and PUNCTUATION are compared on the surface, because the
# case-insensitive subsequence audit is exactly the hole E9's
# drifts escaped through (E9_23's lowercase book title on a
# QuoteCard; E9_31b's ASR title-cased job description; the
# dangling commas on E9_07/E9_31b's final tokens). Designed
# re-punctuation (a narration colon rendered as a full stop) is
# ADJUDICATED DATA, never a silent exception class: each surface
# difference must be covered by an adjudication entry naming the
# token index and both surface forms — in the shot's
# the --fidelity-adjudications
# file (the route back-tests use against sealed data).
# ------------------------------------------------------------------

_EDGE_MARKS = "\"'“”‘’()[]"
_SENTENCE_MARKS = ".;:!?"


def _surface_core(tok: str) -> str:
    """The token's letter core: edge marks and terminal
    punctuation removed, typographic apostrophes folded."""
    t = tok.strip(_EDGE_MARKS).replace("’", "'")
    while t and t[-1] in ".,;:!?":
        t = t[:-1]
    return t.rstrip(_EDGE_MARKS)


def _tail_marks(tok: str) -> str:
    t = tok.rstrip(_EDGE_MARKS)
    out = []
    while t and t[-1] in ".,;:!?":
        out.append(t[-1])
        t = t[:-1]
    return "".join(reversed(out))


_NUMWORDS = set().union(*(_wsa.num_words(n) for n in range(1000))) | {
    "hundred", "thousand", "million", "billion"}
_CURRENCY_UNITS = ("dollars", "pounds", "euros", "cents")

# v2.9 (item 3): sentence bounds + negations for the quote
# negation-coverage check in check_text_fidelity.
_SENT_END = _re.compile(r"[.!?…]['\"”’)\]]*$")
_NEGATIONS = {"not", "no", "never", "none", "cannot", "nor",
              "neither", "nothing", "nowhere", "nobody"}

# v2.12 (X7-A3 narrowing, DECISIONS 2026-12-02 verification
# round): a negation reverses a quotation only when it
# GOVERNS the quoted span. The v2.9 rule flagged any negation
# in the locked sentence outside the run — clause-blind, as
# the E10 adjudication proved: in "…because of
# 'administrative problems,' it could not meet the call…"
# the "not" belongs to the main clause while the quote sits
# in a subordinate reason phrase the comma closes. The
# narrowing operationalises governance as clause locality:
# the sentence is split into clause segments (a segment ends
# after a token carrying , ; or : punctuation, or at a
# standalone dash token), and only a negation inside one of
# the segments the run itself touches can be dropped by the
# run. One implementation, two callers: check_text_fidelity
# below and episode_state's X7 quote-plan check, which
# imports this module.
_CLAUSE_END = _re.compile(r"[,;:]['\"”’)\]]*$")
_DASH_TOKENS = {"—", "–", "--"}


def _clause_of(toks, ss, se):
    """Clause-segment id per token index in [ss, se)."""
    seg = {}
    cur = 0
    for t in range(ss, se):
        seg[t] = cur
        tok = toks[t].strip(_EDGE_MARKS)
        if tok in _DASH_TOKENS or _CLAUSE_END.search(tok):
            cur += 1
    return seg


def _dropped_negation(toks, j0, span):
    """The first negation token of the locked sentence that
    the run [j0, j0+span) drops AND that governs the run
    (same clause segment as some run token) — or None. The
    run is expanded to its sentence bounds exactly as the
    pre-narrowing check did."""
    ss = j0
    while ss > 0 and not _SENT_END.search(toks[ss - 1]):
        ss -= 1
    se = j0 + span
    while se < len(toks) and not _SENT_END.search(toks[se - 1]):
        se += 1
    seg = _clause_of(toks, ss, se)
    span_segs = {seg[t] for t in range(j0, j0 + span)}
    for t in range(ss, se):
        if j0 <= t < j0 + span or seg[t] not in span_segs:
            continue
        core = toks[t].strip(_EDGE_MARKS) \
            .rstrip(".,;:!?").lower()
        if core in _NEGATIONS or core.endswith("n't"):
            return toks[t]
    return None


def _strip_num_and(forms):
    """Drop 'and' where it sits between number words — the
    narration writes 'seven hundred and thirty' where the
    digit expansion says 'seven hundred thirty'."""
    out = []
    for i, f in enumerate(forms):
        if f == "and" and out and out[-1] in _NUMWORDS \
                and i + 1 < len(forms) and forms[i + 1] in _NUMWORDS:
            continue
        out.append(f)
    return out


def _variants(tok: str):
    """All spoken-form variants of a token: the audit's own
    expansions, the hyphen-split expansion ('forty-four' ->
    [forty, four]), and the money reading of a currency
    decimal ('$42.22' -> 'forty two dollars and twenty two
    cents', the form the narration actually speaks). An
    ordinal reading belongs only to an ordinal-marked token:
    '13th' expands to 'thirteenth' inside the audit's own
    expand_atom, while a bare digit takes cardinal readings
    only."""
    out = list(_wsa.expand_variants(tok))
    core = tok.strip(_EDGE_MARKS).rstrip(".,;:!?")
    if "-" in core:
        parts = core.split("-")
        cat = [f for p in parts for f in _wsa.expand_variants(p)[0]]
        if cat not in out:
            out.append(cat)
    # v2.9 residual (post-round-2, coordinator battery re-run):
    # NO ordinal variant for a bare digit. Round 2 (harvest-7
    # audit-5 A-F1) made the ordinal form ONE spoken phrase
    # instead of one-word fragments, but a bare digit still
    # aligned with the ordinal word — locked "the 13 banks"
    # passed shown "the thirteenth banks". Cardinal and
    # ordinal are different values (scope item 2: numbers
    # compare by value), so the equivalence holds only where
    # the token itself is ordinal-marked ('13th' <->
    # 'thirteenth', via expand_atom) or both sides carry the
    # same ordinal word.
    m = _re.match(r"^([$£€])(\d+)\.(\d{2})$", core)
    if m:
        unit = {"$": "dollars", "£": "pounds", "€": "euros"}[m.group(1)]
        money = (_wsa.num_words(int(m.group(2))) + [unit, "and"]
                 + _wsa.num_words(int(m.group(3))) + ["cents"])
        if money not in out:
            out.append(money)
    return out


def _canon(tok: str):
    """The canonical spoken form of a token for concatenation:
    the hyphen-split expansion when hyphenated ('forty-two' ->
    [forty, two]), else the audit's first variant."""
    core = tok.strip(_EDGE_MARKS).rstrip(".,;:!?")
    if "-" in core:
        return [f for p in core.split("-")
                for f in _wsa.expand_variants(p)[0]]
    return _wsa.expand_variants(tok)[0]


def _align_tokens(shown_toks, locked_toks):
    """Align two token lists by spoken-form equality, using
    word_sync_audit's variant expansion (digits ↔ number words,
    ordinals, abbreviations, hyphenated numbers). A shown token
    may correspond to several locked tokens and vice versa when
    a number is rendered in the other form ('$42.22' ↔ 'forty-
    two dollars and twenty-two cents'). Returns a list of
    groups (shown_indices, locked_indices), or None."""
    s_var = [_variants(t) for t in shown_toks]
    l_var = [_variants(t) for t in locked_toks]
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def rec(i, j):
        if i == len(shown_toks) and j == len(locked_toks):
            return ()
        if i < len(shown_toks) and j < len(locked_toks):
            for sv in s_var[i]:
                for lv in l_var[j]:
                    if sv == lv:
                        r = rec(i + 1, j + 1)
                        if r is not None:
                            return (((i,), (j,)),) + r
            for k in range(2, 7):
                if j + k <= len(locked_toks):
                    cat = [f for t in locked_toks[j:j + k]
                           for f in _canon(t)]
                    # Numeric concatenations compare with the
                    # numeric 'and' stripped, and a currency
                    # amount may absorb a following unit word
                    # ('$35' ↔ 'thirty-five dollars').
                    cats = {tuple(cat), tuple(_strip_num_and(cat))}
                    if cat and cat[-1] in _CURRENCY_UNITS:
                        cats.add(tuple(cat[:-1]))
                    if any(tuple(sv) in cats
                           or tuple(_strip_num_and(sv)) in cats
                           for sv in s_var[i]):
                        r = rec(i + 1, j + k)
                        if r is not None:
                            return (((i,), tuple(range(j, j + k))),) + r
                if i + k <= len(shown_toks):
                    cat = [f for t in shown_toks[i:i + k]
                           for f in _canon(t)]
                    cats = {tuple(cat), tuple(_strip_num_and(cat))}
                    if cat and cat[-1] in _CURRENCY_UNITS:
                        cats.add(tuple(cat[:-1]))
                    if any(tuple(lv) in cats
                           or tuple(_strip_num_and(lv)) in cats
                           for lv in l_var[j]):
                        r = rec(i + k, j + 1)
                        if r is not None:
                            return ((tuple(range(i, i + k)), (j,)),) + r
        return None

    return rec(0, 0)


def _align_passage(shown_toks, locked_toks):
    """Align the shown tokens against a CONTIGUOUS run of the
    locked tokens (a statement may render part of a cue — split
    shots — and a quote is a passage by definition). Returns
    (locked_offset, groups) or None."""
    for j0 in range(len(locked_toks)):
        for k in range(max(1, len(shown_toks) - 2),
                       len(shown_toks) + 7):
            groups = _align_tokens(shown_toks, locked_toks[j0:j0 + k])
            if groups is not None:
                return j0, groups
    return None


def _punct_diff(st: str, lt: str, final: bool):
    """Whether two aligned tokens' punctuation differs, under
    the format's display rules: mid-text commas are display
    style (sealed episodes drop them pervasively) and are not
    compared; sentence marks (. ; : ! ?) are compared by class;
    at the final token only the dangling-continuation class
    fails (a comma/semicolon/colon where the locked text ends
    the sentence, or a sentence ender where the locked text
    continues) — the E9_07/E9_31b dangling-comma defect."""
    sm, lm = _tail_marks(st), _tail_marks(lt)
    if final:
        s_cont = sm[-1:] in (",", ";", ":")
        l_cont = lm[-1:] in (",", ";", ":")
        s_end = sm[-1:] in (".", "?", "!")
        l_end = lm[-1:] in (".", "?", "!")
        return (s_cont and l_end) or (s_end and l_cont)
    return sm.replace(",", "") != lm.replace(",", "")


def _surface_diffs(shown_toks, locked_toks, groups):
    """Surface (case/punctuation) differences across an
    alignment. 1:1 groups get the full check; the last tokens
    of a multi-token group get the punctuation check. Yields
    (shown_index, shown_tok, locked_tok, kind). A pure
    capitalization difference on the token right after an
    adjudicated-style punctuation difference is reported as
    kind 'case-after-repunctuation' so the caller can excuse
    it with the same adjudication (the knock-on capitalization
    of a designed full stop)."""
    last_i = len(shown_toks) - 1
    prev_punct = False
    for s_idx, l_idx in groups:
        if len(s_idx) == 1 and len(l_idx) == 1:
            i, j = s_idx[0], l_idx[0]
            st, lt = shown_toks[i], locked_toks[j]
            pd = _punct_diff(st, lt, i == last_i)
            if _wsa.norm(st) == _wsa.norm(lt) \
                    and _surface_core(st) != _surface_core(lt):
                kind = "case/spelling"
                if prev_punct and \
                        _surface_core(st).lower() == \
                        _surface_core(lt).lower():
                    kind = "case-after-repunctuation"
                yield i, st, lt, kind
            elif pd:
                yield i, st, lt, "punctuation"
            prev_punct = pd
        else:
            i, j = s_idx[-1], l_idx[-1]
            st, lt = shown_toks[i], locked_toks[j]
            if _wsa.norm(st) == _wsa.norm(lt) \
                    and _punct_diff(st, lt, i == last_i):
                yield i, st, lt, "punctuation"
            prev_punct = False


def _adjudicated(adj, index, shown_tok, locked_tok):
    return any(a.get("index") == index
               and a.get("shown") == shown_tok
               and a.get("locked") == locked_tok for a in adj)


def check_text_fidelity(v: Violations, shots, cues, extra_adj):
    """A3: statement/quote text vs the locked narration."""
    stats = {"statements": 0, "quotes": 0, "adjudicated": 0}
    for s in shots:
        nar = s.get("narration") or {}
        cue_ids = nar.get("cue_ids") or \
            ([nar["cue_id"]] if nar.get("cue_id") else [])
        if not cue_ids or any(c not in cues for c in cue_ids):
            continue  # coverage check owns unknown cues
        # The locked scope is every cue the shot's SPAN touches:
        # a split-cue shot legitimately renders the tail of the
        # previous cue (E9_15 opens with the previous sentence's
        # last words), which its own cue list does not name.
        span_ids = [cid for cid, c in cues.items()
                    if c["span_start"] < s["end"] + 0.05
                    and c["span_end"] > s["start"] - 0.05]
        scope_ids = span_ids or cue_ids
        props = s.get("props") or {}
        st = props.get("statement") or {}
        q = props.get("quote") or {}
        # Owner 2026-12-15: a short key-claim headline
        # (<=12 words) is not a transcript and is exempt
        # from verbatim fidelity; longer statement text
        # remains bound to the locked narration.
        has_stmt = s.get("template") == "KineticStatement" \
            and isinstance(st.get("text"), str) and bool(st["text"]) \
            and len(st["text"].split()) > 12
        has_quote = s.get("template") == "QuoteCard" \
            and isinstance(q.get("text"), str) and bool(q["text"])
        if not (has_stmt or has_quote):
            continue  # nothing rendered from the narration here
        sid = s["shot_id"]
        # v2.9 (harvest-7 audits #3 #6 / #5 A-F5): a span cue
        # without "text" used to disable this check silently
        # (zero statements counted, no violation). In a cues
        # file that carries text, a span cue stripped of its
        # text is a fail-closed violation — the check must
        # never be disarmable by deleting data. A wholly
        # textless cues file (synthetic fixtures) has nothing
        # to check against anywhere and keeps the old
        # convention — coverage owns its spans.
        missing = [c for c in scope_ids if "text" not in cues[c]]
        if missing:
            if any("text" in c for c in cues.values()):
                v.add(f"{sid}: text fidelity — cue(s) {missing} in "
                      f"this shot's span carry no 'text', so the "
                      f"on-screen text cannot be checked against "
                      f"the locked narration; removing a cue's text "
                      f"must never silently disable the check "
                      f"(v2.9, harvest-7 A-F5)", check_id='validator.text_fidelity')
            continue
        locked_text = " ".join(cues[c]["text"] for c in scope_ids)
        locked_toks = locked_text.split()
        # WS3 (K6, 2026-12-10): props.fidelity_adjudications
        # inside the shotlist is a self-waiver and no longer
        # excuses a difference; only the external
        # adjudications file (extra_adj) adjudicates.
        adj = list(extra_adj.get(s["shot_id"]) or [])
        # Anchor data (v2.9, item 3): where the shot's OWN
        # cues sit inside the joined scope, in token indices,
        # and the fraction of them the shot's time window
        # covers. _align_passage alone accepts a run ANYWHERE
        # in the scope (audit-2 F1: a chiastic cue lets a
        # statement show the opposite clause).
        ordered = sorted(scope_ids,
                         key=lambda c: (cues[c]["span_start"], c))
        own_start_idx, own_len, _run = 0, 0, 0
        _seen_own = False
        for c in ordered:
            n = len(cues[c]["text"].split())
            if c in cue_ids:
                if not _seen_own:
                    own_start_idx, _seen_own = _run, True
                own_len += n
            _run += n
        own_t0 = min(cues[c]["span_start"] for c in cue_ids)
        own_t1 = max(cues[c]["span_end"] for c in cue_ids)

        def anchor_check(j0, run_len, label):
            if not own_len or own_t1 <= own_t0:
                return
            fs = min(1.0, max(0.0, (s["start"] - own_t0)
                              / (own_t1 - own_t0)))
            fe = min(1.0, max(0.0, (s["end"] - own_t0)
                              / (own_t1 - own_t0)))
            exp0 = own_start_idx + fs * own_len
            exp1 = own_start_idx + fe * own_len
            slack = max(2, round(0.25 * own_len))
            if j0 < exp0 - 1 - slack \
                    or j0 + run_len > exp1 + 1 + slack:
                v.add(f"{sid}: text fidelity — the {label} "
                      f"aligns at locked words {j0}.."
                      f"{j0 + run_len}, but the shot's own cue "
                      f"occupies words {own_start_idx}.."
                      f"{own_start_idx + own_len} of the scope "
                      f"and the shot's window covers about "
                      f"words {exp0:.0f}..{exp1:.0f} of it; "
                      f"the text belongs to another part of "
                      f"the narration (the chiastic-reversal "
                      f"shape; v2.9, harvest-7 audit-2 F1)", check_id='validator.text_fidelity')

        def negation_check(j0, span, label):
            # A quote must not drop a negation that governs
            # it (v2.9, item 3; narrowed v2.12, X7-A3 — see
            # _dropped_negation). (The E8_59 attack shape:
            # the locked sentence "not one American bank
            # failed." shown as "one American bank failed.")
            bad = _dropped_negation(locked_toks, j0, span)
            if bad is not None:
                v.add(f"{sid}: text fidelity — the {label} "
                      f"drops the negation "
                      f"{bad!r} of its locked "
                      f"sentence; a quotation may not "
                      f"reverse the sentence's meaning "
                      f"(v2.9, harvest-7 audit-2 F1 class)", check_id='validator.text_fidelity')

        def report_diffs(shown_toks, sub_l, groups, label):
            excused_at = set()
            for i, stok, ltok, kind in _surface_diffs(
                    shown_toks, sub_l, groups):
                if _adjudicated(adj, i, stok, ltok):
                    stats["adjudicated"] += 1
                    excused_at.add(i)
                elif kind == "case-after-repunctuation" \
                        and (i - 1) in excused_at:
                    stats["adjudicated"] += 1
                    excused_at.add(i)
                else:
                    v.add(f"{sid}: text fidelity — {label} token "
                          f"{i} {stok!r} differs from the locked "
                          f"narration {ltok!r} ({kind}); fix the "
                          f"text or record it in the external fidelity "
                          f"adjudication (v2.7 A3)", check_id='validator.text_fidelity')

        # v2.9 (audit-4 F10): divergence messages quote the
        # shot's OWN cue, not the joined scope's first cue —
        # the old message pointed the reader at words the
        # shot never claimed.
        own_toks = " ".join(cues[c]["text"] for c in cue_ids).split()
        if has_stmt:
            stats["statements"] += 1
            shown_toks = st["text"].split()
            found = _align_passage(shown_toks, locked_toks)
            if found is None:
                v.add(f"{sid}: text fidelity — statement words "
                      f"diverge from the locked narration (shown "
                      f"{shown_toks[:6]}… vs its own cue "
                      f"{own_toks[:6]}…); on-screen text comes "
                      f"from the locked narration, never from ASR "
                      f"(v2.7 A3)", check_id='validator.text_fidelity')
            else:
                j0, groups = found
                span = max((g[1][-1] for g in groups), default=-1) + 1
                anchor_check(j0, span, "statement")
                report_diffs(shown_toks, locked_toks[j0:j0 + span],
                             groups, "statement")
        if has_quote:
            stats["quotes"] += 1
            shown_toks = q["text"].split()
            found = _align_passage(shown_toks, locked_toks)
            if found is None:
                v.add(f"{sid}: text fidelity — quote text is not "
                      f"a contiguous passage of the locked "
                      f"narration for its cues (v2.7 A3)", check_id='validator.text_fidelity')
            else:
                j0, groups = found
                span = max((g[1][-1] for g in groups), default=-1) + 1
                anchor_check(j0, span, "quote")
                negation_check(j0, span, "quote")
                report_diffs(shown_toks, locked_toks[j0:j0 + span],
                             groups, "quote")
    return stats


def _geometry_shape_problem(geom):
    """The shape defect of a unit-square geometry dict (band /
    focus / crop in shot props; text_block / face in pool
    entries), or None when every key is present and numeric.
    Bounds are the caller's check, run only on a sound shape.

    v2.7 fix round 1 (harvest-7 §1): these dicts used to be
    indexed directly at the bounds checks, so one missing or
    non-numeric key raised KeyError/TypeError into main()'s
    catch-all, which printed one generic violation and
    discarded every violation already collected. A malformed
    geometry is now a NAMED per-shot violation and the run
    continues."""
    if not isinstance(geom, dict):
        return f"not an object (got {type(geom).__name__})"
    bad = [k for k in ("x0", "y0", "x1", "y1")
           if not isinstance(geom.get(k), (int, float))
           or isinstance(geom.get(k), bool)]
    if bad:
        return "missing or non-numeric key(s): " + ", ".join(bad)
    return None


_MEASURER = None
_MEASURER_FAILED = False


def _measurer():
    """The shared ink measurer (v2.11, Class G): loaded by
    file location and cached — every consumer resolves the
    ONE measure_text_block.py file (the Batch 3 loader
    pattern). When this module has been copied away from
    its home, the sibling file is absent and the ONE module
    resolves through the import system instead — never a
    second copy. Returns None when the measurer cannot be
    loaded at all."""
    global _MEASURER, _MEASURER_FAILED
    if _MEASURER is None and not _MEASURER_FAILED:
        sibling = Path(__file__).resolve().parent \
            / "measure_text_block.py"
        try:
            if sibling.is_file():
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    "measure_text_block", sibling)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                _MEASURER = mod
            else:
                import measure_text_block
                _MEASURER = measure_text_block
        except Exception:
            _MEASURER_FAILED = True
    return _MEASURER


def _block_sliced_edges(tb):
    """Region edges where the block was sliced (v2.10, lab
    F-MEASURE-2). v2.11 (Class G, item 29): the derivation
    lives in ONE place — the measurer module — and this
    adapter consumes the block's recorded evidence through
    it. The validator's own second derivation (a private
    tolerance constant the measurer's FRAME arithmetic made
    unreachable for wide regions) is deleted: it ignored a
    recorded partial verdict whenever the block carried no
    edge-ink entry. Raises when the measurer cannot be
    loaded, so the caller records INCOMPLETE instead of
    silently treating the block as unsliced."""
    mod = _measurer()
    if mod is None:
        raise RuntimeError(
            "the shared measurer (tools/measure_text_block.py) "
            "could not be loaded, so the block's sliced-edge "
            "status cannot be derived (v2.11, Class G)")
    return mod.sliced_edges(tb)


def check_band_derived(v: Violations, shot_id: str,
                       passage, derived, entry, crop=None,
                       assets_dir=None):
    """v2.11 (Class I, item 35) — the band is DERIVED, never
    authored. Replaces check_band_fit (deleted with the
    band-from-text_block path it policed: builder and
    checker drinking from the same well).

    The data names only the passage: props.passage =
    {"lines": [first, last]}, indices into the asset's
    whole-page line inventory (the pool text_block's
    line_boxes, measured by tools/measure_text_block.py).
    The episode build records the derivation in
    props.band_derived. This check re-derives the band
    from the bound page through the measurer's ONE
    derivation (derive_band) and refuses any record that
    does not match it exactly — a hand-written, shifted or
    gutter-widened record does not stand. The pool
    inventory itself must be a whole-page measurement by
    the current measurer and must pass the Class G ingest
    completeness check, or the naming cannot be grounded.

    Outcomes follow M1: a check that cannot run (no
    assets, an inventory that cannot ground a derivation,
    a passage the page cannot construct) records
    INCOMPLETE; a record that contradicts the derivation
    is a violation."""
    mod = _measurer()
    lines_idx = passage.get("lines") \
        if isinstance(passage, dict) else None
    if not isinstance(lines_idx, (list, tuple)) \
            or len(lines_idx) != 2 \
            or not all(isinstance(x, int)
                       and not isinstance(x, bool)
                       for x in lines_idx) \
            or lines_idx[0] < 0 \
            or lines_idx[1] < lines_idx[0]:
        v.add(f"{shot_id}: props.passage is malformed "
              f"{passage!r} — the passage naming must be "
              f"{{'lines': [first, last]}} with inventory "
              f"indices (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    first, last = int(lines_idx[0]), int(lines_idx[1])
    tb = (entry or {}).get("text_block")
    if not tb:
        v.add(f"{shot_id}: banded DocPage asset carries no "
              f"measured text_block — measure the whole page "
              f"at pool stage (tools/measure_text_block.py) "
              f"and record it in the pool (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    if mod is None:
        v.add_incomplete(
            f"{shot_id}: the band derivation could not run "
            f"— the shared measurer "
            f"(tools/measure_text_block.py) could not be "
            f"loaded (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    region = tb.get("region")
    if tb.get("tool") != mod.TOOL_ID \
            or not tb.get("line_boxes") \
            or not isinstance(region, (list, tuple)) \
            or [float(x) for x in region] != [0.0, 0.0, 1.0, 1.0]:
        v.add_incomplete(
            f"{shot_id}: the pool text_block cannot ground "
            f"a band derivation — it is not a whole-page "
            f"measurement by the current measurer (tool "
            f"{tb.get('tool')!r}, region {region!r}); "
            f"re-measure the whole page with "
            f"tools/measure_text_block.py (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    if last >= len(tb["line_boxes"]):
        v.add(f"{shot_id}: props.passage names lines "
              f"[{first}, {last}] but the pool inventory "
              f"records {len(tb['line_boxes'])} lines — the "
              f"naming names no lines of this page "
              f"(v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    # The recorded block's sliced-edge status, from the ONE
    # derivation (Class G's adapter): a passage line the
    # measurement frame slices cannot be certified.
    try:
        sliced = _block_sliced_edges(tb)
    except Exception:
        v.add_incomplete(
            f"{shot_id}: text_block sliced-edge status "
            f"could not be derived — the shared measurer "
            f"could not be loaded (v2.11, Class G)", check_id='validator.docpage_band_derivation')
        sliced = []
    if sliced:
        frame = mod.FRAME
        for i in range(first, last + 1):
            bx = tb["line_boxes"][i]
            if ("top" in sliced and bx[1] <= frame) \
                    or ("bottom" in sliced
                        and bx[3] >= 1.0 - frame) \
                    or ("left" in sliced and bx[0] <= frame) \
                    or ("right" in sliced
                        and bx[2] >= 1.0 - frame):
                v.add_incomplete(
                    f"{shot_id}: passage line {i} touches "
                    f"the measurement frame on a sliced "
                    f"edge ({', '.join(sliced)}) — its "
                    f"full ink cannot be certified "
                    f"(v2.11, Class I)", check_id='validator.docpage_band_derivation')
                return
    # The recorded derivation: shape first (a malformed
    # record is authored data, refused as such).
    record_ok = isinstance(derived, dict)
    if record_ok:
        dl = derived.get("lines")
        dr = derived.get("rect")
        record_ok = (
            derived.get("tool") == mod.TOOL_ID
            and isinstance(derived.get("source_sha256"), str)
            and derived.get("passage") == [first, last]
            and isinstance(dl, list) and len(dl) == last - first + 1
            and all(isinstance(r, list) and len(r) == 4
                    and all(isinstance(x, (int, float))
                            and not isinstance(x, bool)
                            for x in r) for r in dl)
            and isinstance(dr, list) and len(dr) == 4
            and dr == [min(r[0] for r in dl),
                       min(r[1] for r in dl),
                       max(r[2] for r in dl),
                       max(r[3] for r in dl)])
    if derived is not None and not record_ok:
        v.add(f"{shot_id}: props.band_derived is malformed "
              f"or inconsistent — the record is produced by "
              f"tools/measure_text_block.py --passage, not "
              f"written or adjusted by hand (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    if not assets_dir or not (entry or {}).get("file"):
        v.add_incomplete(
            f"{shot_id}: band derivation NOT VERIFIED — no "
            f"--assets-dir (or no pool file for the asset), "
            f"so the recorded band was not re-derived from "
            f"the bound page (v2.11, Class I; M1 pattern)", check_id='validator.docpage_band_derivation')
        return
    fpath = Path(assets_dir) / entry["file"]
    if not fpath.is_file():
        v.add_incomplete(
            f"{shot_id}: band derivation NOT VERIFIED — "
            f"the asset file {entry['file']} could not be "
            f"read to re-derive the band (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    # Provenance (kept from the deleted band-fit check,
    # v2.9 item 7): a block whose recorded source hash
    # names a DIFFERENT file is a false record — a
    # violation, not missing evidence.
    want_hash = tb.get("source_sha256")
    if want_hash:
        try:
            import hashlib
            got_hash = hashlib.sha256(
                fpath.read_bytes()).hexdigest()
        except OSError:
            got_hash = None
        if got_hash is None:
            v.add_incomplete(
                f"{shot_id}: text_block provenance could "
                f"not be verified — the asset file "
                f"{entry['file']} could not be read to "
                f"compare against the block's recorded "
                f"source hash (v2.11, Class I)", check_id='validator.docpage_band_derivation')
            return
        if got_hash != want_hash:
            v.add(f"{shot_id}: text_block provenance — "
                  f"the block's recorded measurement "
                  f"source hash does not match the bound "
                  f"asset file, so the block was not "
                  f"measured from this asset (v2.9, "
                  f"harvest-7 audit-5 B-F2)", check_id='validator.docpage_band_derivation')
            return
    # Ingest completeness (Class G's check, consumed here):
    # the recorded inventory must account for the page's
    # ink, or the naming is grounded in a partial fiction.
    try:
        ok, uncovered, sample = \
            mod.check_ingest_completeness(fpath, tb)
    except ValueError as e:
        v.add_incomplete(
            f"{shot_id}: ingest completeness could not "
            f"run — {e} (v2.11, Class G)", check_id='validator.docpage_band_derivation')
        return
    if not ok:
        v.add(f"{shot_id}: the pool line inventory "
              f"under-covers the bound page — {uncovered} "
              f"ink pixel(s) lie outside every recorded "
              f"line box (first at {sample}), so the "
              f"inventory is not this page's measurement "
              f"and the passage naming is ungrounded "
              f"(v2.11, Class G completeness, consumed by "
              f"Class I)", check_id='validator.docpage_band_derivation')
        return
    view = [crop["x0"], crop["y0"], crop["x1"], crop["y1"]] \
        if crop else None
    try:
        want = mod.derive_band(fpath, tb,
                               {"lines": [first, last]},
                               view=view)
    except mod.BandIncomplete as e:
        v.add_incomplete(
            f"{shot_id}: the band for the named passage "
            f"cannot be derived from the bound page — {e} "
            f"(v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    if derived is None:
        v.add(f"{shot_id}: banded DocPage carries no "
              f"props.band_derived record — the band is "
              f"derived by tools/measure_text_block.py "
              f"--passage at episode build and recorded; "
              f"it is never authored (v2.11, Class I)", check_id='validator.docpage_band_derivation')
        return
    if derived != want:
        v.add(f"{shot_id}: props.band_derived does not "
              f"match the derivation from the bound page — "
              f"the band derives from the page's measured "
              f"ink (passage, inventory, crop) and is never "
              f"authored or adjusted (v2.11, Class I)", check_id='validator.docpage_band_derivation')


# ---- Storytelling shot templates (owner order 2027-01-01) ----
# Validator mirror of src/layout.mjs layoutStoryShot and
# src/templates/storytelling/story-geometry.mjs (strict grammar, caps,
# frame cues, the never-guessed highlight). The measured fit (phone
# floors, wrap, card height) is judged by layout at render time and by
# tools/storytelling_templates_smoke.mjs + edge_grid.mjs.
STORY_FPS = 30
STORY_TONES = ("crimson", "gold", "neutral", "cream")
STORY_VARIANTS = ("tweet", "email", "headline", "court_filing")
_STORY_KEYS = {
    "DossierCastGrid": {"kicker", "title", "members", "layout",
                        "activeIndex", "spotlight", "holdFrames",
                        "revealDelay", "staggerFrames",
                        "grainOpacity", "source"},
    "PrimaryArtifactCard": {
        "variant", "text", "highlightPhrase", "highlightOccurrence",
        "highlightColor", "highlightStartFrame",
        "highlightDurationFrames", "authorName", "authorHandle",
        "avatarSrc", "verified", "metrics", "timestamp",
        "exhibitLabel", "from", "to", "cc", "subject", "publication",
        "section", "dek", "byline", "court", "caseCaption",
        "caseNumber", "documentTitle", "filedDate", "pageLabel",
        "source", "driftIntensity", "grainOpacity"},
    "FlowNetworkDiagram": {"kicker", "title", "nodes", "edges", "layout",
                           "startFrame", "stepFrames", "drawFrames",
                           "edgeStarts", "revealNodes", "spotlight", "flowParticles",
                           "grainOpacity", "source"},
    "MapLocationZoom": {"kicker", "stops", "introFrames", "travelFrames",
                        "holdFrames", "arriveFrames", "showRoutes", "showBorders",
                        "overlays", "grainOpacity", "source"},
    "CodeSpecTerminal": {"kicker", "windowTitle", "variant", "language",
                         "code", "firstLineNumber", "highlights",
                         "reveal", "startFrame", "lineRevealFrames",
                         "maxVisibleLines", "grainOpacity", "source"},
}
_STORY_FIELDS = ("authorName", "authorHandle", "timestamp",
                 "exhibitLabel", "from", "to", "cc", "subject",
                 "publication", "section", "dek", "byline", "court",
                 "caseCaption", "caseNumber", "documentTitle",
                 "filedDate", "pageLabel")


def normalize_artifact_text(text):
    """story-geometry.mjs normalizeArtifactText: paragraphs split
    on newlines, whitespace runs collapsed, blank lines kept."""
    return "\n".join(" ".join(p.split())
                     for p in re.split(r"\r?\n", str(text or "")))


def find_phrase_range(text, phrase, occurrence=0):
    """story-geometry.mjs findPhraseRange: [start, end) of the
    occurrence-th exact match, else a case-insensitive match (when
    lower-casing keeps the length), else None."""
    if not phrase:
        return None
    occ = occurrence if isinstance(occurrence, int) \
        and not isinstance(occurrence, bool) and occurrence >= 0 else 0

    def search(hay, needle):
        frm, idx = 0, -1
        for _ in range(occ + 1):
            idx = hay.find(needle, frm)
            if idx < 0:
                return -1
            frm = idx + len(needle)
        return idx
    idx = search(text, phrase)
    if idx < 0:
        low, plow = text.lower(), phrase.lower()
        if len(low) == len(text) and len(plow) == len(phrase):
            idx = search(low, plow)
    return None if idx < 0 else (idx, idx + len(phrase))


def _story_file_ok(v, sid, value, label, assets_dir):
    cid = 'validator.template_caps_totals'
    if not isinstance(value, str) or not value.strip():
        v.add(f"{sid}: {label} must be a pool file name", check_id=cid)
        return
    if "://" in value or "/" in value or "\\" in value:
        v.add(f"{sid}: {label} {value!r} must be a bare pool file name "
              f"under img/ (no URL, no path) — renders never fetch",
              check_id=cid)
        return
    if assets_dir and not (Path(assets_dir) / value).exists():
        v.add(f"{sid}: {label} file missing on disk: "
              f"{Path(assets_dir) / value} — a missing portrait would "
              f"silently fall back to the monogram",
              check_id='validator.asset_existence')


def check_story_template(v, sid, shot, tpl, props, dur, L,
                         assets_dir=None):
    """DossierCastGrid / PrimaryArtifactCard strict grammar (and the
    shared half of the second set, check_story_template_2)."""
    cid = 'validator.template_caps_totals'
    nframes = int(round(dur * STORY_FPS)) \
        if isinstance(dur, (int, float)) else 0

    def _int(x):
        return isinstance(x, int) and not isinstance(x, bool)

    def frame(val, what):
        if val is None:
            return
        if not _int(val) or not 0 <= val < nframes:
            v.add(f"{sid}: {tpl} {what}={val!r} must be an integer "
                  f"frame inside the shot [0, {nframes}) at "
                  f"{STORY_FPS} fps", check_id=cid)

    for k in props:
        if k not in _STORY_KEYS[tpl]:
            v.add(f"{sid}: {tpl} undeclared prop {k!r} — strict "
                  f"grammar", check_id=cid)
    if shot.get("asset") or shot.get("asset_id"):
        v.add(f"{sid}: {tpl} takes no shot asset — it paints its own "
              f"backdrop; portraits/avatars are props",
              check_id='validator.template_contracts')
    if shot.get("credit"):
        v.add(f"{sid}: {tpl} carries no free-text credit — its "
              f"attribution line renders from props.source",
              check_id='validator.credit_checks')
    src = props.get("source")
    if not isinstance(src, str) or not src.strip():
        v.add(f"{sid}: {tpl} requires props.source — the on-screen "
              f"attribution line", check_id='validator.credit_checks')
    else:
        if len(src) > L["source_max_chars"]:
            v.add(f"{sid}: {tpl} source over {L['source_max_chars']} "
                  f"chars", check_id=cid)
        if "generated in-house" in src.lower() \
                or "fact-check" in src.lower():
            v.add(f"{sid}: {tpl} source {src!r} names no source "
                  f"(production note)", check_id='validator.credit_checks')
    if isinstance(dur, (int, float)) and dur < L["min_duration_s"] - 1e-6:
        v.add(f"{sid}: {tpl} holds {dur}s < {L['min_duration_s']}s — "
              f"the card must be readable", check_id=cid)
    g = props.get("grainOpacity")
    if g is not None and (not isinstance(g, (int, float))
                          or isinstance(g, bool) or not 0 <= g <= 1):
        v.add(f"{sid}: {tpl} grainOpacity must be in [0, 1]",
              check_id=cid)

    if tpl in STORY_TEMPLATES_2:
        check_story_template_2(v, sid, tpl, props, nframes, L)
        return

    if tpl == "DossierCastGrid":
        _str_check(v, sid, props.get("title"), L["title_max_chars"],
                   "DossierCastGrid title")
        if props.get("kicker") is not None:
            _str_check(v, sid, props.get("kicker"),
                       L["kicker_max_chars"], "DossierCastGrid kicker")
        if props.get("layout", "grid") not in ("grid", "sequential"):
            v.add(f"{sid}: DossierCastGrid layout must be grid | "
                  f"sequential", check_id=cid)
        members = props.get("members")
        if not isinstance(members, list) or not (
                L["min_members"] <= len(members) <= L["max_members"]):
            v.add(f"{sid}: DossierCastGrid needs "
                  f"{L['min_members']}..{L['max_members']} members",
                  check_id=cid)
            members = members if isinstance(members, list) else []
        for i, m in enumerate(members):
            if not isinstance(m, dict):
                v.add(f"{sid}: DossierCastGrid member {i} must be an "
                      f"object", check_id=cid)
                continue
            for k in m:
                if k not in ("name", "role", "keyFact", "photoSrc",
                             "status"):
                    v.add(f"{sid}: DossierCastGrid member {i} "
                          f"undeclared key {k!r} — strict grammar",
                          check_id=cid)
            _str_check(v, sid, m.get("name"), L["name_max_chars"],
                       f"member {i} name")
            for k, cap in (("role", "role_max_chars"),
                           ("keyFact", "fact_max_chars")):
                if not isinstance(m.get(k), str):
                    v.add(f"{sid}: member {i} {k} must be a string",
                          check_id=cid)
                elif len(m[k]) > L[cap]:
                    v.add(f"{sid}: member {i} {k} over {L[cap]} "
                          f"chars", check_id=cid)
            if m.get("photoSrc") is not None:
                _story_file_ok(v, sid, m["photoSrc"],
                               f"member {i} photoSrc", assets_dir)
            st = m.get("status")
            if st is not None:
                if not isinstance(st, dict) \
                        or set(st) - {"label", "tone"}:
                    v.add(f"{sid}: member {i} status must be "
                          f"{{label, tone}}", check_id=cid)
                else:
                    _str_check(v, sid, st.get("label"),
                               L["status_max_chars"],
                               f"member {i} status label")
                    if st.get("tone") not in STORY_TONES:
                        v.add(f"{sid}: member {i} status tone must be "
                              f"crimson | gold | neutral | cream",
                              check_id=cid)
        n = len(members)
        ai = props.get("activeIndex")
        if ai is not None and (not _int(ai) or not 0 <= ai < n):
            v.add(f"{sid}: DossierCastGrid activeIndex {ai!r} is not a "
                  f"member index", check_id=cid)
        cues = props.get("spotlight")
        if cues is not None:
            if not isinstance(cues, list):
                v.add(f"{sid}: DossierCastGrid spotlight must be a "
                      f"list of cues", check_id=cid)
                cues = []
            prev = -1
            for i, c in enumerate(cues):
                if not isinstance(c, dict) \
                        or set(c) != {"fromFrame", "index"}:
                    v.add(f"{sid}: spotlight[{i}] must be {{fromFrame, "
                          f"index}}", check_id=cid)
                    continue
                frame(c["fromFrame"], f"spotlight[{i}].fromFrame")
                if _int(c["fromFrame"]):
                    if c["fromFrame"] <= prev:
                        v.add(f"{sid}: DossierCastGrid spotlight cues "
                              f"must run in strictly increasing "
                              f"fromFrame order", check_id=cid)
                    prev = c["fromFrame"]
                ix = c["index"]
                if ix is not None and (not _int(ix) or not 0 <= ix < n):
                    v.add(f"{sid}: spotlight[{i}].index {ix!r} is not a "
                          f"member index (null = nobody)", check_id=cid)
        for k in ("revealDelay", "staggerFrames"):
            frame(props.get(k), k)
        hf = props.get("holdFrames")
        if hf is not None and (not _int(hf) or hf <= 0):
            v.add(f"{sid}: DossierCastGrid holdFrames must be a "
                  f"positive integer", check_id=cid)
        return

    # PrimaryArtifactCard
    if props.get("variant") not in STORY_VARIANTS:
        v.add(f"{sid}: PrimaryArtifactCard variant must be tweet | "
              f"email | headline | court_filing", check_id=cid)
    text = props.get("text")
    _str_check(v, sid, text, L["text_max_chars"],
               "PrimaryArtifactCard text")
    for k in _STORY_FIELDS:
        if props.get(k) is not None:
            _str_check(v, sid, props[k], L["field_max_chars"],
                       f"PrimaryArtifactCard {k}")
    if props.get("avatarSrc") is not None:
        _story_file_ok(v, sid, props["avatarSrc"], "avatarSrc",
                       assets_dir)
    if props.get("verified") is not None \
            and not isinstance(props["verified"], bool):
        v.add(f"{sid}: PrimaryArtifactCard verified must be a boolean",
              check_id=cid)
    mt = props.get("metrics")
    if mt is not None and (not isinstance(mt, dict)
                           or set(mt) - {"replies", "reposts", "likes"}
                           or not all(isinstance(x, str)
                                      for x in mt.values())):
        v.add(f"{sid}: PrimaryArtifactCard metrics must be "
              f"{{replies?, reposts?, likes?}} strings", check_id=cid)
    di = props.get("driftIntensity")
    if di is not None and (not isinstance(di, (int, float))
                           or isinstance(di, bool) or not 0 <= di <= 2):
        v.add(f"{sid}: PrimaryArtifactCard driftIntensity must be in "
              f"[0, 2]", check_id=cid)
    if props.get("highlightColor", "gold") not in ("gold", "crimson"):
        v.add(f"{sid}: PrimaryArtifactCard highlightColor must be gold "
              f"| crimson", check_id=cid)
    frame(props.get("highlightStartFrame"), "highlightStartFrame")
    hd = props.get("highlightDurationFrames")
    if hd is not None and (not _int(hd) or hd <= 0):
        v.add(f"{sid}: PrimaryArtifactCard highlightDurationFrames "
              f"must be a positive integer", check_id=cid)
    occ = props.get("highlightOccurrence")
    if occ is not None and (not _int(occ) or occ < 0):
        v.add(f"{sid}: PrimaryArtifactCard highlightOccurrence must be "
              f"an integer >= 0", check_id=cid)
    ph = props.get("highlightPhrase")
    if ph is not None:
        if not isinstance(ph, str) or not ph.strip() \
                or len(ph) > L["phrase_max_chars"]:
            v.add(f"{sid}: PrimaryArtifactCard highlightPhrase must be "
                  f"1..{L['phrase_max_chars']} chars", check_id=cid)
        elif isinstance(text, str) and find_phrase_range(
                normalize_artifact_text(text),
                normalize_artifact_text(ph),
                occ if _int(occ) else 0) is None:
            v.add(f"{sid}: PrimaryArtifactCard highlightPhrase {ph!r} "
                  f"(occurrence {occ or 0}) is not in the artifact text "
                  f"— a highlight is never guessed",
                  check_id='validator.text_fidelity')
        hs = props.get("highlightStartFrame", 36)
        hd2 = hd if _int(hd) else 30
        if _int(hs) and hs + hd2 > nframes:
            v.add(f"{sid}: PrimaryArtifactCard highlight ends at frame "
                  f"{hs + hd2}, after the shot ({nframes} frames)",
                  check_id=cid)


# ---- Second storytelling set (owner order 2027-01-01) ----
# FlowNetworkDiagram / MapLocationZoom / CodeSpecTerminal: validator
# mirror of src/layout.mjs layoutStoryShot + story-geometry.mjs (strict
# grammar, caps, frame cues inside the shot, the never-guessed code
# match, RULES S06 citation). The measured fit (36 px floor, overlap,
# code line width, card height) is judged by layout at render time and
# by tools/storytelling_templates_smoke.mjs + edge_grid.mjs.
FLOW_ICONS = ("person", "people", "bank", "building", "server",
              "document", "coins", "chart", "shield", "hardhat",
              "wrench", "clipboard", "exchange")
FLOW_TONES = ("neutral", "gold", "teal", "crimson")
CODE_LANGUAGES = ("rust", "python", "typescript", "c", "json", "sql",
                  "yaml", "spec", "shell", "plain")
#: RULES S06 (owner 2027-01-01): a CodeSpecTerminal shows a real, cited
#: excerpt — a source or window title that declares the code invented
#: ("illustrative", "reconstruction", "mock", ...) is refused.
CODE_INVENTED_MARKERS = ("illustrative", "reconstruction", "reconstructed",
                         "hypothetical", "mock", "mockup", "fictional",
                         "invented", "pseudo-code", "pseudocode",
                         "simulated")


def _code_rows(code):
    """story-geometry.mjs codeRows: CRLF, one trailing newline dropped,
    tabs = 4 columns; (indent, text) per row."""
    rows = []
    for raw in str(code or "").replace("\r\n", "\n").removesuffix(
            "\n").split("\n"):
        exp = raw.replace("\t", "    ")
        text = exp.lstrip(" ")
        rows.append((len(exp) - len(text), text.rstrip()))
    return rows


def check_story_template_2(v, sid, tpl, props, nframes, L):
    """FlowNetworkDiagram / MapLocationZoom / CodeSpecTerminal strict
    grammar (the shared asset / credit / source / duration checks ran in
    check_story_template)."""
    cid = 'validator.template_caps_totals'

    def _int(x):
        return isinstance(x, int) and not isinstance(x, bool)

    def _num(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    def frame(val, what, upto=None):
        if val is None:
            return
        hi = nframes if upto is None else upto
        if not _int(val) or not 0 <= val < hi:
            v.add(f"{sid}: {tpl} {what}={val!r} must be an integer "
                  f"frame inside the shot [0, {hi}) at {STORY_FPS} fps",
                  check_id=cid)

    def pos_int(val, what):
        if val is not None and (not _int(val) or val <= 0):
            v.add(f"{sid}: {tpl} {what} must be a positive integer",
                  check_id=cid)

    def opt_str(val, cap, what):
        if val is not None:
            _str_check(v, sid, val, L[cap], f"{tpl} {what}")

    def opt_bool(val, what):
        if val is not None and not isinstance(val, bool):
            v.add(f"{sid}: {tpl} {what} must be a boolean", check_id=cid)

    opt_str(props.get("kicker"), "kicker_max_chars", "kicker")

    if tpl == "FlowNetworkDiagram":
        opt_str(props.get("title"), "title_max_chars", "title")
        nodes = props.get("nodes")
        if not isinstance(nodes, list) or not (
                L["min_nodes"] <= len(nodes) <= L["max_nodes"]):
            v.add(f"{sid}: FlowNetworkDiagram needs "
                  f"{L['min_nodes']}..{L['max_nodes']} nodes",
                  check_id=cid)
            nodes = nodes if isinstance(nodes, list) else []
        manual = props.get("layout", "auto") == "manual"
        if props.get("layout", "auto") not in ("auto", "manual"):
            v.add(f"{sid}: FlowNetworkDiagram layout must be auto | "
                  f"manual", check_id=cid)
        ids = set()
        for i, nd in enumerate(nodes):
            if not isinstance(nd, dict):
                v.add(f"{sid}: FlowNetworkDiagram node {i} must be an "
                      f"object", check_id=cid)
                continue
            for k in nd:
                if k not in ("id", "label", "role", "icon", "tone", "x",
                             "y"):
                    v.add(f"{sid}: FlowNetworkDiagram node {i} "
                          f"undeclared key {k!r} — strict grammar",
                          check_id=cid)
            nid = nd.get("id")
            if not isinstance(nid, str) or not nid:
                v.add(f"{sid}: FlowNetworkDiagram node {i} needs an id",
                      check_id=cid)
            elif nid in ids:
                v.add(f"{sid}: FlowNetworkDiagram node id {nid!r} is not "
                      f"unique", check_id=cid)
            else:
                ids.add(nid)
            _str_check(v, sid, nd.get("label"), L["label_max_chars"],
                       f"FlowNetworkDiagram node {i} label")
            opt_str(nd.get("role"), "role_max_chars", f"node {i} role")
            if nd.get("icon") is not None and nd["icon"] not in FLOW_ICONS:
                v.add(f"{sid}: FlowNetworkDiagram node {i} icon "
                      f"{nd['icon']!r} is not one of the drawn icons",
                      check_id=cid)
            if nd.get("tone") is not None and nd["tone"] not in FLOW_TONES:
                v.add(f"{sid}: FlowNetworkDiagram node {i} tone must be "
                      f"neutral | gold | teal | crimson", check_id=cid)
            for k in ("x", "y"):
                val = nd.get(k)
                if val is not None and (not _num(val) or not 0 <= val <= 1):
                    v.add(f"{sid}: FlowNetworkDiagram node {i} {k} must be "
                          f"in [0, 1]", check_id=cid)
                if manual and val is None:
                    v.add(f"{sid}: FlowNetworkDiagram manual layout needs "
                          f"{k} on node {i}", check_id=cid)
        edges = props.get("edges")
        if not isinstance(edges, list) or not (
                1 <= len(edges) <= L["max_edges"]):
            v.add(f"{sid}: FlowNetworkDiagram needs 1..{L['max_edges']} "
                  f"edges", check_id=cid)
            edges = edges if isinstance(edges, list) else []
        for k, e in enumerate(edges):
            if not isinstance(e, dict):
                v.add(f"{sid}: FlowNetworkDiagram edge {k} must be an "
                      f"object", check_id=cid)
                continue
            for key in e:
                if key not in ("from", "to", "label", "value", "broken",
                               "warning", "curve", "tone"):
                    v.add(f"{sid}: FlowNetworkDiagram edge {k} undeclared "
                          f"key {key!r} — strict grammar", check_id=cid)
            if e.get("from") not in ids or e.get("to") not in ids:
                v.add(f"{sid}: FlowNetworkDiagram edge {k} "
                      f"{e.get('from')!r} -> {e.get('to')!r} names a node "
                      f"that does not exist", check_id=cid)
            elif e.get("from") == e.get("to"):
                v.add(f"{sid}: FlowNetworkDiagram edge {k} loops on "
                      f"{e.get('from')!r}", check_id=cid)
            opt_str(e.get("label"), "edge_label_max_chars",
                    f"edge {k} label")
            opt_str(e.get("value"), "value_max_chars", f"edge {k} value")
            opt_str(e.get("warning"), "warning_max_chars",
                    f"edge {k} warning")
            opt_bool(e.get("broken"), f"edge {k} broken")
            if e.get("warning") is not None and not e.get("broken"):
                v.add(f"{sid}: FlowNetworkDiagram edge {k} carries a "
                      f"warning but is not broken", check_id=cid)
            c = e.get("curve")
            if c is not None and (not _num(c) or not -1.5 <= c <= 1.5):
                v.add(f"{sid}: FlowNetworkDiagram edge {k} curve must be "
                      f"in [-1.5, 1.5]", check_id=cid)
            if e.get("tone") is not None and e["tone"] not in FLOW_TONES:
                v.add(f"{sid}: FlowNetworkDiagram edge {k} tone must be "
                      f"neutral | gold | teal | crimson", check_id=cid)
        frame(props.get("startFrame"), "startFrame")
        pos_int(props.get("stepFrames"), "stepFrames")
        pos_int(props.get("drawFrames"), "drawFrames")
        if props.get("revealNodes", "progressive") not in ("progressive",
                                                           "all"):
            v.add(f"{sid}: FlowNetworkDiagram revealNodes must be "
                  f"progressive | all", check_id=cid)
        opt_bool(props.get("flowParticles"), "flowParticles")
        sf, st, df = (props.get("startFrame", 18), props.get("stepFrames", 40),
                      props.get("drawFrames", 26))
        es = props.get("edgeStarts")
        if es is not None:
            # Beat-timed edge starts (story-geometry flowEdgeStartsError).
            if not isinstance(es, list) or len(es) != len(edges or []):
                v.add(f"{sid}: FlowNetworkDiagram edgeStarts needs one "
                      f"frame per edge ({len(edges or [])})", check_id=cid)
                es = None
            elif not all(_int(x) and x >= 0 for x in es) or any(
                    b <= a for a, b in zip(es, es[1:])):
                v.add(f"{sid}: FlowNetworkDiagram edgeStarts must be "
                      f"strictly increasing integer frames >= 0",
                      check_id=cid)
                es = None
        if es and _int(df):
            end = es[-1] + df
            if end >= nframes:
                v.add(f"{sid}: FlowNetworkDiagram last edge finishes "
                      f"drawing at frame {end}, not inside the shot "
                      f"({nframes} frames)", check_id=cid)
        elif edges and es is None and all(_int(x) for x in (sf, st, df)):
            end = sf + (len(edges) - 1) * st + df
            if end >= nframes:
                v.add(f"{sid}: FlowNetworkDiagram last edge finishes "
                      f"drawing at frame {end}, not inside the shot "
                      f"({nframes} frames)", check_id=cid)
        cues = props.get("spotlight")
        if cues is not None:
            if not isinstance(cues, list):
                v.add(f"{sid}: FlowNetworkDiagram spotlight must be a list "
                      f"of cues", check_id=cid)
                cues = []
            prev = -1
            for i, c in enumerate(cues):
                if not isinstance(c, dict) or set(c) != {"fromFrame",
                                                         "nodeId"}:
                    v.add(f"{sid}: spotlight[{i}] must be {{fromFrame, "
                          f"nodeId}}", check_id=cid)
                    continue
                frame(c["fromFrame"], f"spotlight[{i}].fromFrame")
                if _int(c["fromFrame"]):
                    if c["fromFrame"] <= prev:
                        v.add(f"{sid}: FlowNetworkDiagram spotlight cues "
                              f"must run in strictly increasing fromFrame "
                              f"order", check_id=cid)
                    prev = c["fromFrame"]
                if c["nodeId"] is not None and c["nodeId"] not in ids:
                    v.add(f"{sid}: spotlight[{i}].nodeId {c['nodeId']!r} "
                          f"is not a node (null = nobody)", check_id=cid)
        return

    if tpl == "MapLocationZoom":
        stops = props.get("stops")
        if not isinstance(stops, list) or not (
                L["min_stops"] <= len(stops) <= L["max_stops"]):
            v.add(f"{sid}: MapLocationZoom needs "
                  f"{L['min_stops']}..{L['max_stops']} stops",
                  check_id=cid)
            stops = stops if isinstance(stops, list) else []
        hold = props.get("holdFrames", 75)
        travel = props.get("travelFrames", 60)
        intro = props.get("introFrames", 24)
        end = intro if _int(intro) else 0
        for i, st in enumerate(stops):
            if not isinstance(st, dict):
                v.add(f"{sid}: MapLocationZoom stop {i} must be an object",
                      check_id=cid)
                continue
            for k in st:
                if k not in ("name", "lon", "lat", "zoom", "date",
                             "caption", "holdFrames", "pinTone"):
                    v.add(f"{sid}: MapLocationZoom stop {i} undeclared key "
                          f"{k!r} — strict grammar", check_id=cid)
            _str_check(v, sid, st.get("name"), L["name_max_chars"],
                       f"MapLocationZoom stop {i} name")
            lon, lat = st.get("lon"), st.get("lat")
            if not _num(lon) or not -180 <= lon <= 180:
                v.add(f"{sid}: MapLocationZoom stop {i} lon must be "
                      f"-180..180", check_id=cid)
            if not _num(lat) or not -84 <= lat <= 84:
                v.add(f"{sid}: MapLocationZoom stop {i} lat must be -84..84 "
                      f"(Mercator)", check_id=cid)
            z = st.get("zoom")
            if z is not None and (not _num(z) or not 0 < z <= L["max_zoom"]):
                v.add(f"{sid}: MapLocationZoom stop {i} zoom must be in "
                      f"(0, {L['max_zoom']}]", check_id=cid)
            opt_str(st.get("date"), "date_max_chars", f"stop {i} date")
            opt_str(st.get("caption"), "caption_max_chars",
                    f"stop {i} caption")
            pos_int(st.get("holdFrames"), f"stops[{i}].holdFrames")
            if st.get("pinTone") is not None and st["pinTone"] not in (
                    "gold", "teal", "crimson"):
                v.add(f"{sid}: MapLocationZoom stop {i} pinTone must be "
                      f"gold | teal | crimson", check_id=cid)
            h = st.get("holdFrames", hold)
            if _int(travel) and _int(h):
                end += travel + h
        if intro is not None and (not _int(intro) or intro < 0):
            v.add(f"{sid}: MapLocationZoom introFrames must be an integer "
                  f">= 0", check_id=cid)
        pos_int(props.get("travelFrames"), "travelFrames")
        pos_int(props.get("holdFrames"), "holdFrames")
        af = props.get("arriveFrames")
        if af is not None:
            # Beat-pinned arrivals (story-geometry mapArriveFramesError):
            # one integer per stop, first flight at or after frame 0,
            # every stop held >= 18 frames before the next flight.
            ok = isinstance(af, list) and len(af) == len(stops) \
                and all(_int(x) for x in af) and _int(travel)
            if ok:
                if af[0] - travel < 0:
                    ok = False
                for a, b in zip(af, af[1:]):
                    if b - travel - a < 18:
                        ok = False
            if not ok:
                v.add(f"{sid}: MapLocationZoom arriveFrames must be one "
                      f"integer frame per stop, the first flight starting "
                      f">= 0 and every stop held >= 18 frames before the "
                      f"next {travel}-frame flight", check_id=cid)
            else:
                h = stops[-1].get("holdFrames", hold) \
                    if isinstance(stops[-1], dict) else hold
                end = af[-1] + (h if _int(h) else 0)
        if stops and end > nframes:
            v.add(f"{sid}: MapLocationZoom timeline ends at frame {end}, "
                  f"after the shot ({nframes} frames)", check_id=cid)
        opt_bool(props.get("showRoutes"), "showRoutes")
        opt_bool(props.get("showBorders"), "showBorders")
        ovs = props.get("overlays")
        if ovs is not None:
            if not isinstance(ovs, list) or len(ovs) > L["max_overlays"]:
                v.add(f"{sid}: MapLocationZoom overlays must be a list of "
                      f"at most {L['max_overlays']}", check_id=cid)
                ovs = []
            for i, o in enumerate(ovs):
                if not isinstance(o, dict) or set(o) - {"kind", "points",
                                                        "label"}:
                    v.add(f"{sid}: MapLocationZoom overlay {i} must be "
                          f"{{kind, points, label?}}", check_id=cid)
                    continue
                if o.get("kind") not in ("road", "river", "border", "area"):
                    v.add(f"{sid}: MapLocationZoom overlay {i} kind must be "
                          f"road | river | border | area", check_id=cid)
                pts = o.get("points")
                if not isinstance(pts, list) or len(pts) < 2 or not all(
                        isinstance(p, list) and len(p) == 2
                        and all(_num(x) for x in p) for p in pts):
                    v.add(f"{sid}: MapLocationZoom overlay {i} needs >= 2 "
                          f"[lon, lat] points", check_id=cid)
                opt_str(o.get("label"), "overlay_label_max_chars",
                        f"overlay {i} label")
        return

    # CodeSpecTerminal
    _str_check(v, sid, props.get("windowTitle"),
               L["window_title_max_chars"], "CodeSpecTerminal windowTitle")
    if props.get("language") not in CODE_LANGUAGES:
        v.add(f"{sid}: CodeSpecTerminal language must be "
              f"{' | '.join(CODE_LANGUAGES)}", check_id=cid)
    if props.get("variant", "editor") not in ("editor", "terminal", "spec"):
        v.add(f"{sid}: CodeSpecTerminal variant must be editor | terminal "
              f"| spec", check_id=cid)
    code = props.get("code")
    rows = _code_rows(code) if isinstance(code, str) else []
    if not isinstance(code, str) or not any(t for _, t in rows) \
            or len(rows) > L["max_lines"]:
        v.add(f"{sid}: CodeSpecTerminal code needs 1..{L['max_lines']} "
              f"lines", check_id=cid)
    first = props.get("firstLineNumber", 1)
    if not _int(first) or first < 0:
        v.add(f"{sid}: CodeSpecTerminal firstLineNumber must be an integer "
              f">= 0", check_id=cid)
        first = 1
    if props.get("reveal", "lines") not in ("all", "lines"):
        v.add(f"{sid}: CodeSpecTerminal reveal must be all | lines",
              check_id=cid)
    frame(props.get("startFrame"), "startFrame")
    pos_int(props.get("lineRevealFrames"), "lineRevealFrames")
    mv = props.get("maxVisibleLines")
    if mv is not None and (not _int(mv) or not 4 <= mv <= 18):
        v.add(f"{sid}: CodeSpecTerminal maxVisibleLines must be 4..18",
              check_id=cid)
    if rows and props.get("reveal", "lines") == "lines":
        sf, lr = props.get("startFrame", 8), props.get("lineRevealFrames", 3)
        if _int(sf) and _int(lr):
            # Row i starts at startFrame + min(i * lr, 24) (motion.ts
            # STAGGER.max; layout.mjs mirrors it).
            end = sf + min((len(rows) - 1) * lr, 24) + 6
            if end >= nframes:
                v.add(f"{sid}: CodeSpecTerminal line reveal ends at frame "
                      f"{end}, not inside the shot ({nframes} frames)",
                      check_id=cid)
    for what in ("source", "windowTitle"):
        val = props.get(what)
        if isinstance(val, str) and any(
                re.search(rf"\b{re.escape(m)}\b", val.lower())
                for m in CODE_INVENTED_MARKERS):
            v.add(f"{sid}: CodeSpecTerminal {what} {val!r} declares the "
                  f"excerpt invented — RULES S06: only a real, cited code / "
                  f"spec / log excerpt is shown as the record",
                  check_id='validator.credit_checks')
    hls = props.get("highlights")
    if hls is None:
        return
    if not isinstance(hls, list) or len(hls) > L["max_highlights"]:
        v.add(f"{sid}: CodeSpecTerminal highlights must be a list of at "
              f"most {L['max_highlights']}", check_id=cid)
        return
    prev = -1
    for k, h in enumerate(hls):
        if not isinstance(h, dict):
            v.add(f"{sid}: CodeSpecTerminal highlight {k} must be an "
                  f"object", check_id=cid)
            continue
        for key in h:
            if key not in ("line", "fromFrame", "toFrame", "match", "tone",
                           "annotation"):
                v.add(f"{sid}: CodeSpecTerminal highlight {k} undeclared "
                      f"key {key!r} — strict grammar", check_id=cid)
        ln = h.get("line")
        if not _int(ln) or not first <= ln < first + len(rows):
            v.add(f"{sid}: CodeSpecTerminal highlight {k} line {ln!r} is "
                  f"not a displayed line ({first}..{first + len(rows) - 1})",
                  check_id=cid)
            ln = None
        fr = h.get("fromFrame")
        frame(fr, f"highlights[{k}].fromFrame")
        if _int(fr):
            if fr <= prev:
                v.add(f"{sid}: CodeSpecTerminal highlights must run in "
                      f"strictly increasing fromFrame order", check_id=cid)
            prev = fr
        to = h.get("toFrame")
        if to is not None:
            if not _int(to) or not _int(fr) or to <= fr or to > nframes:
                v.add(f"{sid}: CodeSpecTerminal highlight {k} toFrame "
                      f"{to!r} must be after its fromFrame and inside the "
                      f"shot", check_id=cid)
            nxt = hls[k + 1] if k + 1 < len(hls) else None
            if isinstance(nxt, dict) and _int(nxt.get("fromFrame")) \
                    and _int(to) and to > nxt["fromFrame"]:
                v.add(f"{sid}: CodeSpecTerminal highlight {k} ends after "
                      f"highlight {k + 1} starts", check_id=cid)
        m = h.get("match")
        if m is not None:
            if not isinstance(m, str) or not m or len(m) > L["match_max_chars"]:
                v.add(f"{sid}: CodeSpecTerminal highlight {k} match must be "
                      f"1..{L['match_max_chars']} chars", check_id=cid)
            elif ln is not None and m not in rows[ln - first][1]:
                v.add(f"{sid}: CodeSpecTerminal highlight {k} match {m!r} is "
                      f"not on line {ln} — a highlight is never guessed",
                      check_id='validator.text_fidelity')
        if h.get("tone") is not None and h["tone"] not in ("gold", "teal",
                                                           "crimson"):
            v.add(f"{sid}: CodeSpecTerminal highlight {k} tone must be gold "
                  f"| teal | crimson", check_id=cid)
        a = h.get("annotation")
        if a is not None:
            if not isinstance(a, dict) or set(a) - {"label", "title", "body"}:
                v.add(f"{sid}: CodeSpecTerminal highlight {k} annotation "
                      f"must be {{label?, title, body?}}", check_id=cid)
                continue
            _str_check(v, sid, a.get("title"),
                       L["annotation_title_max_chars"],
                       f"CodeSpecTerminal highlight {k} annotation title")
            opt_str(a.get("label"), "annotation_label_max_chars",
                    f"highlight {k} annotation label")
            opt_str(a.get("body"), "annotation_body_max_chars",
                    f"highlight {k} annotation body")


def _str_check(v: Violations, shot_id: str, value, max_chars: int, label: str):
    if not isinstance(value, str) or not value.strip():
        v.add(f"{shot_id}: {label} missing text", check_id='validator.template_caps_totals')
    elif len(value) > max_chars:
        v.add(f"{shot_id}: {label} over {max_chars} chars", check_id='validator.template_caps_totals')


def _num_check(v: Violations, shot_id: str, value, label: str):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        v.add(f"{shot_id}: {label} must be a number", check_id='validator.template_caps_totals')


def check_window(v: Violations, shot_id: str, label: str, prop, duration: float, limits_g):
    if prop is None:
        return
    text = prop.get("text", "")
    # Required-text presence (v2.6, red-team G1): every prop
    # bound here goes through layout's textWindow under the
    # SAME label, and textWindow throws "<label> missing text"
    # on an absent, empty or non-string text. The validator
    # used to check only length and hold, so a PASS here still
    # died in the manifest builder on exactly that ground. A
    # validator PASS must mean the builder will not reject the
    # same data on these grounds.
    if not isinstance(text, str) or not text.strip():
        v.add(f"{shot_id}: {label} missing text", check_id='validator.template_caps_totals')
        text = ""
    reveal = prop.get("reveal") or []
    out = prop.get("out")
    if len(reveal) != 2 or out is None:
        v.add(f"{shot_id}: {label} missing reveal/out window", check_id='validator.template_caps_totals')
        return
    rs, re_ = reveal
    if not (0 <= rs < re_ <= out <= duration + 1e-6):
        v.add(f"{shot_id}: {label} window reveal={reveal} out={out} outside shot duration {duration}", check_id='validator.template_caps_totals')
        return
    need = max(limits_g["min_hold_s"], words(text) / limits_g["hold_words_per_second"])
    if out - re_ < need - 1e-6:
        v.add(f"{shot_id}: {label} hold {out - re_:.2f}s < required {need:.2f}s (D6)", check_id='validator.template_caps_totals')


def check_numbercard_design(v, sid, props, dur, L, lim_g, limits):
    """NumberCard / NumberCard2: the value character cap, the
    anchored-count span and the final-value / label holds.
    Extracted verbatim from the per-shot loop in _main_inner
    (programme item (f)): the full validator and
    tools/design_precheck.py share this ONE implementation,
    so a design-time verdict is the validator's own."""
    val = props.get("value") or {}
    if props.get("compare") and not val:
        return  # compare event: bars carry the figures, no value prop
    if isinstance(val.get("text"), str) and len(val["text"]) > L["value_max_chars"]:
        v.add(f"{sid}: value over {L['value_max_chars']} chars", check_id='validator.template_caps_totals')
    # G1/G4 (v2.6): the builder requires the value's
    # text (textWindow 'value'), and a counting value's
    # text must carry a number to count to — a
    # numberless "no number" passed here and died in
    # the builder.
    if not isinstance(val.get("text"), str) \
            or not val.get("text", "").strip():
        v.add(f"{sid}: value missing text", check_id='validator.template_caps_totals')
    elif (val.get("anchors") or val.get("count")) \
            and parse_declared_text(val["text"]) is None:
        v.add(f"{sid}: counting value text "
              f"{val['text']!r} carries no number to "
              f"count to", check_id='validator.template_caps_totals')
    gates = limits.get("gates") or {}
    if val.get("steps"):
        v.add(f"{sid}: value.steps was removed in format v1.2 — stepped values read as a "
              f"broken counter; use value.anchors (continuous count)", check_id='validator.template_caps_totals')
    anchors = val.get("anchors")
    if anchors:
        if len(anchors) < 2:
            v.add(f"{sid}: value.anchors needs at least 2 anchors", check_id='validator.template_caps_totals')
        ats = [a.get("at") for a in anchors]
        vals = [a.get("value") for a in anchors]
        if any(a is None or not (0 <= a <= dur) for a in ats):
            v.add(f"{sid}: anchor time outside the shot: {ats}", check_id='validator.template_caps_totals')
        if any(not isinstance(x, (int, float)) for x in vals):
            v.add(f"{sid}: anchor values must be numbers: {vals}", check_id='validator.template_caps_totals')
        if ats == sorted(ats) and len(ats) >= 2 and \
                ats[-1] - ats[0] < gates.get("count_min_window_s", 1.2) - 1e-6:
            v.add(f"{sid}: anchored count span {ats[-1] - ats[0]:.2f}s < "
                  f"{gates.get('count_min_window_s', 1.2)}s minimum (counter flicker rule)", check_id='validator.template_caps_totals')
        out = val.get("out")
        if out is None or not (ats and out > ats[-1] and out <= dur + 1e-6):
            v.add(f"{sid}: anchored value out must follow the last anchor", check_id='validator.template_caps_totals')
        elif ats:
            need = max(lim_g["min_hold_s"], words(val.get("text", "")) / lim_g["hold_words_per_second"])
            if out - ats[0] < need - 1e-6:
                v.add(f"{sid}: anchored value span {out - ats[0]:.2f}s < required {need:.2f}s (D6)", check_id='validator.template_caps_totals')
        # Final-value hold (iteration -05): after the last
        # anchor the value rests fully visible for its D6
        # reading time (value + label) before fade/shot end.
        if ats:
            lab_t = (props.get("label") or {}).get("text", "")
            need_hold = max(lim_g["min_hold_s"],
                            words(val.get("text", "")) / lim_g["hold_words_per_second"],
                            (words(lab_t) / lim_g["hold_words_per_second"]) if lab_t else 0)
            if dur - ats[-1] < need_hold - 1e-6:
                v.add(f"{sid}: final value holds {dur - ats[-1]:.2f}s to shot end < "
                      f"required {need_hold:.2f}s (final-value hold, iteration -05)", check_id='validator.template_caps_totals')
            if out is not None and out - ats[-1] < need_hold - 1e-6:
                v.add(f"{sid}: final value holds {out - ats[-1]:.2f}s to its fade < "
                      f"required {need_hold:.2f}s (final-value hold, iteration -05)", check_id='validator.template_caps_totals')
    else:
        check_window(v, sid, "value", val, dur, lim_g)
        if val.get("count"):
            rev = val.get("reveal") or []
            if len(rev) == 2 and rev[1] - rev[0] < gates.get("count_min_window_s", 1.2) - 1e-6:
                v.add(f"{sid}: count window {rev[1] - rev[0]:.2f}s < "
                      f"{gates.get('count_min_window_s', 1.2)}s minimum (counter flicker rule)", check_id='validator.template_caps_totals')
            if len(rev) == 2:
                lab_t = (props.get("label") or {}).get("text", "")
                need_hold = max(lim_g["min_hold_s"],
                                words(val.get("text", "")) / lim_g["hold_words_per_second"],
                                (words(lab_t) / lim_g["hold_words_per_second"]) if lab_t else 0)
                if dur - rev[1] < need_hold - 1e-6:
                    v.add(f"{sid}: final counted value holds {dur - rev[1]:.2f}s to shot end < "
                          f"required {need_hold:.2f}s (final-value hold, iteration -05)", check_id='validator.template_caps_totals')
                outv = val.get("out")
                if outv is not None and outv - rev[1] < need_hold - 1e-6:
                    v.add(f"{sid}: final counted value holds {outv - rev[1]:.2f}s to its fade < "
                          f"required {need_hold:.2f}s (final-value hold, iteration -05)", check_id='validator.template_caps_totals')
    lab = props.get("label")
    if lab:
        if isinstance(lab.get("text"), str) and len(lab["text"]) > L["label_max_chars"]:
            v.add(f"{sid}: value label over {L['label_max_chars']} chars", check_id='validator.template_caps_totals')
        check_window(v, sid, "value-label", lab, dur, lim_g)


def check_statement_design(v, sid, props, dur, L, lim_g, limits):
    """KineticStatement: the statement word/char caps, the
    word/group timing integrity and the tail rests (the
    word-by-word and groups tail rules). Extracted verbatim
    from the per-shot loop in _main_inner (programme item
    (f)) — shared by the validator and the design pre-check."""
    st = props.get("statement") or {}
    if not isinstance(st.get("text"), str):
        # G6: a non-string statement text would crash
        # the word/length checks below; name it and
        # check the rest against an empty text.
        v.add(f"{sid}: statement missing text", check_id='validator.template_caps_totals')
        st = {**st, "text": ""}
    if st.get("zone", "center") not in ("center", "left", "right", "lower"):
        v.add(f"{sid}: statement.zone must be center, left, right or lower", check_id='validator.template_caps_totals')
    if words(st.get("text", "")) > L["statement_max_words"]:
        v.add(f"{sid}: statement over {L['statement_max_words']} words", check_id='validator.template_caps_totals')
    if len(st.get("text", "")) > L["statement_max_chars"]:
        v.add(f"{sid}: statement over {L['statement_max_chars']} chars", check_id='validator.template_caps_totals')
    wlist = st.get("words")
    if wlist:
        joined = " ".join(w["text"] for w in wlist)
        if joined != st["text"]:
            v.add(f"{sid}: kinetic words do not concatenate to the statement text", check_id='validator.template_caps_totals')
        # Token integrity (iteration -03): the renderer maps
        # data words to rendered tokens by index; a multi-token
        # entry silently shifts every later word and leaves the
        # last token timed at 0 (B6_C3 'not.' in -02).
        tokens = st["text"].split()
        if len(wlist) != len(tokens):
            v.add(f"{sid}: kinetic words has {len(wlist)} entries for {len(tokens)} rendered "
                  f"tokens — one entry per token, no multi-token entries", check_id='validator.template_caps_totals')
        else:
            for i, (w, t) in enumerate(zip(wlist, tokens)):
                if w["text"] != t:
                    v.add(f"{sid}: kinetic words[{i}] {w['text']!r} != rendered token {t!r}", check_id='validator.template_caps_totals')
                    break
        ats = [w["at"] for w in wlist]
        if ats != sorted(ats):
            v.add(f"{sid}: kinetic word times not non-decreasing", check_id='validator.template_caps_totals')
        if any(not (0 <= a <= dur) for a in ats):
            v.add(f"{sid}: kinetic word time outside the shot", check_id='validator.template_caps_totals')
        out = st.get("out")
        if out is None or not (ats and out > ats[-1] and out <= dur + 1e-6):
            v.add(f"{sid}: word-by-word statement out must follow the last word", check_id='validator.template_caps_totals')
        elif ats and out - (ats[-1] + 0.25) < (limits.get("complexity") or {}).get(
                "static_first_min_complete_s", 0.3) - 1e-6:
            v.add(f"{sid}: completed statement rests < static-first minimum (word-by-word tail rule)", check_id='validator.template_caps_totals')
    elif st.get("groups"):
        # Groups mode (root-fix build, 2026-11-23): the
        # window is derived from the first group's onset in
        # the layout engine — the mirror of that contract:
        # exact concatenation, group boundaries on token
        # boundaries, times non-decreasing, and the same
        # tail rule words mode carries (the completed
        # statement rests >= the static-first minimum). The
        # generic D6 hold does NOT apply — the reading
        # happens with the voice, as in words mode (the D6
        # alignment). A declared reveal window may not start
        # the plate before the first group's onset beyond
        # the design lead — that data shape was the E1
        # empty-plate defect (nine shots).
        groups = st["groups"]
        joined = " ".join(g["text"] for g in groups)
        if joined != st["text"]:
            v.add(f"{sid}: kinetic groups do not concatenate to the statement text", check_id='validator.template_caps_totals')
        tokens = st["text"].split()
        ti = 0
        partition_ok = True
        for g in groups:
            gt = g["text"].split()
            if not gt or ti + len(gt) > len(tokens) or tokens[ti:ti + len(gt)] != gt:
                partition_ok = False
                break
            ti += len(gt)
        if not partition_ok or ti != len(tokens):
            v.add(f"{sid}: kinetic groups do not partition the statement's "
                  f"tokens — group boundaries must fall on token boundaries", check_id='validator.template_caps_totals')
        ats = [g["at"] for g in groups]
        if ats != sorted(ats):
            v.add(f"{sid}: kinetic group times not increasing", check_id='validator.template_caps_totals')
        if any(not (0 <= a <= dur) for a in ats):
            v.add(f"{sid}: kinetic group time outside the shot", check_id='validator.template_caps_totals')
        out = st.get("out")
        if out is None or not (ats and out > ats[-1] and out <= dur + 1e-6):
            v.add(f"{sid}: groups statement out must follow the last group", check_id='validator.template_caps_totals')
        elif ats and out - (ats[-1] + 0.25) < (limits.get("complexity") or {}).get(
                "static_first_min_complete_s", 0.3) - 1e-6:
            v.add(f"{sid}: completed statement rests < static-first minimum (groups tail rule)", check_id='validator.template_caps_totals')
        # NOTE: a declared statement.reveal is NOT checked
        # against the onsets here — in groups mode the field
        # is inert (the layout engine derives the window
        # from the first group's onset, so the data cannot
        # reintroduce the empty plate), and two shipped E1
        # shots carry sub-second reveal leads that were
        # adjudicated as designed overlaps. The onset
        # discipline is enforced where the visible start is
        # real: check_render section A's plate-lead gate
        # over the manifest (gates.plate_max_lead_s).
    else:
        check_window(v, sid, "statement", st, dur, lim_g)


def check_endcard_design(v, sid, props, dur, L, lim_g):
    """EndCard: the title/subline character caps and the card
    + subline window holds. Extracted verbatim from the
    per-shot loop in _main_inner (programme item (f)) —
    shared by the validator and the design pre-check. (The
    last-shot position rule stays in the loop: it is a
    whole-shotlist property, not a per-shot design fact.)"""
    card = props.get("card") or {}
    if isinstance(card.get("title"), str) \
            and len(card["title"]) > L["title_max_chars"]:
        v.add(f"{sid}: endcard title over {L['title_max_chars']} chars", check_id='validator.template_caps_totals')
    if isinstance(card.get("subline"), str) \
            and len(card["subline"]) > L["subline_max_chars"]:
        v.add(f"{sid}: endcard subline over {L['subline_max_chars']} chars", check_id='validator.template_caps_totals')
    check_window(v, sid, "endcard", {"text": card.get("title", ""), "reveal": card.get("reveal"), "out": card.get("out")}, dur, lim_g)
    # G2 (v2.6): the subline is a real text element on
    # the card's window (layout: endcard-subline, same
    # reveal/out) and window_gates audits its hold —
    # the validator used to bind only the title, so a
    # subline needing 4.40 s on a 2.80 s hold PASSED
    # here and failed at preflight. An absent or empty
    # subline is legal (the builder skips it); a
    # whitespace-only or non-string one is not.
    sub = card.get("subline")
    if sub is not None:
        if not isinstance(sub, str) \
                or (sub != "" and not sub.strip()):
            v.add(f"{sid}: endcard-subline missing text", check_id='validator.template_caps_totals')
        elif sub.strip():
            check_window(v, sid, "endcard-subline",
                         {"text": sub,
                          "reveal": card.get("reveal"),
                          "out": card.get("out")}, dur, lim_g)


def check_complexity(v, s, sid, tpl, props, asset_id, limits):
    """Complexity budgets + the static-first contract (every
    text fully revealed together for one instant). Extracted
    verbatim from the per-shot loop in _main_inner (programme
    item (f)) — shared by the validator and the design
    pre-check."""
    cx = limits.get("complexity") or {}
    if cx:
        has_credit = 1 if (s.get("credit") or (tpl in CHART_TEMPLATES and (s.get("props") or {}).get("source"))) else 0
        texts = 0
        plates = 0
        extras = 0
        windows = []

        def _w(prop, reveal_end=None):
            if prop and prop.get("reveal") and prop.get("out") is not None:
                windows.append((reveal_end if reveal_end is not None else prop["reveal"][1], prop["out"]))

        if tpl == "PhotoFull":
            if props.get("caption"):
                texts += 1; plates += 1; _w(props["caption"])
        elif tpl == "PhotoCard":
            card = props.get("card") or {}
            texts += 1 + (1 if card.get("subline") else 0); plates += 1
            _w({"reveal": card.get("reveal"), "out": card.get("out")})
        elif tpl == "DocPage":
            if props.get("caption"):
                texts += 1; plates += 1; _w(props["caption"])
            if props.get("band"):
                extras += 1
        elif tpl == "MapShot":
            if props.get("label"):
                texts += 1; plates += 1; _w(props["label"])
            if props.get("path"):
                extras += 1
        elif tpl in NUMBERCARD_TEMPLATES:
            texts += 1; plates += 1
            val = props.get("value") or {}
            if val.get("steps"):
                if val.get("out") is not None:
                    windows.append((val["steps"][0]["at"] + 0.3, val["out"]))
            else:
                _w(props.get("value"))
            if props.get("label"):
                texts += 1; _w(props["label"])
        elif tpl == "QuoteCard":
            texts += 1 + (1 if props.get("attribution") else 0)
            if asset_id:
                plates += 1
            _w(props.get("quote"))
        elif tpl == "KineticStatement":
            st = props.get("statement") or {}
            texts += 1
            if asset_id:
                plates += 1
            if st.get("words"):
                if st.get("out") is not None:
                    windows.append((st["words"][-1]["at"] + 0.25, st["out"]))
            elif st.get("groups"):
                _w(st, reveal_end=max(g["at"] for g in st["groups"]) + 0.3)
            else:
                _w(st)
        elif tpl == "EndCard":
            card = props.get("card") or {}
            texts += 2 + (1 if card.get("subline") else 0)
            _w({"reveal": card.get("reveal"), "out": card.get("out")})
        elif tpl in CHART_TEMPLATES:
            # photo + chart plate + chart element; the chart's own
            # labels are data ink on the chart element (the
            # KineticStatement words precedent) — only the title
            # and caption count as text elements.
            plates += 1
            extras += 1
            if props.get("title"):
                texts += 1; _w(props["title"])
            if props.get("caption"):
                texts += 1; _w(props["caption"])
            cp = props.get("flow") if tpl in ("MoneyFlow", "MoneyFlow2") else props.get("chart")
            if cp and cp.get("reveal") and cp.get("out") is not None:
                windows.append((cp["reveal"][1], cp["out"]))
        total = 1 + plates + texts + extras + has_credit
        text_total = texts + has_credit
        focal = texts - (1 if tpl == "EndCard" else 0)  # the fixed NEXT kicker is not focal content
        if total > cx["max_elements_per_shot"]:
            v.add(f"{sid}: complexity — {total} elements over budget {cx['max_elements_per_shot']} (split, don't cram)", check_id='validator.complexity_budgets')
        if text_total > cx["max_text_elements_per_shot"]:
            v.add(f"{sid}: complexity — {text_total} text elements over budget {cx['max_text_elements_per_shot']}", check_id='validator.complexity_budgets')
        if focal > cx["max_focal_text_per_shot"]:
            v.add(f"{sid}: complexity — {focal} focal text elements over budget {cx['max_focal_text_per_shot']}", check_id='validator.complexity_budgets')
        if windows:
            complete_at = max(w[0] for w in windows)
            gone_at = min(w[1] for w in windows)
            if complete_at > gone_at - cx["static_first_min_complete_s"]:
                v.add(f"{sid}: static-first — no instant where all text is fully revealed together "
                      f"(complete at {complete_at:.2f}s, first exit {gone_at:.2f}s)", check_id='validator.complexity_budgets')


def _print_incomplete(v: Violations):
    """The INCOMPLETE outcome (v2.10, harvest-8 M1): checks
    that could not run are named under their own heading and
    the run exits non-zero — a check that did not run can
    never again read as a pass."""
    print(f"VALIDATOR INCOMPLETE ({len(v.incomplete)} check(s) "
          f"did not run — this run is not a PASS):")
    for item in v.incomplete:
        print(f"  - {item}")


def main() -> int:
    # No raw tracebacks, ever (v2.6, red-team G6): malformed
    # input used to abort the validator with a KeyError /
    # TypeError stack (missing 'start'; quote.text = 42). A
    # gate that crashes opaquely still fails closed, but the
    # author learns nothing. Any unexpected data-shape error
    # is reported as one structured violation instead; the
    # targeted checks name the common defects precisely (the
    # structural pre-check in _main_inner, the text presence
    # checks), and this net covers the rest of the class.
    # v2.7 fix round 1 (harvest-7 §1): the net ADDS its note to
    # whatever the run already collected — the accumulator is
    # created here and shared, so violations gathered before
    # an unexpected error are still reported; the generic line
    # never substitutes for them.
    v = Violations()
    try:
        return _main_inner(v)
    except (KeyError, TypeError, AttributeError, ValueError,
            IndexError) as exc:
        v.add(f"malformed input: {type(exc).__name__}: {exc} "
              f"— the shotlist data is not well-formed; fix the "
              f"data, not the validator (v2.6, red-team G6)", check_id='validator.input_load')
        print(f"VALIDATOR FAIL ({len(v.items)} violations):")
        for item in v.items:
            print(f"  - {item}")
        if v.incomplete:
            _print_incomplete(v)
        return 1
    finally:
        # WS3: the structured verdict document is written
        # on EVERY exit the accumulator survives — a crash
        # mid-check still emits verdicts (crashed and
        # unreached checks INCOMPLETE, never absent).
        _vout = getattr(v, "_verdicts_out", None)
        if _vout:
            try:
                Path(_vout).write_text(
                    json.dumps(v.verdicts_doc(), indent=1,
                               sort_keys=True) + "\n")
            except OSError as exc:
                print(f"validate_shotlist: cannot write "
                      f"--verdicts-out {_vout}: {exc}",
                      file=sys.stderr)
                # No evidence document = no core PASS
                # (2026-12-19): never exit 0.
                raise SystemExit(1)


def _main_inner(v: Violations) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--assets-dir")
    ap.add_argument("--narration",
                    help="the sealed narration text/markdown the "
                         "cues were authored from; when given, "
                         "every cue's text must be found in it, "
                         "in order (v2.9 A-F4)")
    ap.add_argument("--fidelity-adjudications",
                    help="JSON {shot_id: [{index, shown, locked, reason}]} "
                         "of designed text-fidelity differences (v2.7 A3)")
    ap.add_argument("--claims",
                    help="the episode's claim ledger "
                         "(claim-ledger.csv); when given, every "
                         "element carrying a claim id must resolve "
                         "to a ledger row and display a number "
                         "that row states (root-fix batch 2, "
                         "item 1). Claim-bound elements without "
                         "a supplied ledger are INCOMPLETE, "
                         "never a pass")
    ap.add_argument("--claim-designations",
                    help="a designations sidecar (JSON "
                         "{claim_id: [written forms]}) for a "
                         "claim ledger that predates the "
                         "claim_value column: the forms "
                         "designate each row's binding value "
                         "set, each machine-checked to appear "
                         "verbatim in its row's own standing "
                         "claim text (the E15 bridge — "
                         "designated-mode value sets). "
                         "Requires --claims")
    ap.add_argument("--banned",
                    help="the episode's banned-claims file "
                         "(banned-claims.json, root-fix batch 2, "
                         "item 2); when given, the sealed "
                         "narration, the cue texts and every "
                         "on-screen text field are scanned "
                         "against the Gate 1 banned list")
    ap.add_argument("--limits", default=str(Path(__file__).resolve().parent.parent / "src" / "limits.json"))
    ap.add_argument("--spec", default=str(Path(__file__).resolve().parent.parent / "src" / "deliverable-spec.json"))
    ap.add_argument("--contracts", default=str(Path(__file__).resolve().parent.parent / "src" / "contracts.json"))
    ap.add_argument("--alignment",
                    help="the sealed narration-alignment.json; "
                         "element/number/diagram sync is "
                         "cross-checked against its token "
                         "onsets from episode 2 (default: "
                         "narration-alignment.json beside the "
                         "shotlist, when present)")
    ap.add_argument("--verdicts-out",
                    help="WS3 honest producer: write the "
                         "structured per-check verdict "
                         "document (registry id -> verdict, "
                         "findings with check_id + kind) "
                         "to this path on every exit")
    args = ap.parse_args()
    v._verdicts_out = args.verdicts_out
    v.ran('validator.input_load')

    shotlist = json.loads(Path(args.shotlist).read_text())
    pool = json.loads(Path(args.pool).read_text())
    # Round-3 fix 4 + P5: the ENGAGED episode identity —
    # the declared number cross-checked against the shot
    # ids, fail-closed — computed once, here, and used by
    # every episode-scoped check below (licence
    # completeness, the BarChart ban, claim binding and
    # coverage, the banned scan's era rule).
    with v.check('validator.episode_identity'):
        _ep_num = _episode_number_checked(v, shotlist)
        _packet_ep = _packet_episode(args.shotlist)
        if _packet_ep is not None:
            if _ep_num is None:
                v.add_incomplete(
                    "episode identity cannot be established "
                    "from the shotlist, but its packet path "
                    f"declares episode {_packet_ep} — "
                    "episode-scoped requirements engage "
                    "with the packet number (renamed shot "
                    "ids do not disengage template bans)",
                    check_id='validator.episode_identity')
                _ep_num = _packet_ep
            elif _ep_num != _packet_ep:
                v.add(
                    "episode identity contradicts its "
                    f"packet: shotlist declares {_ep_num}, "
                    f"packet path declares {_packet_ep} — "
                    "requirements engage with the packet "
                    "number",
                    check_id='validator.episode_identity')
                _ep_num = _packet_ep
    # Lab shape (edge grid / template fixtures): a
    # synthetic pool, no episode identity and no claim
    # ledger supplied — there is nothing episode-scoped
    # in existence to certify (claim ids, when present,
    # are grammar data for the template envelope), so
    # episode-scoped checks read NOT_APPLICABLE, the
    # recorded WS3 convention. The marker is the pool's
    # synthetic declaration, which on an EPISODE pool
    # blocks below (seventh verdict E), and neither id
    # is na_allowed at release — a lab NA can never
    # publish. Anything else without identity is a real
    # packet whose identity cannot be established.
    _lab_shape = (pool.get("synthetic") is True
                  and _ep_num is None
                  and not args.claims)
    if _ep_num is None:
        # Red-team landed 1 (seventh verdict B): renamed
        # shot ids must not switch a core/precondition
        # check to NOT_APPLICABLE by naming convention.
        # A real shotlist carrying shots but no episode
        # identity is INCOMPLETE; only the lab shape
        # (and an empty shotlist) is inapplicable.
        if shotlist.get("shots") and not _lab_shape:
            v.add_incomplete(
                "episode identity cannot be established: "
                "the shotlist carries shots but neither "
                "its episode field nor its shot ids "
                "declare an episode number, so every "
                "episode-scoped requirement is "
                "uncertified", check_id='validator.episode_identity')
        else:
            v.not_applicable('validator.episode_identity')
    v._binding_episode = _ep_num
    v._binding_inputs_sha256 = _hashlib.sha256(
        Path(args.shotlist).read_bytes()
        + Path(args.pool).read_bytes()
        + Path(args.cues).read_bytes()).hexdigest()
    v._binding_tool_commit = derivation_tuple().get(
        "layout_version")
    if pool.get("synthetic") is True and _ep_num is not None:
        # Seventh verdict E: synthetic:true is a fixture
        # declaration; on an episode pool it is a
        # self-waiver written by the data under judgement
        # and blocks — the relaxations it keys do not run.
        v.add("pool declares synthetic:true on an episode "
              "pool — fixture relaxations do not apply to "
              "episode data (declaration is not evidence)",
              check_id='validator.episode_identity')
    with v.check('validator.licence_allowlist'):
        check_license_allowlist(v, pool, shotlist,
                                episode_num=_ep_num)
    cues_doc = json.loads(Path(args.cues).read_text())
    limits = json.loads(Path(args.limits).read_text())
    # A15 promotion: the mechanism constants follow the limits
    # file actually loaded (the module-level names were loaded
    # from the default path at import). A loaded file without
    # the section fails the run — never a silent default.
    global MECH_EARLY_TOL_S, MECH_DRAW_CAP_S, MECH_MIN_REVEAL_S, \
        MECH_TAIL_MAX_S, MECH_FREEZE_MAX_S, \
        MECH_SHOT_LATENESS_BUDGET_S, MECH_ELEMENTS_PER_CUE_CAP
    _mech_doc = limits.get("mech")
    if not isinstance(_mech_doc, dict):
        print("validate_shotlist: the loaded limits file carries "
              "no 'mech' section — the A15 mechanism constants "
              "are unpromoted (fix-design v2, A15) — failing closed")
        v.add("limits file carries no 'mech' section",
              check_id='validator.input_load')
        return 1
    MECH_EARLY_TOL_S = _mech_doc["early_tol_s"]
    MECH_DRAW_CAP_S = _mech_doc["draw_cap_s"]
    MECH_MIN_REVEAL_S = _mech_doc["min_reveal_s"]
    MECH_TAIL_MAX_S = _mech_doc["tail_max_s"]
    MECH_FREEZE_MAX_S = _mech_doc["freeze_max_s"]
    MECH_SHOT_LATENESS_BUDGET_S = _mech_doc["shot_lateness_budget_s"]
    MECH_ELEMENTS_PER_CUE_CAP = _mech_doc["elements_per_cue_cap"]
    # v2.11 Batch 13 (W5): the first-reveal offset lives in
    # the ONE deliverable spec; hard read, fail closed.
    # Batch 15 (H8(2)): through the SHARED loader — values
    # validated (duplicate keys, non-finite numbers) and
    # the schema version asserted, like every consumer.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import deliverable_spec
    _spec = deliverable_spec.load_spec(args.spec)
    first_reveal_max_off = _spec["first_reveal"]["max_offset_s"]
    try:
        contracts = json.loads(Path(args.contracts).read_text())
    except (OSError, ValueError) as exc:
        print(f"validate_shotlist: cannot read contracts "
              f"{args.contracts}: {exc} — failing closed "
              f"(stability build)")
        v.add(f"cannot read contracts {args.contracts}: {exc}",
              check_id='validator.input_load')
        return 1
    # Root-fix batch 2, item 1: the claim ledger, when supplied,
    # is evidence — an unreadable or misshapen one fails closed
    # exactly like the contracts file above.
    _claims_ledger = None
    _claims_designated = None
    _claims_status = None
    _claims_superseded = None
    _claims_qualifiers = None
    if args.claims:
        try:
            (_claims_ledger, _claims_dups,
             _claims_designated, _claims_status,
             _claims_superseded,
             _claims_qualifiers) = load_claim_ledger_full(
                args.claims)
        except (OSError, ValueError) as exc:
            print(f"validate_shotlist: cannot read the claim "
                  f"ledger {args.claims}: {exc} — failing "
                  f"closed (root-fix batch 2, item 1)")
            v.add(f"cannot read the claim ledger "
                  f"{args.claims}: {exc}",
                  check_id='validator.input_load')
            return 1
        v.ran('validator.duplicate_claim_ids')
        for _dup in _claims_dups:
            v.add(f"claim ledger: claim id {_dup!r} is "
                  f"declared by more than one row — a binding "
                  f"to it is ambiguous (root-fix batch 2, "
                  f"item 1)", check_id='validator.duplicate_claim_ids')
    if args.claim_designations:
        # Designated-mode value sets: the designations
        # sidecar for a ledger that predates the
        # claim_value column (the E15 bridge). A
        # misshapen or unfaithful sidecar fails closed
        # exactly like a misshapen ledger.
        if not args.claims:
            print("validate_shotlist: "
                  "--claim-designations requires --claims "
                  "(the designations designate rows OF a "
                  "ledger) — failing closed")
            v.add("--claim-designations requires --claims",
                  check_id='validator.input_load')
            return 1
        try:
            _claims_designated = load_claim_designations(
                args.claims, args.claim_designations)
        except (OSError, ValueError) as exc:
            print(f"validate_shotlist: cannot use the "
                  f"claim designations "
                  f"{args.claim_designations}: {exc} — "
                  f"failing closed")
            v.add(f"cannot use the claim designations "
                  f"{args.claim_designations}: {exc}",
                  check_id='validator.input_load')
            return 1
    if args.claims and _ep_num is not None and \
            _ep_num >= CLAIM_DESIGNATED_FROM_EPISODE \
            and _claims_designated is None:
        # Round-3 fix 1: from episode 15 the binding
        # runs in designated mode; a packet with neither
        # a claim_value column nor a designations
        # sidecar cannot run it — INCOMPLETE, never a
        # silent whole-row fallback.
        v.add_incomplete(
            "claims-value binding (round-3 fix 1) "
            "cannot run in designated mode: the claim "
            "ledger carries no claim_value column and "
            "no designations sidecar was supplied, so "
            "no row designates the value(s) it binds", check_id='validator.claim_value_binding')
    # Root-fix batch 2, item 2: the banned-claims list, when
    # supplied, is Gate 1 evidence — unreadable fails closed.
    _banned = None
    _banned_refutations = None
    if args.banned:
        try:
            _banned, _banned_refutations = \
                load_banned_claims(args.banned)
        except (OSError, ValueError) as exc:
            print(f"validate_shotlist: cannot read the "
                  f"banned-claims file {args.banned}: {exc} "
                  f"— failing closed (root-fix batch 2, "
                  f"item 2)")
            v.add(f"cannot read the banned-claims file "
                  f"{args.banned}: {exc}",
                  check_id='validator.input_load')
            return 1
    elif _ep_num is not None and _ep_num >= \
            BANNED_RECORDS_FROM_EPISODE:
        # Round-3 (P2b root): the scan's absence was
        # silent — E14's packet carries no banned-claims
        # file and its preflights never ran the scan at
        # all, while the batch-2 record claimed a
        # packet-level binding. From episode 15 a missing
        # banned file is INCOMPLETE, never a quiet skip.
        v.add_incomplete(
            "banned-claims scan (root-fix batch 2, item 2) "
            "did not run: no --banned file was supplied, "
            "so no on-screen text was verified against "
            "the episode's Gate 1 banned list", check_id='validator.banned_claims_scan')
    lim_t = limits["templates"]
    # Lab template-fix (fix-design v2, Stage 2): successor
    # names resolve their limits from their original's entry —
    # limits.json is not edited mid-programme (A15).
    for _succ, _base in SUCCESSOR_BASE.items():
        if _base in lim_t and _succ not in lim_t:
            lim_t[_succ] = lim_t[_base]
    lim_g = limits["global"]
    cues = {s["id"]: s for s in cues_doc["spans"]}
    # v2.9 (harvest-7 audit-5 A-F4): A3's reference used to be
    # the cues file itself, so co-mutating a cue and its shot
    # passed by construction. When the sealed narration is
    # supplied, every cue's text must reproduce it, in order.
    if args.narration:
        v.ran('validator.narration_binding')
        narr = " ".join(
            Path(args.narration).read_text().split())
        cursor = 0
        for span in cues_doc["spans"]:
            t = " ".join((span.get("text") or "").split())
            if not t:
                continue
            i = narr.find(t, cursor)
            if i < 0:
                v.add(f"cues: span {span.get('id')} text is not "
                      f"found, in order, in the sealed narration "
                      f"— the cues file is not a faithful copy "
                      f"of the narration it was authored from "
                      f"(v2.9, harvest-7 audit-5 A-F4)", check_id='validator.narration_binding')
            else:
                cursor = i + len(t)
    else:
        # v2.11 (Class M1, F-31): without --narration the A-F4
        # cue-binding check cannot run. At v2.10 the run still
        # reported PASS — and its PASS line claimed the text
        # had been checked against the locked narration. The
        # check that did not run is now an INCOMPLETE: the run
        # exits non-zero and never prints PASS.
        v.add_incomplete(
            "narration fidelity (A-F4) did not run: "
            "--narration was not supplied, so the cues are "
            "unverified against the sealed narration "
            "(v2.11, Class M1, F-31)", check_id='validator.narration_binding')
    shots = shotlist.get("shots", [])
    if not shots:
        # v2.11 (Class M1, F-32): an empty shotlist gives every
        # per-shot check nothing to measure — INCOMPLETE,
        # never a vacuous pass.
        v.add_incomplete(
            "the shotlist carries no shots — no per-shot "
            "check measured anything (v2.11, Class M1, F-32)", check_id='validator.input_load')

    # Structural pre-check (v2.6, red-team G6): the coverage
    # and per-shot loops index the timing keys directly; a
    # shot missing one (the fuzzer's missing_start) died as a
    # raw KeyError. Name the defect, exclude the shot, and let
    # every other check run — its cues then honestly report as
    # uncovered.
    if not isinstance(shots, list):
        v.add("shotlist 'shots' is not a list", check_id='validator.template_caps_totals')
        shots = []
    well_formed = []
    for i, s in enumerate(shots):
        label = s.get("shot_id") if isinstance(s, dict) else None
        if not isinstance(label, str):
            label = f"shots[{i}]"
        if not isinstance(s, dict):
            v.add(f"{label}: shot is not an object", check_id='validator.input_load')
            continue
        bad = [k for k in ("start", "end", "duration_s")
               if not isinstance(s.get(k), (int, float))
               or isinstance(s.get(k), bool)]
        if bad:
            v.add(f"{label}: shot timing field(s) "
                  f"{', '.join(bad)} missing or not a number", check_id='validator.input_load')
            continue
        well_formed.append(s)
    shots = well_formed

    # ---- E13+ BarChart ban (v2.12 chart admission; owner ruling
    # recorded at E12 Gate 5 and in the E13 topic prep) ----
    # The frozen BarChart's flat full-rectangle slabs are banned
    # from Episode 13 onward. Scoped by the shotlist's OWN declared
    # episode identity ("episode": "e13-eo-6102" — every production
    # shotlist carries the field): the numeric prefix decides, so
    # E14 and later are covered by construction and no hardcoded
    # episode list exists to drift or be escaped. A shotlist whose
    # episode field is absent or carries no number is legacy or
    # fixture data (sealed pre-E13 shotlists, the synthetic test
    # fixtures) and the ban does not reach it. Exact template name
    # only: 'AnimatedLineChart' is a different template and is
    # never caught by this ban.
    _ep_raw = shotlist.get("episode")
    # _ep_num was computed once, at the top of the run,
    # as the ENGAGED identity (round-3 fix 4): the shot
    # ids' number when the declared field contradicts or
    # cannot establish it.
    if _ep_num is not None and _ep_num >= BARCHART_BAN_FROM_EPISODE:
        for s in shots:
            if s.get("template") == "BarChart":
                v.add(f"{s.get('shot_id')}: BarChart is banned from Episode 2 onward "
                      f"(this shotlist declares episode {_ep_raw!r}) — the frozen "
                      f"BarChart's flat slabs carry no comparison; use AnimatedLineChart, "
                      f"the documents themselves, or number cards (v2.12)", check_id='validator.barchart_ban_superseded')

    # ---- Lab template-fix programme, Stage 1 (fix-design v2):
    # A3 superseded refusals (beside the BarChart ban, same
    # episode scoping), A1/A2/A12 mechanism bindings, A4 display
    # precision, A10 mandatory-by-condition, the S6 gate, and
    # the A7 dual-resolution envelope. The word-sync late
    # tolerance comes from the loaded deliverable spec — the
    # ONE tolerance the word-sync machinery already uses.
    with v.check('validator.barchart_ban_superseded'):
        check_superseded(v, shots, _ep_num, SUPERSEDED_TEMPLATES)
    with v.check('validator.template_contracts'):
        check_motion_mix(v, shots, _ep_num)
        # Phase 2A: template diversity, hard from episode 3
        # (E01-E02 sealed, never re-judged).
        check_template_diversity(
            v, shots, _ep_num,
            numeric_evidence=numeric_claim_evidence(
                shots, cues, _claims_designated))
        # Owner 2026-12-29: hard pre-render cinematic floor from
        # CINEMATIC_FLOOR_FROM_EPISODE (closed episodes never
        # re-judged).
        check_cinematic_floor(v, shots, _ep_num)
        # Owner 2026-12-30: positive visual spec — pacing gaps,
        # animated opening, document format (S23 amendment),
        # from VISUAL_SPEC_FROM_EPISODE.
        check_visual_pacing(v, shots, _ep_num)
        check_document_format(v, shots, _ep_num,
                              pool_assets=pool.get("assets", {}))
    with v.check('validator.motion_checklist'):
        _director = shotlist.get("director_pass")
        if _director is None:
            # direction.json: packet build/, written after
            # voice, before shotlist (no new station).
            for _cand in (
                    Path(args.shotlist).parent / "build"
                    / "direction.json",
                    Path(args.shotlist).parent
                    / "direction.json"):
                if _cand.exists():
                    try:
                        _director = json.loads(
                            _cand.read_text(encoding="utf-8"))
                    except ValueError:
                        _director = None
                    break
        if _director is None:
            _dp = Path(args.shotlist).parent / "director-pass.md"
            if _dp.exists():
                _director = _dp.read_text(
                    encoding="utf-8", errors="replace")
        _voice_rows = None
        for _cand in (
                Path(args.shotlist).parent / "build"
                / "tts-journal.jsonl",
                Path(args.shotlist).parent / "build"
                / "voice" / "tts-journal.jsonl",
                Path(args.shotlist).parent
                / "tts-journal.jsonl"):
            if _cand.exists():
                _voice_rows = []
                for _ln in _cand.read_text(
                        encoding="utf-8",
                        errors="replace").splitlines():
                    if _ln.strip():
                        try:
                            _voice_rows.append(
                                json.loads(_ln))
                        except ValueError:
                            pass
                break
        if _ep_num is not None and \
                _ep_num >= MOTION_MIX_FROM_EPISODE and \
                _voice_rows is None:
            _voice_rows = []  # fail closed: no voice record
        check_direction(v, shots, _ep_num, _director,
                            voice_rows=_voice_rows,
                            pool=pool)
        _vo_seam = None
        _seam_seen = False
        for _cand in (Path(args.shotlist).parent / "build"
                      / "vo-seam.json",
                      Path(args.shotlist).parent / "vo-seam.json"):
            if _cand.exists():
                _seam_seen = True
                try:
                    _vo_seam = json.loads(
                        _cand.read_text(encoding="utf-8"))
                except ValueError:
                    _vo_seam = None
                break
        check_voice_seam(v, _ep_num, _voice_rows, _vo_seam, _seam_seen)
        # Alignment for the owner-viewing sync gates:
        # explicit --alignment wins; else the packet's
        # narration-alignment.json beside the shotlist.
        # From E21 a missing/unusable alignment is
        # INCOMPLETE — sync judged against self-reported
        # onsets alone is the defect round 2 deletes.
        _alignment = None
        _align_p = args.alignment or str(
            Path(args.shotlist).resolve().parent
            / "narration-alignment.json")
        if Path(_align_p).is_file():
            try:
                _alignment = json.loads(
                    Path(_align_p).read_text(
                        encoding="utf-8"))
            except (OSError, ValueError):
                _alignment = None
        if _ep_num is not None \
                and _ep_num >= MOTION_MIX_FROM_EPISODE \
                and not _alignment_tokens(_alignment):
            v.add_incomplete(
                "owner-viewing sync gates did not run: no "
                "usable narration alignment (--alignment or "
                "narration-alignment.json beside the "
                "shotlist), so number/diagram/chart element "
                "sync cannot be cross-checked against spoken "
                "onsets", check_id='validator.motion_checklist')
        check_owner_viewing(
            v, shots, _ep_num, alignment=_alignment,
            cues=cues, designated=_claims_designated,
            pool=pool)
    _late_tol = (_spec.get("word_sync") or {}).get(
        "late_tolerance_s", 0.2)
    _seen_anchors = {}
    _n_claim_bound = 0
    for s in shots:
        with v.check('validator.mechanism_bindings'):
            check_mechanism_bindings(v, s, cues, _late_tol,
                                     _seen_anchors)
        with v.check('validator.display_precision'):
            check_display_precision(v, s)
        with v.check('validator.mandatory_by_condition'):
            check_mandatory_by_condition(v, s, cues)
        with v.check('validator.s6_plate_over_numeric'):
            check_s6_gate(
                v, s, pool,
                synthetic=(pool.get("synthetic") is True
                           and _ep_num is None))
        with v.check('validator.claim_value_binding'):
            _n_claim_bound += check_claim_bindings(
                v, s, _claims_ledger,
                designated=_claims_designated,
                status=_claims_status,
                superseded=_claims_superseded,
                episode_num=_ep_num,
                qualifiers=_claims_qualifiers)
        if _ep_num is not None and _ep_num >= \
                CLAIM_COVERAGE_FROM_EPISODE:
            with v.check('validator.claim_coverage'):
                check_claim_coverage(v, s)
    if _ep_num is None and _n_claim_bound \
            and _claims_ledger is not None:
        # WS3: a missing episode identity ABORTS — claim
        # coverage keys on the identity and must not switch
        # off silently on claim-bound data judged against
        # a real ledger. (The episode-less edge-grid shape
        # — claim ids as grammar data, no ledger in
        # existence — keeps its recorded convention; its
        # claim_coverage verdict reads NOT_APPLICABLE,
        # never silently absent.)
        v.add_incomplete(
            "episode identity is missing: "
            f"{_n_claim_bound} element(s) carry claim ids "
            "but the shotlist declares no episode identity, "
            "so claim coverage and licence completeness "
            "cannot engage (WS3 honest producer)",
            check_id='validator.episode_identity')
    if _claims_ledger is None and not _n_claim_bound:
        # Seventh verdict B: a core check does not read
        # NOT_APPLICABLE over episode-shaped data merely
        # because no claim ids were declared — a $100
        # with no claim behind it is exactly the defect.
        # NA survives only for the lab shape (synthetic
        # pool, no identity, no ledger — nothing
        # episode-scoped exists to bind) and an empty
        # shotlist.
        if shots and not _lab_shape:
            v.add_incomplete(
                "claim-value binding did not run: no "
                "claim ledger was supplied and no element "
                "carries a claim id, so on-screen values "
                "bind nothing", check_id='validator.claim_value_binding')
            v.not_applicable('validator.duplicate_claim_ids')
        else:
            v.not_applicable('validator.claim_value_binding')
            v.not_applicable('validator.duplicate_claim_ids')
    if _ep_num is None or _ep_num < CLAIM_COVERAGE_FROM_EPISODE:
        v.not_applicable('validator.claim_coverage')
    if _claims_ledger is None and _n_claim_bound \
            and _ep_num is not None:
        # The A-F4/F-31 discipline, applied to claim bindings
        # on EPISODE data: elements carry claim ids and the
        # check that binds them to the ledger did not run —
        # INCOMPLETE, never a pass. Scoped to shotlists that
        # declare an episode identity (the BarChart-ban
        # scoping): the edge grid's and the lab's fixture
        # shotlists carry claim ids as GRAMMAR data for the
        # template envelope, with no episode ledger in
        # existence to bind against — the first landing's
        # unscoped INCOMPLETE failed every AnimatedLineChart
        # grid case in CI (post-mortem in the fix commit).
        # Whenever a ledger IS supplied, the binding itself
        # runs on every shotlist, episode or not.
        v.add_incomplete(
            f"claims-value binding (root-fix batch 2, item 1) "
            f"did not run: {_n_claim_bound} element(s) carry "
            f"claim ids but --claims was not supplied, so no "
            f"plotted value was verified against the claim "
            f"ledger", check_id='validator.claim_value_binding')
    if _banned is not None:
        # Item 2 scan sources: the sealed narration (the
        # whitespace-joined copy the A-F4 binding already
        # verified the cues against), the cue texts, and
        # every string in every shot's props.
        _sources = []
        _narr_text = None
        if args.narration:
            _narr_text = Path(args.narration).read_text(
                encoding="utf-8")
            _sources.append(("narration", _narr_text))
        for _cid, _span in cues.items():
            if _span.get("text"):
                _sources.append((f"cue {_cid}",
                                 _span["text"]))
        for s in shots:
            _strings = []
            _prop_strings(s.get("props") or {}, _strings)
            for _t in _strings:
                _sources.append((s.get("shot_id") or "shot",
                                 _t))
            if _strings:
                # Round-3 P10: the shot's displayed text
                # as ONE string — value and label joined
                # as rendered — so a banned phrase split
                # across the card's fields is seen whole.
                _sources.append((
                    f"{s.get('shot_id') or 'shot'} "
                    f"(displayed, joined)",
                    " ".join(_strings)))
                # Verification round 2, item 8iii: the
                # key-order join alone let a value-first
                # card escape — 'RESERVE' + '$65,000,000'
                # never forms '$65 million reserve', and a
                # NumberCard rendering value before label
                # escapes 'Dow fell 24%'. The fields are
                # scanned in BOTH orders: the JSON key
                # order and its reverse (the value/label
                # swap the template's visual order may
                # use).
                _sources.append((
                    f"{s.get('shot_id') or 'shot'} "
                    f"(displayed, joined, swapped)",
                    " ".join(reversed(_strings))))
        with v.check('validator.banned_claims_scan'):
            check_banned_claims(
                v, _sources, _banned,
                refutations=_banned_refutations,
                episode_num=_ep_num,
                narration_text=_narr_text,
                # Round 8 (re-attack 3, I4): the position map
                # the record-mode excuse binds — the cue
                # stream in order and each shot's cue ids, so
                # a covered occurrence excuses only the cue
                # that carries it and the shots bound to that
                # cue, never an identical twin elsewhere.
                cue_texts=[(_cid, _span["text"])
                           for _cid, _span in cues.items()
                           if _span.get("text")],
                shot_cues={_s.get("shot_id"): _shot_cue_ids(_s)
                           for _s in shots
                           if _s.get("shot_id")})
    if _banned is None and not (_ep_num is not None and _ep_num
                                >= BANNED_RECORDS_FROM_EPISODE):
        v.not_applicable('validator.banned_claims_scan')
    with v.check('validator.dual_resolution'):
        check_dual_resolution(v, args.shotlist, shots)
    v.ran('validator.narration_coverage_tiling')
    v.ran('validator.duplicate_unknown_references')

    # Stability build: the contract set must cover every template
    # the format knows — a template added to limits.json without
    # a contract is an untested envelope by definition.
    _contract_templates = set((contracts.get("templates") or {}))
    if set(lim_t) - _contract_templates:
        v.add(f"contracts: src/contracts.json declares no contract "
              f"for template(s) "
              f"{sorted(set(lim_t) - _contract_templates)} — every "
              f"template in limits.json must carry a tested "
              f"envelope (stability build)", check_id='validator.template_contracts')

    ids = [s.get("shot_id") for s in shots]
    if len(ids) != len(set(ids)):
        v.add("duplicate shot_id in shot list", check_id='validator.duplicate_unknown_references')

    # ---- narration coverage + tiling ----
    # A cue is covered exactly once; consecutive shots sharing a cue_id
    # must tile the cue's span exactly (no overlap, no gap) — that is how
    # the final cue carries its EndCard split.
    cue_segments = {}
    group_covered = set()
    prev_end = None
    cue_order = list(cues.keys())
    # v2.7 Group F (adopted from the E9 fix-batch amendment bf71f1c,
    # task/e9-topic): the LAST shot may instead be a SILENT EndCard —
    # template EndCard, declaring no cues, starting where the final
    # cue's coverage ends. Every other cue-less shot still fails, and
    # every cue must still be covered by the narrated shots. Rationale:
    # the pre-amendment coverage rule made a silent end card
    # unrepresentable, which forced episodes to bind closing narration
    # onto the EndCard itself (E9 fix batch defect 1). The card's own
    # checks (last position, single EndCard, D6 window/hold, static
    # first frame) are unaffected and still apply. Decision recorded
    # in docs/DECISIONS.md (v2.7 Group F: ADOPT).
    for s in shots:
        nar = s.get("narration") or {}
        cue_ids = nar.get("cue_ids") or ([nar["cue_id"]] if nar.get("cue_id") else [])
        silent_endcard = (not cue_ids and s.get("template") == "EndCard"
                          and s is shots[-1])
        if not silent_endcard and (not cue_ids or any(c not in cues for c in cue_ids)):
            v.add(f"{s.get('shot_id')}: unknown cue_id(s) {cue_ids}", check_id='validator.duplicate_unknown_references')
            continue
        if len(cue_ids) > 1:
            # a merged shot: must span exactly from the first cue's start
            # to the last cue's end, over consecutive cues
            idxs = [cue_order.index(c) for c in cue_ids]
            if idxs != list(range(idxs[0], idxs[0] + len(idxs))):
                v.add(f"{s['shot_id']}: cue_ids {cue_ids} are not consecutive", check_id='validator.narration_coverage_tiling')
            _last = cues[cue_ids[-1]]
            _split_end = (_last["span_start"] - 0.02 <= s["end"]
                          < _last["span_end"] - 0.02)
            _first = cues[cue_ids[0]]
            _split_start = (_first["span_start"] + 0.02 < s["start"]
                            <= _first["span_end"] + 0.02)
            if not (abs(s["start"] - _first["span_start"]) <= 0.02
                    or _split_start) or \
                    not (abs(s["end"] - _last["span_end"]) <= 0.02
                         or _split_end):
                v.add(f"{s['shot_id']}: merged shot does not span its cues exactly", check_id='validator.narration_coverage_tiling')
            # Per-cue span sanity (v2.7, harvest-5 F1/F2): the outer
            # span check alone let a zero-length cue (span (6,6)) and
            # an inverted intermediate cue (9,5) pass inside a merged
            # shot — the merged branch never looked at the individual
            # spans it tiles over. Every cue must have a positive
            # span, and the spans must tile in order (each cue starts
            # where the previous one ended, within the tiling
            # tolerance the coverage check uses).
            for j, cid in enumerate(cue_ids):
                cspan = cues[cid]
                if not cspan["span_start"] < cspan["span_end"]:
                    v.add(f"{s['shot_id']}: merged cue {cid} has a "
                          f"non-positive span [{cspan['span_start']}, "
                          f"{cspan['span_end']}) — a merged shot tiles "
                          f"over real cue spans only (v2.7, harvest-5 F1/F2)", check_id='validator.narration_coverage_tiling')
                if j:
                    prev = cues[cue_ids[j - 1]]
                    if abs(cspan["span_start"] - prev["span_end"]) > 0.02:
                        v.add(f"{s['shot_id']}: merged cues do not tile "
                              f"in order — cue {cid} starts "
                              f"{cspan['span_start']} but cue "
                              f"{cue_ids[j - 1]} ends {prev['span_end']} "
                              f"(v2.7, harvest-5 F1/F2)", check_id='validator.narration_coverage_tiling')
            group_covered.update(cue_ids)
        elif cue_ids:
            cue = cues[cue_ids[0]]
            if s["start"] < cue["span_start"] - 0.02 or s["end"] > cue["span_end"] + 0.02:
                v.add(f"{s['shot_id']}: shot [{s['start']}, {s['end']}) lies outside cue span "
                      f"[{cue['span_start']}, {cue['span_end']})", check_id='validator.narration_coverage_tiling')
            cue_segments.setdefault(cue_ids[0], []).append((s["start"], s["end"]))
        if prev_end is not None and abs(s["start"] - prev_end) > 0.02:
            v.add(f"{s['shot_id']}: timeline gap/overlap — starts {s['start']} after previous end {prev_end}", check_id='validator.narration_coverage_tiling')
        prev_end = s["end"]
        if abs(s["duration_s"] - (s["end"] - s["start"])) > 0.02:
            v.add(f"{s['shot_id']}: duration_s != end-start", check_id='validator.narration_coverage_tiling')
    for cue_id, cue in cues.items():
        if cue_id in group_covered:
            continue
        segs = sorted(cue_segments.get(cue_id, []))
        if not segs:
            v.add(f"narration coverage broken: cue {cue_id} is not covered by any shot", check_id='validator.narration_coverage_tiling')
            continue
        tiles = (abs(segs[0][0] - cue["span_start"]) <= 0.02
                 and abs(segs[-1][1] - cue["span_end"]) <= 0.02
                 and all(abs(segs[i][1] - segs[i + 1][0]) <= 0.02 for i in range(len(segs) - 1)))
        if not tiles:
            v.add(f"narration coverage broken: cue {cue_id} segments {segs} do not tile "
                  f"[{cue['span_start']}, {cue['span_end']}) exactly", check_id='validator.narration_coverage_tiling')

    # Phase 2B: from episode 3 (E01-E02 sealed) the silent
    # EndCard is MANDATORY — last shot, no cue_ids on any
    # EndCard, starting >= 0.8 s after the last spoken word of
    # the sealed alignment (check_silent_endcard).
    check_silent_endcard(v, shots, _ep_num, alignment=_alignment)

    # Owner 2026-12-30: positive visual allowlist (typed
    # templates) from VISUAL_ALLOWLIST_FROM_EPISODE; photo quality
    # and pacing are judged once, by check_hero_photo_quality and
    # check_visual_pacing.
    check_visual_allowlist(v, shots, _ep_num,
                           pool_assets=pool.get("assets", {}))

    # E03 visual-defect gates (owner order 2026-12-26): asset
    # clones, 1-bit/xerox scans, dummy MapShot paths, internal
    # credit leaks / RECAP titles / duplicate AreaCompare.
    check_visual_defects(v, shots, _ep_num,
                         pool_assets=pool.get("assets", {}),
                         assets_dir=args.assets_dir)
    check_hero_photo_quality(v, shots, _ep_num,
                             pool_assets=pool.get("assets", {}),
                             assets_dir=args.assets_dir)
    # Hero Object PR #2 (owner 2026-12-30): a staged HeroObject
    # cross_section accumulates across its appearances.
    with v.check('validator.template_caps_totals'):
        check_hero_section_stages(v, shots)
    # Broadcast standard (owner order 2026-12-31) from
    # BROADCAST_STANDARD_FROM_EPISODE: structured copy, polarity,
    # accurate charts, orientation lock, hero anchors, and the
    # generic-metaphor table (closed episodes never re-judged).
    with v.check('validator.text_fidelity'):
        check_authored_copy(v, shots, _ep_num)
        check_copy_polarity(v, shots, _ep_num)
    with v.check('validator.template_contracts'):
        check_chart_quantities(v, shots, _ep_num)
        check_spatial_orientation(v, shotlist, shots, _ep_num)
        check_hero_anchors(v, shots, _ep_num,
                           pool_assets=pool.get("assets", {}))
    with v.check('validator.asset_binding_audit'):
        check_generic_metaphors(v, shots, _ep_num,
                                pool_assets=pool.get("assets", {}))
    # E10 delta fixes (owner order 2026-12-31, second PR): tick/unit
    # order, slope = time, distinct bars, centred waffle, copy checks,
    # archival reuse cap, readable source excerpt.
    with v.check('validator.text_fidelity'):
        check_copy_quality(v, shots, _ep_num)
    with v.check('validator.template_contracts'):
        check_axis_unit_order(v, shots, _ep_num)
        check_slope_time(v, shots, _ep_num)
        check_duplicate_bars(v, shots, _ep_num)
        check_single_chart_centered(v, shots, _ep_num)
        check_source_excerpt(v, shots, _ep_num)
        check_chart_fatigue(v, shots, _ep_num)
    with v.check('validator.docpage_band_derivation'):
        check_text_locked_highlights(v, shots, _ep_num,
                                     base_dir=Path(args.shotlist).parent)
    with v.check('validator.asset_binding_audit'):
        check_archival_reuse(v, shots, _ep_num,
                             pool_assets=pool.get("assets", {}))

    # ---- v2.7 A3: build-time text fidelity (statements/quotes
    # vs the locked narration; see check_text_fidelity) ----
    extra_adj = {}
    if args.fidelity_adjudications:
        extra_adj = json.loads(
            Path(args.fidelity_adjudications).read_text())
    with v.check('validator.text_fidelity'):
        fidelity_stats = check_text_fidelity(v, shots, cues, extra_adj)

    # ---- per-shot template / asset / text checks ----
    used_assets = {}
    endcards = 0
    prev_doc = None  # (shot_id, effective camera move) when the
    # previous shot in the list was a DocPage — the adjacency rule
    # below compares against it.
    for idx, s in enumerate(shots):
        sid = s.get("shot_id")
        tpl = s.get("template")
        if tpl not in lim_t:
            v.add(f"{sid}: unknown template {tpl}", check_id='validator.template_contracts')
            continue
        dur = s["duration_s"]
        props = s.get("props") or {}
        # DocPage camera-move adjacency (post-E8 fix build; owner
        # amendment 2026-11-24): two ADJACENT document shots may
        # not declare the same camera move — back-to-back sameness
        # is what tired the eye in E7/E8, where every page only
        # pushed in. An undeclared camera_move IS a push-in (the
        # library default), so two undeclared neighbours fail too.
        # Any non-DocPage shot between two pages breaks adjacency.
        if tpl == "DocPage":
            move = props.get("camera_move") or "push-in"
            if prev_doc is not None and prev_doc[1] == move:
                v.add(f"{sid}: DocPage camera move '{move}' repeats the adjacent "
                      f"previous document shot {prev_doc[0]} — consecutive document "
                      f"shots must vary the camera move (owner amendment 2026-11-24; "
                      f"docs/DECISIONS.md)", check_id='validator.camera_limits')
            prev_doc = (sid, move)
        else:
            prev_doc = None
        # Stability build: the template contract (required
        # fields / props / focal) is checked for every shot.
        with v.check('validator.template_contracts'):
            v.ran('focal_face.contract_focal_required')
            check_contract_fields(v, s, sid, tpl, props, contracts)
        asset_id = s.get("asset_id")
        if tpl in ASSET_REQUIRED and not asset_id:
            v.add(f"{sid}: {tpl} requires an asset", check_id='validator.asset_existence')
        # credit-fit: the credit text is on-screen content
        credit = s.get("credit") or ""
        for bad in CREDIT_DENYLIST:
            if bad in credit.lower():
                v.add(f"{sid}: credit {credit!r} names an unrelated modern institution "
                      f"({bad!r}) — credit-fit rule (iteration -02)", check_id='validator.credit_checks')
        # Format v2.0 (flaw F6): credit TEXT defects that shipped
        # on E6 — a production note rendered as a credit, a raw
        # Wikimedia category string, an HTML entity pasted into
        # the string — fail here by shape, before the pool binding
        # below compares the string itself.
        if "generated in-house" in credit.lower():
            v.add(f"{sid}: credit {credit!r} is a production note, not a credit — "
                  f"name the source or the channel (format v2.0)", check_id='validator.credit_checks')
        if credit.lower().startswith("category:"):
            v.add(f"{sid}: credit {credit!r} is a raw category string, not a credit (format v2.0)", check_id='validator.credit_checks')
        if "&amp;" in credit or "&#" in credit:
            v.add(f"{sid}: credit {credit!r} contains an HTML entity — credits are "
                  f"plain text bound to the pool record (format v2.0)", check_id='validator.credit_checks')
        # Format v2.0 (flaw F6a): a chart's credit names its DATA
        # SOURCE and renders from props.source; a chart shot
        # carries no free-text credit at all.
        if tpl in CHART_TEMPLATES:
            if credit:
                v.add(f"{sid}: chart shots carry no free-text credit — the credit "
                      f"renders from props.source, the data source (format v2.0)", check_id='validator.credit_checks')
            src = (props.get("source") or "").strip()
            if not src:
                v.add(f"{sid}: chart template requires props.source — the data "
                      f"source the on-screen credit names (format v2.0)", check_id='validator.credit_checks')
            elif "generated in-house" in src.lower():
                v.add(f"{sid}: chart source {src!r} names no data source — "
                      f"'generated in-house' is a production note (format v2.0)", check_id='validator.credit_checks')
        entry = None
        if asset_id:
            if asset_id in used_assets:
                v.add(f"{sid}: asset {asset_id} already used by {used_assets[asset_id]} (no-repeat rule)", check_id='validator.asset_existence')
            used_assets[asset_id] = sid
            entry = pool.get("assets", {}).get(asset_id)
            if entry is None:
                v.add(f"{sid}: asset {asset_id} not in pool manifest", check_id='validator.asset_existence')
            else:
                if entry.get("verdict") != "PASS":
                    v.add(f"{sid}: asset {asset_id} verdict is {entry.get('verdict')}, not PASS", check_id='validator.asset_existence')
                if args.assets_dir:
                    f = Path(args.assets_dir) / entry.get("file", "")
                    if not f.exists():
                        v.add(f"{sid}: asset file missing on disk: {f}", check_id='validator.asset_existence')
                if tpl in REAL_BACKING_REQUIRED:
                    if (entry.get("license") or "").strip().lower() == "generated in-house":
                        v.add(f"{sid}: {tpl} backing {asset_id} is a generated matte — "
                              f"a real photo/document is required (black-screen rule)", check_id='validator.real_backing_rule')
                    if not (entry.get("narration_line") or "").strip():
                        v.add(f"{sid}: {tpl} backing {asset_id} has no pool narration_line — "
                              f"the per-line fit must be recorded (asset-fit rule)", check_id='validator.real_backing_rule')
                # Credit binding (format v2.0, flaw F6b): a credited
                # shot's credit must EQUAL the pool entry's recorded
                # credit for its asset. The pool credit is written
                # once, at sourcing, from the verified source page;
                # the shotlist credit is a copy, and a copy that
                # drifts — truncated paste, scraped fragment,
                # wrong-entity string — fails here instead of
                # reaching the screen.
                if tpl not in CHART_TEMPLATES and credit:
                    pc = entry.get("credit")
                    if not pc:
                        v.add(f"{sid}: pool entry {asset_id} records no credit — the "
                              f"on-screen credit is bound to the pool record; write it "
                              f"once at sourcing (format v2.0)", check_id='validator.credit_checks')
                    elif credit != pc:
                        v.add(f"{sid}: credit {credit!r} does not match the pool record "
                              f"{pc!r} for {asset_id} — credits are bound to the pool "
                              f"(format v2.0)", check_id='validator.credit_checks')
                # Document-content policy (format v2.0, flaw F4):
                # an asset the identity audit classed as document
                # content (a page or note whose text IS the visual)
                # shown in any template other than DocPage must
                # declare props.band_none with the reason — the
                # DocPage declaration discipline, extended to
                # document-class assets everywhere.
                if entry.get("content_class") == "document" and tpl != "DocPage":
                    if not (props.get("band_none") or "").strip():
                        v.add(f"{sid}: asset {asset_id} is document-class content shown "
                              f"in {tpl} with no highlight declaration — declare "
                              f"props.band_none with the reason, or present the page "
                              f"as a DocPage with a band (format v2.0)", check_id='validator.document_content_policy')
                # Root-fix build (2026-11-23), Stage A(c)+(d): the
                # asset-binding audit and the focal/face geometry.
                _nar = s.get("narration") or {}
                _cue_ids = _nar.get("cue_ids") or ([_nar["cue_id"]] if _nar.get("cue_id") else [])
                with v.check('validator.asset_binding_audit'):
                    check_asset_binding(v, sid, tpl, props, entry, _cue_ids, cues,
                                        synthetic=(pool.get("synthetic") is True
                                       and _ep_num is None))
                with v.check('focal_face.face_in_frame'):
                    v.ran('focal_face.focal_range_shape')
                    v.ran('focal_face.mapshot_dead_focal')
                    v.ran('focal_face.face_box_shape')
                    v.ran('focal_face.focal_face_proximity')
                    v.ran('focal_face.eye_top_containment')
                    check_focal_face(
                        v, sid, tpl, props, entry,
                        args.assets_dir,
                        synthetic=(pool.get("synthetic")
                                   is True
                                   and _ep_num is None))
                with v.check('validator.contract_aspect_envelope'):
                    check_contract_aspect(v, sid, tpl, props, entry,
                                          contracts, args.assets_dir,
                                          synthetic=(pool.get("synthetic") is True
                                       and _ep_num is None))
                # Post-E8 fix build: the scoped face-box mandate
                # for photo-subject assets (synthesis decision 5).
                with v.check('focal_face.scoped_face_box_mandate'):
                    v.ran('focal_face.face_box_shape_mandate')
                    check_face_record(v, sid, asset_id, entry)
        # Root-fix build (2026-11-23), Stage A(b): every rendered
        # string is deny-listed before any render.
        with v.check('validator.rendered_string_audit'):
            check_rendered_strings(v, sid, props)
        # v2.6 (red-team G3): the value<->valueText formatter
        # binding, checked here as the builder checks it.
        with v.check('validator.value_valuetext_binding'):
            check_value_text_binding(v, sid, props)
        L = lim_t[tpl]
        cam = props.get("camera")
        if cam:
            for k in ("scaleFrom", "scaleTo"):
                if not isinstance(cam.get(k), (int, float)) or not (1.0 <= cam[k] <= 1.4):
                    v.add(f"{sid}: camera.{k} must be within [1.0, 1.4]", check_id='validator.camera_limits')
            for k in ("txFrom", "txTo", "tyFrom", "tyTo"):
                if cam.get(k) is not None and not (-10 <= cam[k] <= 10):
                    v.add(f"{sid}: camera.{k} must stay within +/-10% of frame width", check_id='validator.camera_limits')
        if tpl == "PhotoFull":
            cap = props.get("caption")
            if cap:
                if isinstance(cap.get("text"), str) and len(cap["text"]) > L["caption_max_chars"]:
                    v.add(f"{sid}: caption over {L['caption_max_chars']} chars", check_id='validator.template_caps_totals')
                check_window(v, sid, "caption", cap, dur, lim_g)
        elif tpl == "PhotoCard":
            card = props.get("card") or {}
            if isinstance(card.get("title"), str) and len(card["title"]) > L["title_max_chars"]:
                v.add(f"{sid}: card title over {L['title_max_chars']} chars", check_id='validator.template_caps_totals')
            if isinstance(card.get("subline"), str) and len(card["subline"]) > L["subline_max_chars"]:
                v.add(f"{sid}: card subline over {L['subline_max_chars']} chars", check_id='validator.template_caps_totals')
            if card.get("anchor", "bottom") not in ("bottom", "top"):
                v.add(f"{sid}: card.anchor must be 'bottom' or 'top'", check_id='validator.template_caps_totals')
            if card.get("side") not in (None, "left", "right"):
                v.add(f"{sid}: card.side must be 'left' or 'right'", check_id='validator.template_caps_totals')
            check_window(v, sid, "card", {"text": card.get("title", ""), "reveal": card.get("reveal"), "out": card.get("out")}, dur, lim_g)
            # G2 (v2.6): the PhotoCard subline rides the card's
            # window as its own element (layout: card-subline)
            # and window_gates audits its hold — bind it here
            # too, with the same absent/empty-is-legal rule as
            # the EndCard subline.
            sub = card.get("subline")
            if sub is not None:
                if not isinstance(sub, str) \
                        or (sub != "" and not sub.strip()):
                    v.add(f"{sid}: card-subline missing text", check_id='validator.template_caps_totals')
                elif sub.strip():
                    check_window(v, sid, "card-subline",
                                 {"text": sub,
                                  "reveal": card.get("reveal"),
                                  "out": card.get("out")}, dur, lim_g)
        elif tpl == "DocPage":
            cap = props.get("caption")
            if cap:
                if isinstance(cap.get("text"), str) and len(cap["text"]) > L["caption_max_chars"]:
                    v.add(f"{sid}: doc caption over {L['caption_max_chars']} chars", check_id='validator.template_caps_totals')
                check_window(v, sid, "caption", cap, dur, lim_g)
            # The crop is read before the band (v2.9, item 1;
            # v2.11 Class I): the band derivation's view is
            # the crop — the framing that disambiguates the
            # passage's segment chain on a multi-column page.
            crop = props.get("crop")
            crop_ok = None
            if crop:
                shape = _geometry_shape_problem(crop)
                if shape:
                    v.add(f"{sid}: crop geometry malformed — "
                          f"{shape} (v2.7 fix round 1, "
                          f"harvest-7 §1)", check_id='validator.docpage_band_derivation')
                elif not (0 <= crop["x0"] < crop["x1"] <= 1 and 0 <= crop["y0"] < crop["y1"] <= 1):
                    v.add(f"{sid}: crop geometry outside image or degenerate", check_id='validator.docpage_band_derivation')
                else:
                    crop_ok = crop
            # v2.11 (Class I): the authorable band rectangle
            # and its authored draw window are DELETED data —
            # carrying either is refused, never ignored. The
            # band itself derives from the named passage
            # (check_band_derived re-derives and compares).
            if "band" in props:
                v.add(f"{sid}: props.band is deleted "
                      f"(v2.11, Class I) — the band derives "
                      f"from the passage's measured ink: name "
                      f"the passage in props.passage and "
                      f"record the derivation in "
                      f"props.band_derived", check_id='validator.docpage_band_derivation')
            if "bandWindow" in props:
                v.add(f"{sid}: props.bandWindow is deleted "
                      f"(v2.11, Class I) — the band's draw "
                      f"window derives from the camera "
                      f"landing and is judged on the manifest "
                      f"(window_gates, check_render)", check_id='validator.docpage_band_derivation')
            passage = props.get("passage")
            band = passage is not None
            # From RENDER3_FIXES_FROM_EPISODE a text-locked band is
            # judged by check_text_locked_highlights (OCR words of the
            # exact quote) — the ink-line derivation it replaces is
            # not applied to it.
            if band and not (_r3_judged(_ep_num)
                             and isinstance(props.get("text_lock"), dict)):
                with v.check('validator.docpage_band_derivation'):
                    check_band_derived(
                        v, sid, passage,
                        props.get("band_derived"), entry,
                        crop=crop_ok,
                        assets_dir=args.assets_dir)
            focus = props.get("focus")
            focus_ok = False
            if focus:
                shape = _geometry_shape_problem(focus)
                if shape:
                    v.add(f"{sid}: focus geometry malformed — "
                          f"{shape} (v2.7 fix round 1, "
                          f"harvest-7 §1)", check_id='validator.docpage_band_derivation')
                elif not (0 <= focus["x0"] < focus["x1"] <= 1 and 0 <= focus["y0"] < focus["y1"] <= 1):
                    v.add(f"{sid}: focus geometry outside image or degenerate", check_id='validator.docpage_band_derivation')
                else:
                    focus_ok = True
            if not band and not focus:
                v.add(f"{sid}: DocPage needs a highlight band (props.passage) or a push-in focus — "
                      f"an unmarked full page renders too small to read (iteration -02)", check_id='validator.docpage_band_derivation')
            if not band and not props.get("band_none"):
                v.add(f"{sid}: DocPage without a highlight band must declare "
                      f"props.band_none with the reason (document-as-evidence: the "
                      f"narration quotes no line from this page) — an undeclared "
                      f"absence can hide a silently dropped band (v1.9)", check_id='validator.docpage_band_derivation')
            # Visible-zoom centre rule (iteration -05): the zoom
            # target (focus, else band) must be centred in the view —
            # the layout engine enforces the 1.5–2.0 end zoom and
            # throws on an off-centre target; this is the data-level
            # mirror so the failure surfaces before render.
            # Format v2.0 (flaw F1): the rule binds only BAND-LESS
            # shots. For a banded shot the landing follows the band
            # — layout keeps the whole band inside the frame and
            # check_render section A proves it from the record; a
            # centred-band demand here would re-create the defect
            # (8 of E6's 9 bands sat off-centre and were clipped).
            target = None if band else (focus if focus_ok
                                        else None)
            if target:
                tol = (limits.get("gates") or {}).get("docpage_target_center_tolerance", 0.06)
                tcx = (target["x0"] + target["x1"]) / 2
                tcy = (target["y0"] + target["y1"]) / 2
                if abs(tcx - 0.5) > tol or abs(tcy - 0.5) > tol:
                    v.add(f"{sid}: DocPage zoom target centre ({tcx:.3f}, {tcy:.3f}) is not the "
                          f"view centre — crop the excerpt so the spoken lines sit at its centre "
                          f"(visible-zoom rule, iteration -05)", check_id='validator.docpage_band_derivation')
            # Land-and-hold mirror (iteration -06): the layout engine
            # computes the landing time as min(max zoom window,
            # duration - holdNeed) with holdNeed = the D6 reading
            # time of the shot's caption (floored) — the -05
            # NumberCard formula. If the window left for the push-in
            # is under the minimum, the layout throws; surface it
            # here first.
            gates = limits.get("gates") or {}
            cap_t = (props.get("caption") or {}).get("text", "")
            need_hold = max(lim_g["min_hold_s"],
                            (words(cap_t) / lim_g["hold_words_per_second"]) if cap_t else 0)
            min_win = gates.get("docpage_min_zoom_window_s", 0.8)
            if dur - need_hold < min_win - 1e-6:
                v.add(f"{sid}: DocPage shot too short for a visible push-in + reading hold: "
                      f"{dur:.2f}s shot, hold {need_hold:.2f}s leaves a "
                      f"{dur - need_hold:.2f}s zoom window < {min_win}s minimum (iteration -06)", check_id='validator.docpage_band_derivation')
            # Band draw-on (iteration -06; derivation v2.11
            # Class I): the draw window is no longer authored
            # data to mirror — it derives from the camera
            # landing in layout and is judged on the manifest
            # by window_gates' band gate and check_render
            # section D, as before.
        elif tpl == "MapShot":
            # Post-E8 fix build (R6-F10): path points are bounded
            # by the unit square + the contract-declared margin.
            with v.check('validator.mapshot_path_points'):
                check_path_points(v, sid, props, contracts)
            label = props.get("label")
            if label:
                if isinstance(label.get("text"), str) and len(label["text"]) > L["label_max_chars"]:
                    v.add(f"{sid}: map label over {L['label_max_chars']} chars", check_id='validator.template_caps_totals')
                check_window(v, sid, "label", label, dur, lim_g)
        elif tpl in NUMBERCARD_TEMPLATES:
            with v.check('validator.template_caps_totals'):
                check_numbercard_design(v, sid, props, dur, L, lim_g, limits)
        elif tpl == "QuoteCard":
            q = props.get("quote") or {}
            if isinstance(q.get("text"), str) \
                    and len(q["text"]) > L["quote_max_chars"]:
                v.add(f"{sid}: quote over {L['quote_max_chars']} chars", check_id='validator.template_caps_totals')
            check_window(v, sid, "quote", q, dur, lim_g)
            a = props.get("attribution")
            if a is not None:
                # G1: the builder requires the attribution's
                # text (textWindow 'attribution'); an empty one
                # passed here on length alone.
                if not isinstance(a.get("text"), str) \
                        or not a.get("text", "").strip():
                    v.add(f"{sid}: attribution missing text", check_id='validator.template_caps_totals')
                elif len(a["text"]) > L["attribution_max_chars"]:
                    v.add(f"{sid}: attribution over {L['attribution_max_chars']} chars", check_id='validator.template_caps_totals')
                # v2.7 (harvest-6 RT-05): the attribution is a
                # D6-bearing text in layout (textWindow
                # 'attribution'), but the validator never ran
                # check_window on it — a window-less or short-hold
                # attribution passed here and was skipped by
                # window_gates, so only layout could fail it. The
                # attribution is now checked against the window it
                # actually rides: its own when it declares one,
                # otherwise the quote's (the layout rides it
                # there) — a short quote hold fails it here just
                # as it does in window_gates.
                if isinstance(a.get("text"), str) and a["text"].strip():
                    eff = a if ("reveal" in a and "out" in a) \
                        else {**q, "text": a["text"]}
                    check_window(v, sid, "attribution", eff, dur, lim_g)
        elif tpl == "KineticStatement":
            with v.check('validator.template_caps_totals'):
                check_statement_design(v, sid, props, dur, L, lim_g, limits)
        elif tpl == "EndCard":
            endcards += 1
            if idx != len(shots) - 1:
                v.add(f"{sid}: EndCard is not the last shot", check_id='validator.endcard_position')
            with v.check('validator.template_caps_totals'):
                check_endcard_design(v, sid, props, dur, L, lim_g)
        elif tpl in STORY_TEMPLATES:
            with v.check('validator.template_caps_totals'):
                check_story_template(v, sid, s, tpl, props, dur, L,
                                     assets_dir=args.assets_dir)
        elif tpl in CHART_TEMPLATES:
            # Format v1.4 chart family: mirror of the layout engine's
            # rules, including the totals invariants (a chart whose
            # parts do not sum to its declared whole is a false chart).
            title = props.get("title")
            if title:
                if isinstance(title.get("text"), str) and len(title["text"]) > L["title_max_chars"]:
                    v.add(f"{sid}: chart title over {L['title_max_chars']} chars", check_id='validator.template_caps_totals')
                check_window(v, sid, "chart-title", title, dur, lim_g)
            if tpl in ("MoneyFlow", "MoneyFlow2"):
                flow = props.get("flow") or {}
                check_chart_window(v, sid, flow, dur, limits)
                srcs = flow.get("sources") or []
                if not (L["min_sources"] <= len(srcs) <= L["max_sources"]):
                    v.add(f"{sid}: MoneyFlow needs {L['min_sources']}..{L['max_sources']} sources", check_id='validator.template_caps_totals')
                total_sum = 0.0
                for i, x in enumerate(srcs):
                    _str_check(v, sid, x.get("label"), L["label_max_chars"], f"flow source {i} label")
                    _str_check(v, sid, x.get("valueText"), L["value_max_chars"], f"flow source {i} valueText")
                    _num_check(v, sid, x.get("value"), f"flow source {i} value")
                    if isinstance(x.get("value"), (int, float)):
                        if x["value"] <= 0:
                            v.add(f"{sid}: flow source {i} value must be > 0", check_id='validator.template_caps_totals')
                        total_sum += x["value"]
                tgt = flow.get("target") or {}
                _str_check(v, sid, tgt.get("label"), L["target_max_chars"], "flow target label")
                _str_check(v, sid, tgt.get("valueText"), L["value_max_chars"], "flow target valueText")
                _num_check(v, sid, tgt.get("value"), "flow target value")
                if isinstance(tgt.get("value"), (int, float)) and srcs:
                    tol = L["totals_tolerance_frac"] * max(1.0, abs(tgt["value"]))
                    if abs(total_sum - tgt["value"]) > tol:
                        v.add(f"{sid}: {tpl} totals invariant — sources sum {total_sum} != target {tgt['value']}", check_id='validator.template_caps_totals')
            else:
                chart = props.get("chart") or {}
                check_chart_window(v, sid, chart, dur, limits)
                if tpl == "BarChart":
                    bars = chart.get("bars") or []
                    if not (L["min_bars"] <= len(bars) <= L["max_bars"]):
                        v.add(f"{sid}: BarChart needs {L['min_bars']}..{L['max_bars']} bars", check_id='validator.template_caps_totals')
                    for i, b in enumerate(bars):
                        _str_check(v, sid, b.get("label"), L["label_max_chars"], f"bar {i} label")
                        _str_check(v, sid, b.get("valueText"), L["value_max_chars"], f"bar {i} valueText")
                        _num_check(v, sid, b.get("value"), f"bar {i} value")
                        if isinstance(b.get("value"), (int, float)) and b["value"] < 0:
                            v.add(f"{sid}: bar {i} value must be >= 0 (signed bridges are WaterfallChart)", check_id='validator.template_caps_totals')
                    hl = chart.get("highlight")
                    if hl is not None and hl not in [b.get("label") for b in bars]:
                        v.add(f"{sid}: BarChart highlight {hl!r} is not a bar label", check_id='validator.template_caps_totals')
                elif tpl == "LineChart":
                    pts = chart.get("points") or []
                    if not (L["min_points"] <= len(pts) <= L["max_points"]):
                        v.add(f"{sid}: LineChart needs {L['min_points']}..{L['max_points']} points", check_id='validator.template_caps_totals')
                    for i, p in enumerate(pts):
                        _str_check(v, sid, p.get("label"), L["label_max_chars"], f"point {i} label")
                        _num_check(v, sid, p.get("value"), f"point {i} value")
                        if p.get("valueText") is not None:
                            _str_check(v, sid, p.get("valueText"), L["value_max_chars"], f"point {i} valueText")
                    vals = [p.get("value") for p in pts if isinstance(p.get("value"), (int, float))]
                    if len(vals) == len(pts) and vals:
                        if max(vals) == min(vals):
                            v.add(f"{sid}: LineChart of a flat series says nothing — use NumberCard", check_id='validator.template_caps_totals')
                        else:
                            peak = vals.index(max(vals))
                            for i in {0, peak, len(pts) - 1}:
                                if not pts[i].get("valueText"):
                                    v.add(f"{sid}: LineChart point {i} (first/peak/last) needs a valueText callout", check_id='validator.template_caps_totals')
                elif tpl in ("DualLineChart", "DualLineChart2"):
                    series = chart.get("series") or []
                    if len(series) != 2:
                        v.add(f"{sid}: {tpl} needs exactly 2 series", check_id='validator.template_caps_totals')
                    label_axes = []
                    for si, ser in enumerate(series):
                        _str_check(v, sid, ser.get("name"), L["label_max_chars"], f"series {si} name")
                        pts = ser.get("points") or []
                        label_axes.append([p.get("label") for p in pts])
                        if not (L["min_points"] <= len(pts) <= L["max_points"]):
                            v.add(f"{sid}: DualLineChart series {si} needs {L['min_points']}..{L['max_points']} points", check_id='validator.template_caps_totals')
                        for i, p in enumerate(pts):
                            _str_check(v, sid, p.get("label"), L["label_max_chars"], f"series {si} point {i} label")
                            _num_check(v, sid, p.get("value"), f"series {si} point {i} value")
                            if p.get("valueText") is not None:
                                _str_check(v, sid, p.get("valueText"), L["value_max_chars"], f"series {si} point {i} valueText")
                        vals = [p.get("value") for p in pts if isinstance(p.get("value"), (int, float))]
                        if len(vals) == len(pts) and vals:
                            peak = vals.index(max(vals))
                            for i in {0, peak, len(pts) - 1}:
                                if not pts[i].get("valueText"):
                                    v.add(f"{sid}: {tpl} series {si} point {i} (first/peak/last) needs a valueText callout", check_id='validator.template_caps_totals')
                    if len(label_axes) == 2 and label_axes[0] != label_axes[1]:
                        v.add(f"{sid}: {tpl} series must share one label axis", check_id='validator.template_caps_totals')
                    all_vals = [p.get("value") for ser in series for p in (ser.get("points") or [])
                                if isinstance(p.get("value"), (int, float))]
                    if all_vals and max(all_vals) == min(all_vals):
                        v.add(f"{sid}: {tpl} of two flat series says nothing", check_id='validator.template_caps_totals')
                elif tpl == "HeroObject":
                    # HeroObject (owner 2026-12-30): validator
                    # mirror of src/hero-object.mjs — same strict
                    # grammar and envelopes, so a shotlist that
                    # passes here cannot fail at layout for them.
                    _ho = "HeroObject"
                    for k in props:
                        if k not in ("source", "title", "chart", "focal", "camera", "band_none"):
                            v.add(f"{sid}: {_ho} undeclared prop {k!r} — strict grammar", check_id='validator.template_caps_totals')
                    kind = chart.get("kind")
                    rv = chart.get("reveal") or [None, None]
                    rs_, re_ = (rv + [None, None])[:2]
                    nums = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (rs_, re_, chart.get("out")))
                    if nums and chart["out"] - re_ < L["min_final_hold_s"] - 1e-6:
                        v.add(f"{sid}: {_ho} final state holds {chart['out'] - re_:.2f}s < {L['min_final_hold_s']}s", check_id='validator.template_caps_totals')

                    def _ho_value(el, what, required):
                        has = [k for k in ("value", "valueText", "claim") if el.get(k) is not None]
                        if not has and not required:
                            return
                        if len(has) != 3:
                            v.add(f"{sid}: {_ho} {what} must carry value + valueText + claim together (has {has})", check_id='validator.template_caps_totals')
                            return
                        _num_check(v, sid, el.get("value"), f"{_ho} {what} value")
                        _str_check(v, sid, el.get("valueText"), L["value_max_chars"], f"{_ho} {what} valueText")
                        if isinstance(el.get("value"), (int, float)) and isinstance(el.get("valueText"), str) \
                                and not value_text_consistent(el["value"], el["valueText"]):
                            v.add(f"{sid}: {_ho} {what} valueText {el['valueText']!r} does not state value {el['value']}", check_id='validator.template_caps_totals')

                    def _ho_beats(items, what):
                        prev = None
                        for i, x in enumerate(items):
                            at = x.get("at") if isinstance(x, dict) else None
                            if not isinstance(at, (int, float)) or isinstance(at, bool):
                                v.add(f"{sid}: {_ho} {what} {i} at must be a number", check_id='validator.template_caps_totals')
                                return
                            if nums and not (rs_ - 1e-6 <= at <= re_ + 1e-6):
                                v.add(f"{sid}: {_ho} {what} {i} at={at} outside the chart reveal [{rs_}, {re_}]", check_id='validator.template_caps_totals')
                            if prev is not None and at <= prev + 1e-6:
                                v.add(f"{sid}: {_ho} {what} {i} at={at} is not strictly after the previous beat", check_id='validator.template_caps_totals')
                            prev = at
                        if prev is not None and nums and re_ - prev < L["min_last_beat_s"] - 1e-6:
                            v.add(f"{sid}: {_ho} last {what} at={prev} leaves {re_ - prev:.2f}s before the reveal end — needs >= {L['min_last_beat_s']}s", check_id='validator.template_caps_totals')

                    if kind == "cross_section":
                        for k in chart:
                            if k not in ("kind", "reveal", "out", "member", "stages", "crack_at", "section_id", "stage", "orientation"):
                                v.add(f"{sid}: {_ho} cross_section undeclared chart key {k!r}", check_id='validator.template_caps_totals')
                        member = chart.get("member") or {}
                        _str_check(v, sid, member.get("label"), L["label_max_chars"], f"{_ho} member label")
                        for k in member:
                            if k not in ("label", "profile", "source"):
                                v.add(f"{sid}: {_ho} member undeclared key {k!r} — strict grammar", check_id='validator.template_caps_totals')
                        if member.get("profile") not in ("i_beam", "box", "slab", "eyebar"):
                            v.add(f"{sid}: {_ho} member profile must be i_beam | box | slab | eyebar", check_id='validator.template_caps_totals')
                        ca = chart.get("crack_at", 0.62)
                        if not isinstance(ca, (int, float)) or isinstance(ca, bool) or not 0.2 <= ca <= 0.8:
                            v.add(f"{sid}: {_ho} crack_at must be a span fraction in [0.2, 0.8]", check_id='validator.template_caps_totals')
                        stages = chart.get("stages") or []
                        if not (L["min_stages"] <= len(stages) <= L["max_stages"]):
                            v.add(f"{sid}: {_ho} cross_section needs {L['min_stages']}..{L['max_stages']} stages", check_id='validator.template_caps_totals')
                        order = ("load", "stress", "crack", "failure")
                        prev_pi = -1
                        for i, st in enumerate(stages):
                            if not isinstance(st, dict):
                                v.add(f"{sid}: {_ho} stage {i} is not an object", check_id='validator.template_caps_totals')
                                continue
                            pi = order.index(st["phase"]) if st.get("phase") in order else None
                            if pi is None:
                                v.add(f"{sid}: {_ho} stage {i} phase must be one of {' | '.join(order)}", check_id='validator.template_caps_totals')
                            elif pi <= prev_pi:
                                v.add(f"{sid}: {_ho} stage {i} phase {st['phase']} breaks the canonical progression load -> stress -> crack -> failure", check_id='validator.template_caps_totals')
                            else:
                                prev_pi = pi
                            _str_check(v, sid, st.get("label"), L["label_max_chars"], f"{_ho} stage {i} label")
                            _ho_value(st, f"stage {i}", False)
                            if st.get("carried") is not None:
                                if st.get("carried") is not True:
                                    v.add(f"{sid}: {_ho} stage {i} carried must be true when present", check_id='validator.template_caps_totals')
                                if "section_id" not in chart:
                                    v.add(f"{sid}: {_ho} stage {i} is carried but the cross_section declares no section_id/stage", check_id='validator.template_caps_totals')
                                if st.get("at") is not None:
                                    v.add(f"{sid}: {_ho} stage {i} is carried — it stands from the first frame and carries no at", check_id='validator.template_caps_totals')
                                if any(isinstance(x, dict) and x.get("carried") is not True for x in stages[:i]):
                                    v.add(f"{sid}: {_ho} stage {i} is carried but follows a new stage — carried stages come first", check_id='validator.template_caps_totals')
                        _fresh = [st for st in stages if isinstance(st, dict) and st.get("carried") is not True]
                        if stages and not _fresh:
                            v.add(f"{sid}: {_ho} every cross_section stage is carried — each appearance adds at least one new stage on its beat", check_id='validator.template_caps_totals')
                        _ho_beats(_fresh, "stage")
                    elif kind == "ledger":
                        for k in chart:
                            if k not in ("kind", "reveal", "out", "accounts", "entries"):
                                v.add(f"{sid}: {_ho} ledger undeclared chart key {k!r} (no running balance: every figure is a declared, claim-bound entry)", check_id='validator.template_caps_totals')
                        accounts = chart.get("accounts") or []
                        if not (L["min_accounts"] <= len(accounts) <= L["max_accounts"]):
                            v.add(f"{sid}: {_ho} ledger needs {L['min_accounts']}..{L['max_accounts']} accounts", check_id='validator.template_caps_totals')
                        for i, a in enumerate(accounts):
                            _str_check(v, sid, (a or {}).get("label"), L["label_max_chars"], f"{_ho} account {i} label")
                        entries = chart.get("entries") or []
                        if not (L["min_entries"] <= len(entries) <= L["max_entries"]):
                            v.add(f"{sid}: {_ho} ledger needs {L['min_entries']}..{L['max_entries']} entries", check_id='validator.template_caps_totals')
                        for i, e in enumerate(entries):
                            if not isinstance(e, dict):
                                v.add(f"{sid}: {_ho} entry {i} is not an object", check_id='validator.template_caps_totals')
                                continue
                            idx = [e.get("from"), e.get("to")]
                            if not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x < len(accounts) for x in idx):
                                v.add(f"{sid}: {_ho} entry {i} from/to must be account indices", check_id='validator.template_caps_totals')
                            elif idx[0] == idx[1]:
                                v.add(f"{sid}: {_ho} entry {i} moves money from an account to itself", check_id='validator.template_caps_totals')
                            _str_check(v, sid, e.get("label"), L["label_max_chars"], f"{_ho} entry {i} label")
                            _ho_value(e, f"entry {i}", True)
                            if isinstance(e.get("value"), (int, float)) and e["value"] <= 0:
                                v.add(f"{sid}: {_ho} entry {i} value must be > 0", check_id='validator.template_caps_totals')
                        _ho_beats(entries, "entry")
                    else:
                        v.add(f"{sid}: {_ho} chart.kind must be cross_section | ledger", check_id='validator.template_caps_totals')
                elif tpl == "AnimatedLineChart":
                    # v2.12 template expansion: the validator mirror
                    # of src/animated-line-chart.mjs — the same
                    # envelopes and the same strict grammar, so a
                    # shotlist that passes here cannot fail at
                    # layout for these rules. The axis is DERIVED
                    # (zero-anchored, fixed at frame 0): an axis
                    # override key, or any undeclared key (extra
                    # motion, e.g. a concurrentMotion declaration
                    # beyond the contract's 2 movers / cap 4), is
                    # rejected BY NAME.
                    for key in props:
                        # v2.12 re-landing (2026-12-03, friction
                        # 258): "band_none" is admitted here. The
                        # F4 document-content policy (above)
                        # REQUIRES a document-class asset in any
                        # non-DocPage template to declare
                        # props.band_none, while this strict
                        # grammar rejected it — no shotlist could
                        # satisfy both for a document-backed
                        # chart (proven on episode/e13, E13_45,
                        # doc-frbny-reserves; the original
                        # admission goldens use a photo asset, so
                        # the two checks never fired together).
                        # band_none is a declaration, not a
                        # visual prop; the layout ignores it.
                        if key not in ("source", "title", "caption", "chart", "focal", "camera", "band_none"):
                            v.add(f"{sid}: AnimatedLineChart undeclared prop {key!r} — strict grammar (the contract declares source/title/caption/chart only)", check_id='validator.template_caps_totals')
                    for key in chart:
                        if key not in ("points", "reveal", "out", "unit"):
                            v.add(f"{sid}: AnimatedLineChart undeclared chart key {key!r} — strict grammar: the axis is derived (zero-anchored) and motion is the draw only; an axis override or extra motion is outside the contract", check_id='validator.template_caps_totals')
                    pts = chart.get("points") or []
                    if not (L["min_points"] <= len(pts) <= L["max_points"]):
                        v.add(f"{sid}: AnimatedLineChart needs {L['min_points']}..{L['max_points']} points — a two-point line is a slope, not a series", check_id='validator.template_caps_totals')
                    prev_x = None
                    solid_idx = []
                    for i, p in enumerate(pts):
                        if not isinstance(p, dict):
                            v.add(f"{sid}: AnimatedLineChart point {i} is not an object", check_id='validator.template_caps_totals')
                            continue
                        for key in p:
                            if key not in ("x", "label", "value", "valueText", "claim", "breakFromPrevious"):
                                v.add(f"{sid}: AnimatedLineChart point {i}: undeclared key {key!r} — strict grammar", check_id='validator.template_caps_totals')
                        x = p.get("x")
                        if isinstance(x, (int, float)) and not isinstance(x, bool):
                            if prev_x is not None and x <= prev_x:
                                v.add(f"{sid}: AnimatedLineChart point {i} x={x} is not strictly increasing", check_id='validator.template_caps_totals')
                            prev_x = x
                        else:
                            v.add(f"{sid}: AnimatedLineChart point {i} x must be a finite number", check_id='validator.template_caps_totals')
                        if p.get("label") is not None:
                            _str_check(v, sid, p.get("label"), L["label_max_chars"], f"point {i} label")
                        val = p.get("value")
                        if val is not None:
                            _num_check(v, sid, val, f"point {i} value")
                            if not (isinstance(p.get("claim"), str) and p.get("claim")):
                                v.add(f"{sid}: AnimatedLineChart point {i} carries a value but no claim id — every plotted value is bound to a claim-ledger id", check_id='validator.claim_value_binding')
                            if p.get("valueText") is not None:
                                _str_check(v, sid, p.get("valueText"), L["value_max_chars"], f"point {i} valueText")
                            solid_idx.append(i)
                        brk = p.get("breakFromPrevious")
                        if brk is not None:
                            if not isinstance(brk, dict):
                                v.add(f"{sid}: AnimatedLineChart point {i} breakFromPrevious must be an object", check_id='validator.template_caps_totals')
                            else:
                                for key in brk:
                                    if key not in ("kind", "note"):
                                        v.add(f"{sid}: AnimatedLineChart point {i} breakFromPrevious: undeclared key {key!r}", check_id='validator.template_caps_totals')
                                _str_check(v, sid, brk.get("note"), L["note_max_chars"], f"point {i} break note")
                                if i == 0:
                                    v.add(f"{sid}: AnimatedLineChart point 0 cannot declare breakFromPrevious — there is no previous segment", check_id='validator.template_caps_totals')
                    if pts:
                        if pts[0].get("label") is None:
                            v.add(f"{sid}: AnimatedLineChart the first point must carry an axis label", check_id='validator.template_caps_totals')
                        if pts[-1].get("label") is None:
                            v.add(f"{sid}: AnimatedLineChart the last point must carry an axis label", check_id='validator.template_caps_totals')
                    svals = [pts[i].get("value") for i in solid_idx
                             if isinstance(pts[i].get("value"), (int, float))]
                    if len(svals) == len(solid_idx) and svals:
                        if max(svals) == min(svals):
                            v.add(f"{sid}: AnimatedLineChart of a flat series says nothing — use NumberCard", check_id='validator.template_caps_totals')
                        else:
                            peak_i = solid_idx[svals.index(max(svals))]
                            for i in {solid_idx[0], peak_i, solid_idx[-1]}:
                                if not pts[i].get("valueText"):
                                    v.add(f"{sid}: AnimatedLineChart point {i} (first/peak/last) needs a valueText callout", check_id='validator.template_caps_totals')
                    _rev = chart.get("reveal") or []
                    if len(_rev) == 2 and isinstance(chart.get("out"), (int, float)):
                        if chart["out"] - _rev[1] < L["min_final_hold_s"] - 1e-6:
                            v.add(f"{sid}: AnimatedLineChart final state holds {chart['out'] - _rev[1]:.2f}s < {L['min_final_hold_s']}s — the completed chart must rest (expansion gate: final state holds >= 2s)", check_id='validator.template_caps_totals')
                elif tpl == "WaterfallChart":
                    start = chart.get("start") or {}
                    _str_check(v, sid, start.get("label"), L["label_max_chars"], "waterfall start label")
                    _str_check(v, sid, start.get("valueText"), L["value_max_chars"], "waterfall start valueText")
                    _num_check(v, sid, start.get("value"), "waterfall start value")
                    steps = chart.get("steps") or []
                    if not (1 <= len(steps) <= L["max_steps"]):
                        v.add(f"{sid}: WaterfallChart needs 1..{L['max_steps']} steps", check_id='validator.template_caps_totals')
                    for i, st in enumerate(steps):
                        _str_check(v, sid, st.get("label"), L["label_max_chars"], f"waterfall step {i} label")
                        _str_check(v, sid, st.get("valueText"), L["value_max_chars"], f"waterfall step {i} valueText")
                        _num_check(v, sid, st.get("value"), f"waterfall step {i} value")
                    tot = chart.get("total")
                    if tot:
                        _str_check(v, sid, tot.get("label"), L["label_max_chars"], "waterfall total label")
                        _str_check(v, sid, tot.get("valueText"), L["value_max_chars"], "waterfall total valueText")
                        _num_check(v, sid, tot.get("value"), "waterfall total value")
                        nums = [start.get("value")] + [st.get("value") for st in steps] + [tot.get("value")]
                        if all(isinstance(x, (int, float)) for x in nums):
                            end = start["value"] + sum(st["value"] for st in steps)
                            tol = L["totals_tolerance_frac"] * max(1.0, abs(tot["value"]))
                            if abs(end - tot["value"]) > tol:
                                v.add(f"{sid}: WaterfallChart bridge does not close — start + steps = {end}, total says {tot['value']}", check_id='validator.template_caps_totals')
                elif tpl == "SlopeChart":
                    _str_check(v, sid, chart.get("beforeLabel"), L["head_max_chars"], "slope beforeLabel")
                    _str_check(v, sid, chart.get("afterLabel"), L["head_max_chars"], "slope afterLabel")
                    lines = chart.get("lines") or []
                    if not (L["min_lines"] <= len(lines) <= L["max_lines"]):
                        v.add(f"{sid}: SlopeChart needs {L['min_lines']}..{L['max_lines']} lines", check_id='validator.template_caps_totals')
                    for i, ln in enumerate(lines):
                        _str_check(v, sid, ln.get("label"), L["label_max_chars"], f"slope line {i} label")
                        _str_check(v, sid, ln.get("beforeText"), L["value_max_chars"], f"slope line {i} beforeText")
                        _str_check(v, sid, ln.get("afterText"), L["value_max_chars"], f"slope line {i} afterText")
                        _num_check(v, sid, ln.get("before"), f"slope line {i} before")
                        _num_check(v, sid, ln.get("after"), f"slope line {i} after")
                    hl = chart.get("highlight")
                    if hl is not None and hl not in [ln.get("label") for ln in lines]:
                        v.add(f"{sid}: SlopeChart highlight {hl!r} is not a line label", check_id='validator.template_caps_totals')
                elif tpl == "AreaCompare":
                    for key in ("before", "after"):
                        d = chart.get(key) or {}
                        _str_check(v, sid, d.get("label"), L["label_max_chars"], f"area {key} label")
                        _str_check(v, sid, d.get("valueText"), L["value_max_chars"], f"area {key} valueText")
                        _num_check(v, sid, d.get("value"), f"area {key} value")
                        if isinstance(d.get("value"), (int, float)) and d["value"] <= 0:
                            v.add(f"{sid}: area {key} value must be > 0", check_id='validator.template_caps_totals')
                    b, a = (chart.get("before") or {}).get("value"), (chart.get("after") or {}).get("value")
                    if isinstance(b, (int, float)) and isinstance(a, (int, float)) and b > 0 and a > 0:
                        if max(b, a) / min(b, a) > L["max_ratio"]:
                            v.add(f"{sid}: AreaCompare ratio over {L['max_ratio']} — the small magnitude vanishes; use BarChart", check_id='validator.template_caps_totals')
                    cap = props.get("caption")
                    if cap:
                        if len(cap.get("text", "")) > L["caption_max_chars"]:
                            v.add(f"{sid}: chart caption over {L['caption_max_chars']} chars", check_id='validator.template_caps_totals')
                        check_window(v, sid, "chart-caption", cap, dur, lim_g)
                elif tpl == "ShareDonut":
                    segs = chart.get("segments") or []
                    if not (L["min_segments"] <= len(segs) <= L["max_segments"]):
                        v.add(f"{sid}: ShareDonut needs {L['min_segments']}..{L['max_segments']} segments", check_id='validator.template_caps_totals')
                    seg_sum = 0.0
                    for i, sg in enumerate(segs):
                        _str_check(v, sid, sg.get("label"), L["label_max_chars"], f"donut segment {i} label")
                        _str_check(v, sid, sg.get("valueText"), L["value_max_chars"], f"donut segment {i} valueText")
                        _num_check(v, sid, sg.get("value"), f"donut segment {i} value")
                        if isinstance(sg.get("value"), (int, float)):
                            if sg["value"] <= 0:
                                v.add(f"{sid}: donut segment {i} value must be > 0", check_id='validator.template_caps_totals')
                            seg_sum += sg["value"]
                    tot = chart.get("total") or {}
                    _str_check(v, sid, tot.get("valueText"), L["total_max_chars"], "donut total valueText")
                    _str_check(v, sid, tot.get("label"), L["label_max_chars"], "donut total label")
                    _num_check(v, sid, tot.get("value"), "donut total value")
                    if isinstance(tot.get("value"), (int, float)) and segs:
                        tol = L["totals_tolerance_frac"] * abs(tot["value"])
                        if abs(seg_sum - tot["value"]) > tol:
                            v.add(f"{sid}: ShareDonut totals invariant — segments sum {seg_sum} != declared total {tot['value']}", check_id='validator.template_caps_totals')
                    hl = chart.get("highlight")
                    if hl is not None and hl not in [sg.get("label") for sg in segs]:
                        v.add(f"{sid}: ShareDonut highlight {hl!r} is not a segment label", check_id='validator.template_caps_totals')
                elif tpl == "TimeBreakdown":
                    _str_check(v, sid, chart.get("beforeLabel"), L["head_max_chars"], "breakdown beforeLabel")
                    _str_check(v, sid, chart.get("afterLabel"), L["head_max_chars"], "breakdown afterLabel")
                    _num_check(v, sid, chart.get("beforeTotal"), "breakdown beforeTotal")
                    _num_check(v, sid, chart.get("afterTotal"), "breakdown afterTotal")
                    segs = chart.get("segments") or []
                    if not (L["min_segments"] <= len(segs) <= L["max_segments"]):
                        v.add(f"{sid}: TimeBreakdown needs {L['min_segments']}..{L['max_segments']} segments", check_id='validator.template_caps_totals')
                    sum_b = sum(sg["before"] for sg in segs if isinstance(sg.get("before"), (int, float)))
                    sum_a = sum(sg["after"] for sg in segs if isinstance(sg.get("after"), (int, float)))
                    for i, sg in enumerate(segs):
                        _str_check(v, sid, sg.get("label"), L["label_max_chars"], f"breakdown segment {i} label")
                        _str_check(v, sid, sg.get("beforeText"), L["value_max_chars"], f"breakdown segment {i} beforeText")
                        _str_check(v, sid, sg.get("afterText"), L["value_max_chars"], f"breakdown segment {i} afterText")
                        _num_check(v, sid, sg.get("before"), f"breakdown segment {i} before")
                        _num_check(v, sid, sg.get("after"), f"breakdown segment {i} after")
                    bt, at = chart.get("beforeTotal"), chart.get("afterTotal")
                    if isinstance(bt, (int, float)) and abs(sum_b - bt) > L["totals_tolerance_frac"] * abs(bt):
                        v.add(f"{sid}: TimeBreakdown totals invariant — before segments sum {sum_b} != beforeTotal {bt}", check_id='validator.template_caps_totals')
                    if isinstance(at, (int, float)) and abs(sum_a - at) > L["totals_tolerance_frac"] * abs(at):
                        v.add(f"{sid}: TimeBreakdown totals invariant — after segments sum {sum_a} != afterTotal {at}", check_id='validator.template_caps_totals')
                elif tpl == "UnitGrid":
                    _num_check(v, sid, chart.get("total"), "unit grid total")
                    _num_check(v, sid, chart.get("highlighted"), "unit grid highlighted")
                    _str_check(v, sid, chart.get("countText"), L["count_max_chars"], "unit grid countText")
                    tot = chart.get("total")
                    if isinstance(tot, (int, float)):
                        import math as _math
                        n = _math.isqrt(int(tot)) if float(tot).is_integer() else 0
                        if not float(tot).is_integer() or n * n != int(tot) or not (16 <= tot <= 100):
                            v.add(f"{sid}: UnitGrid total must be a perfect square 16..100 (got {tot})", check_id='validator.template_caps_totals')
                    hl = chart.get("highlighted")
                    if isinstance(hl, (int, float)) and isinstance(tot, (int, float)):
                        if not float(hl).is_integer() or not (0 <= hl <= tot):
                            v.add(f"{sid}: UnitGrid highlighted must be an integer 0..total", check_id='validator.template_caps_totals')
                    cap = props.get("caption")
                    if cap:
                        if len(cap.get("text", "")) > L["caption_max_chars"]:
                            v.add(f"{sid}: chart caption over {L['caption_max_chars']} chars", check_id='validator.template_caps_totals')
                        check_window(v, sid, "chart-caption", cap, dur, lim_g)
                elif tpl == "TimelineChart":
                    import re as _re
                    def _mi(x):
                        m = _re.match(r"^(\d{4})(?:-(\d{2}))?$", str(x or ""))
                        if not m:
                            return None
                        mo = int(m.group(2) or 1)
                        return int(m.group(1)) * 12 + (mo - 1) if 1 <= mo <= 12 else None
                    axis = chart.get("axis") or {}
                    a0, a1 = _mi(axis.get("from")), _mi(axis.get("to"))
                    if a0 is None or a1 is None or not a1 > a0:
                        v.add(f"{sid}: TimelineChart axis is empty or malformed", check_id='validator.template_caps_totals')
                    evs = chart.get("events") or []
                    if not (1 <= len(evs) <= L["max_events"]):
                        v.add(f"{sid}: TimelineChart needs 1..{L['max_events']} events", check_id='validator.template_caps_totals')
                    for i, ev in enumerate(evs):
                        _str_check(v, sid, ev.get("label"), L["label_max_chars"], f"timeline event {i} label")
                        f, t = _mi(ev.get("from")), _mi(ev.get("to"))
                        if f is None or t is None or not t > f:
                            v.add(f"{sid}: timeline event {i} ends before it starts or is malformed", check_id='validator.template_caps_totals')
                        elif a0 is not None and a1 is not None and (f < a0 or t > a1 + 1):
                            v.add(f"{sid}: timeline event {i} lies outside the axis", check_id='validator.template_caps_totals')
                    miles = chart.get("milestones") or []
                    if len(miles) > L["max_milestones"]:
                        v.add(f"{sid}: TimelineChart allows at most {L['max_milestones']} milestones", check_id='validator.template_caps_totals')
                    for i, mstone in enumerate(miles):
                        _str_check(v, sid, mstone.get("label"), L["milestone_max_chars"], f"timeline milestone {i} label")
                        at = _mi(mstone.get("at"))
                        if at is None or (a0 is not None and a1 is not None and not (a0 <= at <= a1)):
                            v.add(f"{sid}: timeline milestone {i} lies outside the axis or is malformed", check_id='validator.template_caps_totals')

        # ---- first-reveal offset (iteration -02) ----
        # A shot whose full-frame element is a real image is never empty.
        # Any other shot (matte-backed QuoteCard / EndCard) must show its
        # first text within the gates offset of its start — a late first
        # reveal over a matte is an empty stretch (the -01 Oakland card
        # sat empty for 3.4 s; its textured matte defeated blackdetect,
        # so check_render.py adds a per-shot pixel gate as backstop).
        gates = limits.get("gates") or {}
        is_matte_backing = bool(entry) and (entry.get("license") or "").strip().lower() == "generated in-house"
        has_real_image = bool(asset_id) and not is_matte_backing \
            and tpl in REAL_IMAGE_TEMPLATES
        if not has_real_image:
            firsts = []
            for key in ("caption", "label", "quote", "attribution"):
                p = props.get(key)
                if p and p.get("reveal"):
                    firsts.append(p["reveal"][0])
            card = props.get("card") or {}
            if card.get("reveal"):
                firsts.append(card["reveal"][0])
            val = props.get("value") or {}
            if val.get("anchors"):
                firsts.append(val["anchors"][0]["at"])
            elif val.get("reveal"):
                firsts.append(val["reveal"][0])
            _ch = props.get("chart") or {}
            if _ch.get("reveal"): firsts.append(_ch["reveal"][0])
            _cp = props.get("compare") or {}
            if _cp.get("title"): firsts.append(0.35)
            if _cp.get("items"): firsts.append(min(i.get("at", 0) for i in _cp["items"]))
            _dg = props.get("diagram") or {}
            if _dg.get("steps"): firsts.append(min(_dg["steps"]))
            st = props.get("statement") or {}
            if st.get("words"):
                firsts.append(st["words"][0]["at"])
            elif st.get("groups"):
                firsts.append(min(g["at"] for g in st["groups"]))
            elif st.get("reveal"):
                firsts.append(st["reveal"][0])
            if tpl in STORY_TEMPLATES:
                # The storytelling header / card paints from frame 0.
                firsts.append(0.0)
            max_off = first_reveal_max_off
            if not firsts:
                v.add(f"{sid}: no real-image backing and no text element — empty shot", check_id='validator.first_reveal_offset')
            elif min(firsts) > max_off + 1e-6:
                v.add(f"{sid}: first text reveals at {min(firsts):.2f}s with no real-image backing "
                      f"(> {max_off}s first-reveal offset)", check_id='validator.first_reveal_offset')

        # ---- empty opening / settled hold (owner 2026-12-14) ----
        # Measurable event content (diagram/compare/chart) must
        # paint its first element within first_painted_max_s
        # and complete its last animation at least
        # settled_hold_min_s before it leaves — regardless of
        # backing photo. Layout enforces the same at render.
        _glob = limits.get("global") or {}
        _first_max = float(_glob.get("first_painted_max_s", 0.6))
        _settled = float(_glob.get("settled_hold_min_s", 1.2))
        _dur = s.get("duration_s")
        if not isinstance(_dur, (int, float)):
            try:
                _dur = float(s["end"]) - float(s["start"])
            except (KeyError, TypeError, ValueError):
                _dur = None
        def _num(x):
            return float(x) if isinstance(x, (int, float)) \
                and not isinstance(x, bool) else None
        _dg2 = props.get("diagram") or {}
        if isinstance(_dg2, dict) and _dg2.get("layout"):
            _steps = [x for x in (_num(x) for x in
                                  (_dg2.get("steps") or []))
                      if x is not None]
            _firsts = list(_steps[:1])
            if _dg2.get("title") is not None:
                _ta = _num(_dg2.get("titleAt", 0.1))
                if _ta is not None:
                    _firsts.append(_ta)
            if _firsts and min(_firsts) > _first_max + 1e-6:
                v.add(f"{sid}: diagram first painted element at "
                      f"{min(_firsts):.2f}s > {_first_max}s — "
                      f"empty opening",
                      check_id='validator.first_reveal_offset')
            _draws = []
            for e in (_dg2.get("edges") or []):
                if isinstance(e, dict):
                    _at = _num(e.get("at"))
                    _to = e.get("to")
                    _draws.append(_at if _at is not None else
                                  (_steps[_to] if isinstance(
                                      _to, int) and
                                   _to < len(_steps) else None))
                elif isinstance(e, (list, tuple)) and len(e) == 2 \
                        and isinstance(e[1], int) \
                        and e[1] < len(_steps):
                    _draws.append(_steps[e[1]])
            _draws = [x for x in _draws if x is not None]
            _first_conn = min(_draws) if _draws else \
                (_steps[1] if len(_steps) > 1 else None)
            # Connector sync (owner 2026-12-15): the old
            # shot-start deadline forced nodes early, off
            # their narration words (E21_45 households 7s
            # early). A connector must draw WITH its target
            # node (<=0.35s after it reveals), whenever the
            # narration lands that node.
            for _e in (_dg2.get("edges") or []):
                if isinstance(_e, dict) and _e.get("at") is not None:
                    continue  # authored deliberate late draw
                if isinstance(_e, dict) and isinstance(
                        _e.get("to"), int) and \
                        _e["to"] < len(_steps) and \
                        _num(_e.get("at")) is not None and \
                        _e["at"] - max(
                            _steps[_e["to"]],
                            _steps[_e["from"]]
                            if isinstance(_e.get("from"), int)
                            and _e["from"] < len(_steps)
                            else 0) > 0.35 + 1e-6:
                    v.add(f"{sid}: diagram connector to node "
                          f"{_e['to']} draws "
                          f"{_e['at'] - max(_steps[_e['to']], _steps[_e['from']] if isinstance(_e.get('from'), int) and _e['from'] < len(_steps) else 0):.2f}s "
                          f"after the node — nodes float "
                          f"unconnected",
                          check_id='validator.first_reveal_offset')
            _out = _num(_dg2.get("out")) or _dur
            if _steps and _out is not None and \
                    _out - max(_steps) < _settled + 0.35 - 1e-6:
                v.add(f"{sid}: diagram last node cannot complete "
                      f"with {_settled}s settled hold",
                      check_id='validator.first_reveal_offset')
        _cp2 = props.get("compare") or {}
        if isinstance(_cp2, dict) and _cp2.get("items"):
            _ats = [x for x in (_num(i.get("at")) for i in
                                _cp2["items"]
                                if isinstance(i, dict))
                    if x is not None]
            if _ats and min(_ats) > _first_max + 1e-6:
                v.add(f"{sid}: compare first item at "
                      f"{min(_ats):.2f}s > {_first_max}s — "
                      f"empty opening",
                      check_id='validator.first_reveal_offset')
            _out = _num(_cp2.get("out")) or _dur
            if _ats and _out is not None and \
                    _out - (max(_ats) + 0.8) < _settled - 1e-6:
                v.add(f"{sid}: compare settled hold after the "
                      f"last bar grows < {_settled}s",
                      check_id='validator.first_reveal_offset')
        for _ck in ("chart", "flow"):
            _c2 = props.get(_ck) or {}
            if isinstance(_c2, dict) and _c2.get("reveal"):
                _re = _num((_c2["reveal"] or [None, None])[1]) \
                    if len(_c2["reveal"]) > 1 else None
                _out = _num(_c2.get("out")) or _dur
                if _re is not None and _out is not None and \
                        _out - _re < _settled - 1e-6:
                    v.add(f"{sid}: chart completes at {_re:.2f}s "
                          f"with < {_settled}s settled hold",
                          check_id='validator.first_reveal_offset')

        # ---- complexity budgets + static-first contract ----
        with v.check('validator.complexity_budgets'):
            check_complexity(v, s, sid, tpl, props, asset_id, limits)
    if shots:
        # Seventh verdict J: the inline per-shot checks
        # are marked ran only AFTER the shot loop
        # completes — marking them before it let a crash
        # at shot 10 read asset_existence PASS.
        for _rid in ('validator.asset_existence',
                     'validator.real_backing_rule',
                     'validator.credit_checks',
                     'validator.document_content_policy',
                     'validator.camera_limits',
                     'validator.template_caps_totals',
                     'validator.docpage_band_derivation',
                     'validator.endcard_position',
                     'validator.first_reveal_offset'):
            v.ran(_rid)
        # F: no MapShot -> mapshot_path_points is
        # NOT_APPLICABLE (vacuity, na_allowed), never
        # INCOMPLETE-by-absence.
        if not any(s.get("template") == "MapShot"
                   for s in shots):
            v.not_applicable(
                'validator.mapshot_path_points')
    if endcards > 1:
        v.add("more than one EndCard", check_id='validator.endcard_position')

    if v.unmapped():
        # WS3 fail-closed: a finding with no call-site
        # check_id is unmapped — named, never absorbed.
        v.add_incomplete(
            "unmapped violation(s) with no registry "
            "check_id (honest-producer failure): "
            + "; ".join(v.unmapped()),
            check_id='validator.input_load')
    # Six-gate rule (2026-12-19): exit blocks only on
    # core evidence FAIL/INCOMPLETE (or unmapped
    # findings, which could hide a core defect).
    # Advisory findings print and ride in the verdict
    # document; they never block.
    import lean_contract as _lc
    _verdicts = v.verdicts()
    _core_bad = [rid for rid in _lc.CORE_IDS
                 if _verdicts.get(rid) in
                 ("FAIL", "INCOMPLETE")]
    if v:
        _label = "FAIL" if _core_bad else "ADVISORY FAIL"
        print(f"VALIDATOR {_label} ({len(v.items)} "
              "violations):")
        for item in v.items:
            print(f"  - {item}")
        if v.incomplete:
            _print_incomplete(v)
        return 1 if _core_bad or v.unmapped() else 0
    if v.incomplete:
        _print_incomplete(v)
        return 1 if _core_bad or v.unmapped() else 0
    print(f"VALIDATOR PASS: {len(shots)} shots, {len(cues)} cues covered exactly once, "
          f"{len(used_assets)} unique assets, all text within limits, all holds satisfy D6")
    print(f"  text fidelity (v2.7 A3): {fidelity_stats['statements']} statements, "
          f"{fidelity_stats['quotes']} quotes checked against the locked narration; "
          f"{fidelity_stats['adjudicated']} adjudicated differences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
