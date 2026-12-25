"""Zoom framing gate (root fix, 2026-12-04): the camera's
zoom/pan TARGET and the framing it lands in, judged against
the recorded face — never against the design's own outputs.

ROOT CAUSE (owner catches, E14 Gate 4): two E14 shots zoomed
onto the neck/chin (E14_01 Cleveland, focal y 0.48; E14_61
Morgan) while every existing gate passed, because the face
layer checks that plates do not COVER a face — it never asks
where the camera's move ENDS relative to the eyes. The first
cure then gamed the replacement measurement: E14_61 was
re-cropped so the face sat centred and huge, a centre-zoom
"landed on the eyes" while the body disappeared and the end
frame was a face-only fill. The owner rejected the cure as
gaming the measurement and restated the real rule, which is
what this gate encodes:

  The shot keeps the photo's NATURAL framing (head + torso
  visible at the start), and the camera's zoom/pan target is
  the eye position wherever it sits in the frame; the end
  framing is head-and-shoulders with the eyes on the eye
  band — never a face-only centre fill.

PRONG (a) EYE TARGET: at the camera's end state — the
LAST RENDERED FRAME (frame round(duration*fps) - 1, whose
spring progress is the renderer's, not the u = 1 limit;
gate repair Z6: at the threshold the two readings differ,
0.749900 vs 0.750020 of frame height, and the gate judges
what ships) — the frame centre, mapped back into raw
asset pixels through the shot's own photo chain, must sit
at the recorded face's eye height within TOL_DY face
heights. The eye height is the YuNet landmark mean when
face_overlap.eye_path judges the landmarks reliable, else
the eye-band centre (0.355 of the box height — the band the
face layer already protects). Only Y is gated: X is a
composition choice (E14_61's cured framing is legitimately
left-of-centre); the owner's defect class is vertical.

PRONG (b) NATURAL FRAMING (anti-gaming): the pass may not
be achieved by cropping or centring the face.
  (b1) FACE FILL, BOTH STATES: the face's derived height
       at the END state (END_FACE_FILL) and at the START
       state (START_FACE_FILL, gate repair Z4 — a zoom-out
       could open on a 0.995 face fill while every end
       prong passed) must each be <= END_FACE_MAX_FRAC of
       the frame height. One cap for both states: the
       start of a zoom-out is a framing the viewer sits
       in exactly as the end of a zoom-in is. Band derived
       from E14's framings: the natural head-and-shoulders
       ends cluster at 0.27–0.62 of frame height; the
       disputed face-fills measure 0.94 (E14_61 pre-cure),
       1.11 (E14_01) and 1.24 (E14_61 cured).
  (b2) START HIDES THE BODY: when the asset itself extends
       at least ASSET_MARGIN_FRAC face heights beyond the
       face box on the top or the bottom, the start frame's
       visible window must reach beyond the box on at least
       one of those sides — the start must show more than
       the face alone when the asset holds more.
  (b3) ASSET IS A FACE CROP: the recorded face box must
       occupy less than ASSET_FACE_MAX_SHARE of the asset's
       height. E14's natural assets measure 0.02–0.35; the
       E14_61 cure crop measures 0.82. An engaged zoom on a
       face-crop asset cannot satisfy the natural-framing
       rule whatever the camera does; the routes are a
       wider source crop or a non-zoom treatment.
  (b4) FACE CONTAINMENT (third re-attack, 2026-12-05;
       extended by the fourth): the judged face box must
       lie INSIDE the frame at BOTH camera states — any
       part outside, beyond CONTAINMENT_TOL_PX (half a
       pixel: below one raster row, above all float
       noise), fails FACE_OUT_OF_FRAME with the measured
       overflow recorded per state. No prong asked this
       before: a portrait whose jaw ran 185px below the
       frame's bottom edge passed every prong (dy at its
       tolerance hair, fill under its cap). The fourth
       re-attack widened the prong's reach past the fill
       threshold: a face that INTERSECTS the frame at a
       state is judged for containment at that state
       whatever its derived fill (Z-B: an end fill of
       0.2499 with the eyes off-screen passed on the
       ENGAGE_FRAC hair; Z-C: a chin-cut static frame at
       0.74 fill), and a face lying ENTIRELY outside the
       frame at either state fails FACE_FULLY_OFF_SCREEN
       (Z-A: a zoom-out whose recorded face is off-screen
       at both states is broken framing, not an unengaged
       face — the shot is built around that face). A face
       whose EYE POINT lands outside the frame at a state
       where its box intersects fails EYE_OUT_OF_FRAME
       even when the box itself is contained (the eyes
       are the prong-(a) subject; a contained box whose
       eye point the chain maps off-frame is a framing
       the eye prong must not pass on a technicality).
       Containment judges the states the chain ships —
       frame 0 and the last rendered frame — exactly as
       the sibling prongs do.

EVERY FACE IS JUDGED (gate repair Z2): until the repair
the gate judged only the DOMINANT face (largest derived
height), and the adapter merged adjudication manual_face
rows into the detector's faces before that selection — a
larger hand-written box displaced the real face and a neck
zoom passed (dy +0.961 -> PASS dy 0.000). Now every face
that engages is assessed and a violation on ANY of them
fails the shot; manual rows may add scrutiny, never
displace it. (Residual, recorded in DECISIONS: the seal
traces a manual face to its adjudication row but cannot
prove a face exists at those coordinates; after this
repair an injected box can cause a refusal, never a pass.)

SCOPE (declared, never silent; gate repair Z1/Z5):
photo-chain carriers (full-bleed photo / map elements)
whose camera record is non-identity (a scale or tx move
is engaged) and whose cover chain CROPS the asset height
at some state of the move — carrier_scope(): the chain's
max scale (cover * max(scaleFrom, scaleTo); the spring is
monotonic, so the extreme is at an end state) times the
asset height exceeds the frame height. The old scope test
(cover-fit overflow alone) excluded landscape assets a
zoom still crops (2400x1200 at 2x: dy +1.895 unjudged);
the class that remains out of scope is PROVEN inert: at
every instant the whole asset height is visible, so the
focal y cannot select a vertical window at all (the
banknote-portrait class at cover, tx-only moves). A
carrier is a REGION carrier only when its manifest bbox
is smaller than the frame beyond a tolerance AND the
element carries no camera record (is_region_carrier +
the adapter's role test) — layout gives every full-bleed
element a full-frame bbox, and before the repair that
branch swallowed all 70 of E14's photo/map carriers
(0 judged, layer PASS); the pixel-exact repair then
exited through a 1px bbox rewrite (round-3 P1: all
bboxes at 1919x1080, engaged = 0, PASS). Region
carriers are judged by the face layer's region derivation
and are recorded OUT_OF_SCOPE here. A layer PASS with
no engaged carrier stands only when every carrier
record carries a proven scope verdict
(layer_pass_is_sound) — PASS by emptiness is impossible
at the adapter and at the record writer alike. Two scope extensions
from the fifth red-team report (supplement 2, 2026-12-04):
a STATIC camera whose single framing still crops the
asset height is IN scope — the crop is a framing
decision (S3 — scaleFrom == scaleTo == 1.4 on E14_01's
asset framed the neck at a 1.29 fill and passed as
"out of scope"; round-3 P9 — the S3 fallthrough still
released a cropping static framing OUT_OF_SCOPE when
no face engaged, including when its only face was
depiction-excluded: the sixth report's E14_21-shaped
escape. A static carrier that crops now takes the
same state mapping as a moving one — judged faces
decide, unengaged faces are INCOMPLETE, silence needs
a standing no_face attestation; only a static camera
showing the whole asset stays out of scope); and a
DocPage carrier is judged
through its own doc chain when a portrait printed on
the page engages (S6) — a portrait that never engages
leaves the page out of scope, and detector faces an
adjudication row marks depiction / false_face are
recorded, never judged as the subject. Prong (a) also
gains a horizontal half (a2, S7): the judged face must
remain substantially inside the frame at the end state
— within the validator's legal tx bounds a pan could
still push it fully off-screen. Within scope, a face
is engaged iff its end height reaches ENGAGE_FRAC of the
frame height (or its start height does — the start fill
prong's materiality line). A shot whose recorded faces
are all unengaged, or on which the detector finds no face
at all, is NOT a pass: the adapter records it INCOMPLETE
(gate repair Z3 — absence is never a pass) unless a
no_face adjudication row attests the backing carries no
face. A required input that is missing — the asset file,
a runnable detector, a usable face box — is INCOMPLETE
(fail closed), never a pass.

The pure assessor (assess_shot) takes plain data so the
planted-defect proofs in root_gates_negative_tests.py run
without a detector; the still_preflight adapter supplies
the detector's faces.

Gate repair round 9 (2026-12-06, the E15 calibration):
the layer was run end-to-end over the shipped E14
shotlist for the first time and failed 30 verdicts on a
film the owner had approved — the calibration, not the
film, was wrong in three places. (a) Prong (a) bound
EVERY engaged face, but a camera has ONE target: it now
binds only the carrier's target face (the dominant
engaged face); a non-target engaged face is judged by
the fill and containment prongs, never by the eye-target
prongs. (b) When the target's eye line lies outside the
centre interval every legal focal can reach, the old
layer emitted per-prong violations no authoring could
satisfy; that geometry now yields ONE design verdict
(EYE_TARGET_UNREACHABLE) naming the shot
unsatisfiable-as-authored — still a FAIL, still the
author's move (re-treat the shot), never a flood.
(c) Containment bound every magnification-only
detection at half a pixel — far inside the chain's own
proven transform-error bound (face_overlap's
TRANSFORM_ERROR_BOUND_PX, 24 px), so real cover crops
failed on crowd and print faces the shot's records are
not about. Containment now binds the faces the shot's
records are about — the face stage's recorded boxes for
the asset (matched by IoU), plus the camera's target —
at the proven 24 px tolerance; incidental detections
are measured and reported on the face record
(incidental_findings), not bound. A face lying fully
off-screen binds only the target, or a face the focal
aims at that is off-screen at both states (the Z-A
subject shape); a non-target face that leaves the frame
cleanly as the camera zooms to its subject is not a
cut. Corollary for the adapter: a carrier whose faces
are ALL immaterial (below MATERIAL_FRAC at both states,
none the focal's aim) carries no zoom-framing claim —
the adapter records it OUT_OF_SCOPE on the measured
maximum; a material face (the round-6 subject floor,
0.20) keeps the Z3 INCOMPLETE. The E14 control and its
residuals are recorded in docs/DECISIONS.md (round 9).
"""

import face_overlap as fo

TOL_DY = 0.25
END_FACE_MAX_FRAC = 0.75
ASSET_FACE_MAX_SHARE = 0.60
ENGAGE_FRAC = 0.25
ASSET_MARGIN_FRAC = 0.10
_EPS = 1e-6

BAND_CENTRE = (fo.EYE_BAND_FRac[0] + fo.EYE_BAND_FRac[1]) / 2.0


def _eye_frac(face):
    """The face's eye height as a fraction of its box
    height: landmark mean when the face layer's own eye
    path trusts the landmarks, else the band centre."""
    if fo.eye_path(face) == "landmarks":
        lm = face.get("landmarks") or []
        eyes = [p for p in lm[:2]
                if isinstance(p, (list, tuple)) and len(p) >= 2]
        if len(eyes) == 2:
            ey = (float(eyes[0][1]) + float(eyes[1][1])) / 2.0
            return (ey - float(face["y"])) / float(face["h"])
    return BAND_CENTRE


def _last_frame(duration_s, fps=30):
    """The last RENDERED frame of the shot (gate repair
    Z6): a shot of duration_s at fps renders
    round(duration_s * fps) frames, numbered from 0, so
    the last is that count minus one. The chain's u at
    that frame is the renderer's spring state; the u = 1
    limit is a frame that never ships."""
    total = int(round(max(duration_s, 0.0) * fps))
    return max(total - 1, 0), total


END_FACE_X_MIN_VISIBLE_FRAC = 0.5

#: Prong (b4) containment tolerance, in frame pixels.
#: Round 9 recalibration: the tolerance is the chain's
#: own proven transform-error bound (face_overlap's
#: TRANSFORM_ERROR_BOUND_PX) — the largest divergence
#: between this model and the renderer that the face
#: layer's proofs establish. The original half-pixel
#: line sat 48x inside that bound, so it failed real
#: cover crops for model error, not for framing (E15_06's
#: crowd face, cut 16.7 px at the end state of a gentle
#: drift, is the specimen). A cut deeper than the proven
#: bound is a framing fact; a shallower one is not
#: distinguishable from the model's own error.
CONTAINMENT_TOL_PX = fo.TRANSFORM_ERROR_BOUND_PX

#: The EYE_OUT_OF_FRAME point test keeps its own line:
#: the pre-round-9 pixel tolerance. The 24 px bound
#: governs a face BOX's overflow — where the model's
#: box-placement error lives — but an eye is a point:
#: the Z-E attack pinned an eye centre 17 px past the
#: edge as a lost eye, and an eye centre past the edge
#: is not rendered however the box error reads. The
#: eye rule was calibrated by its own attack and round
#: 9 does not move it.
EYE_OUT_TOL_PX = 0.5

#: Round 9: a face is MATERIAL to the zoom layer when
#: its derived height at either state reaches this
#: fraction of the frame height — the round-6 subject
#: floor (the 0.20-fill cut face of R6-Z2 is a subject;
#: a crowd face at 0.13 is not). Below it, and not the
#: focal's aim, a face is background: measured and
#: reported, owned by the face layer's plate rules.
MATERIAL_FRAC = 0.20

#: Round 9: a zoom-enumerated face is one of the shot's
#: RECORDED faces when it matches a face-stage record
#: box for the asset at this IoU (raw asset coordinates;
#: the two enumerations run at different magnifications,
#: so the same face's boxes differ by detector noise,
#: not by identity).
RECORDED_IOU_MIN = 0.5

#: Prong (b4)'s materiality line for a face the fill
#: prongs did NOT engage: the widened reach (Z-A/Z-B)
#: judges containment past ENGAGE_FRAC, but a recorded
#: box whose derived height at a state is under a tenth
#: of the frame height is a background speck — cover
#: fit crops those in ordinary photography, and the
#: face layer, not this gate, owns them. At or above
#: the line the box is a face the framing can lose.
CONTAINMENT_MIN_FRAC = 0.10


def assess_face(iw, ih, face, focal, camera, width, height,
                duration_s, chain=None, is_target=True,
                containment_bound=True, bind_fully_off=True):
    """Judge ONE recorded face under one shot's camera.
    Returns a dict: engaged (end-state engagement), judged
    (materially present at either state), dy (prong a,
    face heights), end_h_frac / start_h_frac (b1),
    start_shows (b2), asset_share (b3), violations (rule
    names). Pure geometry via the face layer's own chain —
    the photo chain by default, the DocPage chain when the
    adapter injects it (supplement S6: the axes scale
    independently there, so heights read the y scale and
    widths the x scale) — evaluated at frame 0 and at the
    last rendered frame.

    Round 9 scoping (assess_shot computes the flags; the
    defaults reproduce the pre-round-9 verdicts for direct
    callers): is_target — the eye-target prongs (a)/(a2)
    bind only the carrier's target face; containment_bound
    — the containment prongs bind only the faces the
    shot's records are about (an unbound face's would-be
    containment rules are reported as incidental_findings
    instead); bind_fully_off — FACE_FULLY_OFF_SCREEN binds
    the target, or a face the focal aims at that is
    off-screen at both states."""
    fx = float(face["x"]); fy = float(face["y"])
    fw = float(face["w"]); fh = float(face["h"])
    if chain is None:
        chain = fo.photo_chain(iw, ih, focal, camera, width,
                               height)
    fps = 30
    last_frame, total = _last_frame(duration_s, fps)
    ax0, ay0, bx0, by0 = chain.at(0, total, duration_s, fps)
    ax1, ay1, bx1, by1 = chain.at(last_frame, total,
                                  duration_s, fps)
    if ay0 <= 0 or ay1 <= 0 or ax1 <= 0:
        # Supplement S9: a degenerate recorded camera
        # (scaleFrom 0) maps no frame — a named refusal
        # the adapter converts to INCOMPLETE, never a
        # ZeroDivisionError traceback.
        raise ValueError(
            "degenerate camera chain: a non-positive "
            "scale maps no frame")
    end_h_frac = fh * ay1 / height
    start_h_frac = fh * ay0 / height
    engaged = end_h_frac >= ENGAGE_FRAC - _EPS
    judged = engaged or start_h_frac >= ENGAGE_FRAC - _EPS
    out = {"face": face, "source": face.get("source"),
           "engaged": engaged, "judged": judged,
           "end_h_frac": end_h_frac,
           "start_h_frac": start_h_frac,
           "asset_share": fh / ih if ih else None,
           "dy": None, "start_shows": [], "violations": [],
           "incidental_findings": [],
           "overflow_start_px": None,
           "overflow_end_px": None,
           "off_screen_start": False,
           "off_screen_end": False}
    # prong (b1), start state (gate repair Z4): the fill
    # cap binds the opening framing as it binds the end —
    # a face filling the frame is materially present by
    # definition, so this prong needs no engagement test.
    if start_h_frac > END_FACE_MAX_FRAC + _EPS:
        out["violations"].append("START_FACE_FILL")
    # prong (b4) FACE CONTAINMENT (third + fourth
    # re-attacks, 2026-12-05): the face box at BOTH
    # camera states, judged past the fill threshold —
    # a face intersecting the frame is materially
    # present at that state whatever its derived fill
    # reads, and a face lying entirely outside a state
    # is a subject the framing has lost. The eye point
    # is recorded per state and judged on the same
    # reach (EYE_OUT_OF_FRAME).
    def _state_box(ax, ay, bx, by):
        return (ax * fx + bx, ay * fy + by,
                ax * (fx + fw) + bx, ay * (fy + fh) + by)

    def _overflow(box):
        sx0, sy0, sx1, sy1 = box
        if min(sx1, float(width)) - max(sx0, 0.0) <= 0 \
                or min(sy1, float(height)) - max(sy0, 0.0) <= 0:
            return None
        return max(0.0, -sx0, sx1 - width, -sy0,
                   sy1 - height)

    box0 = _state_box(ax0, ay0, bx0, by0)
    box1 = _state_box(ax1, ay1, bx1, by1)
    out["overflow_start_px"] = _overflow(box0)
    out["overflow_end_px"] = _overflow(box1)
    out["off_screen_start"] = out["overflow_start_px"] is None
    out["off_screen_end"] = out["overflow_end_px"] is None
    # The widened reach binds PHOTO carriers, whose
    # recorded face is the shot's subject. A DocPage's
    # subject is the page — a printed portrait the doc
    # camera travels away from is not broken framing —
    # so doc-chain faces take the prong on the judged
    # (engagement) reach only, as before. On the photo
    # reach, a state judges the face when the face is
    # judged (fill prongs) or its derived height at
    # that state clears CONTAINMENT_MIN_FRAC.
    def _reach(state_idx):
        if chain.kind == "doc":
            return judged
        h_frac = (start_h_frac, end_h_frac)[state_idx]
        return judged or h_frac >= CONTAINMENT_MIN_FRAC - _EPS

    # Round 9: FACE_FULLY_OFF_SCREEN binds only where
    # bind_fully_off says the framing can lose this face
    # (the target, or a focal-aimed face off-screen at
    # both states). A non-target face that is off-screen
    # at one state only has left the frame cleanly — the
    # overflow fields above still record the measurement.
    if bind_fully_off and (
            (out["off_screen_start"] and _reach(0)) or
            (out["off_screen_end"] and _reach(1))):
        out["violations"].append("FACE_FULLY_OFF_SCREEN")
    _partial = (out["overflow_start_px"] is not None
                and out["overflow_start_px"]
                > CONTAINMENT_TOL_PX
                and _reach(0)) or \
        (out["overflow_end_px"] is not None
         and out["overflow_end_px"] > CONTAINMENT_TOL_PX
         and _reach(1))
    if _partial:
        # Round 9: a partial cut binds the faces the
        # shot's records are about; an incidental face's
        # cut is measured and reported, not bound.
        if containment_bound:
            out["violations"].append("FACE_OUT_OF_FRAME")
        else:
            out["incidental_findings"].append(
                "FACE_OUT_OF_FRAME")
    # Round 4 (seventh re-attack, Z-E): BOTH eyes are
    # judged, not the eye-line centre — a face can sit
    # half out of frame horizontally with its centre
    # inside and one eye gone. The eye points are the
    # recorded landmarks when the face layer's eye path
    # trusts them, else the box's eye band (0.30 / 0.70
    # of the box width at the band-centre height).
    def _eye_points():
        if fo.eye_path(face) == "landmarks":
            lm = face.get("landmarks") or []
            eyes = [p for p in lm[:2]
                    if isinstance(p, (list, tuple))
                    and len(p) >= 2]
            if len(eyes) == 2:
                return [(float(p[0]), float(p[1]))
                        for p in eyes]
        band_y = fy + fh * BAND_CENTRE
        return [(fx + 0.30 * fw, band_y),
                (fx + 0.70 * fw, band_y)]

    _eye_out = False
    for state_idx, ((ax, ay, bx, by), ov) in enumerate((
            ((ax0, ay0, bx0, by0), out["overflow_start_px"]),
            ((ax1, ay1, bx1, by1), out["overflow_end_px"]))):
        if ov is None or not _reach(state_idx):
            continue
        for px, py in _eye_points():
            ex = ax * px + bx
            ey = ay * py + by
            if ex < -EYE_OUT_TOL_PX \
                    or ex > width + EYE_OUT_TOL_PX \
                    or ey < -EYE_OUT_TOL_PX \
                    or ey > height + EYE_OUT_TOL_PX:
                _eye_out = True
    if _eye_out:
        # Round 9: the target's eyes are the (a) family's
        # own concern and always bind; a non-target face's
        # eyes bind on the containment reach only when the
        # face is one the shot's records are about.
        if is_target or containment_bound:
            out["violations"].append("EYE_OUT_OF_FRAME")
        else:
            out["incidental_findings"].append(
                "EYE_OUT_OF_FRAME")
    # Round 4 (seventh re-attack, Z-D): the early return
    # keys on JUDGED, not engaged — a face materially
    # present at the start state (a zoom-out's opening
    # framing) is judged by every prong below; returning
    # on `not engaged` let a zoom-out aimed at the feet
    # (dy +7.42) leave unjudged because its end height
    # read 0.2489, a hair under the engagement line. The
    # return now applies only to a genuinely unjudged
    # face, whose INCOMPLETE path the adapter owns.
    if not judged:
        return out
    # prong (a): frame centre at the end state, in raw px.
    # dy is MEASURED for every judged face (the record
    # keeps it) but BINDS only the carrier's target face
    # (round 9) — a camera has one target.
    cy_raw = (height / 2.0 - by1) / ay1
    dy = (cy_raw - fy) / fh - _eye_frac(face)
    out["dy"] = dy
    if is_target and abs(dy) > TOL_DY + _EPS:
        out["violations"].append("EYE_TARGET")
    # prong (a2) EYE_TARGET_X (supplement S7): prong (a)
    # gates Y only, and within the validator's legal tx
    # bounds (|tx| <= 10) a pan can still push the judged
    # face fully off-screen horizontally. The end state
    # must keep the face substantially inside the frame:
    # its centre inside the frame's horizontal span and
    # at least END_FACE_X_MIN_VISIBLE_FRAC of its width
    # visible. X POSITION stays a composition choice —
    # this prong refuses only disappearance.
    sx0 = ax1 * fx + bx1
    sx1 = ax1 * (fx + fw) + bx1
    visible_x = min(sx1, float(width)) - max(sx0, 0.0)
    centre_x = (sx0 + sx1) / 2.0
    if is_target and (
            centre_x < -_EPS or centre_x > width + _EPS
            or visible_x < END_FACE_X_MIN_VISIBLE_FRAC
            * (sx1 - sx0) - _EPS):
        out["violations"].append("EYE_TARGET_X")
    # prong (b1): the end frame must not be a face fill
    if end_h_frac > END_FACE_MAX_FRAC + _EPS:
        out["violations"].append("END_FACE_FILL")
    # prong (b2): the start must show more than the face
    # alone when the asset holds more
    win_top = (0.0 - by0) / ay0
    win_bot = (height - by0) / ay0
    sides = []
    if fy >= ASSET_MARGIN_FRAC * fh:
        sides.append("top")
    if ih - (fy + fh) >= ASSET_MARGIN_FRAC * fh:
        sides.append("bottom")
    shows = []
    if win_top < fy - 1e-9:
        shows.append("top")
    if win_bot > fy + fh + 1e-9:
        shows.append("bottom")
    out["start_shows"] = shows
    if sides and not (set(sides) & set(shows)):
        out["violations"].append("START_HIDES_BODY")
    # prong (b3): the asset itself must not be a face crop
    if out["asset_share"] is not None and \
            out["asset_share"] >= ASSET_FACE_MAX_SHARE - _EPS:
        out["violations"].append("ASSET_FACE_CROP")
    return out


def _box_iou(a, b):
    """IoU of two (x0, y0, x1, y1) boxes."""
    x0 = max(a[0], b[0]); y0 = max(a[1], b[1])
    x1 = min(a[2], b[2]); y1 = min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    union = (a[2] - a[0]) * (a[3] - a[1]) \
        + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def assess_shot(iw, ih, faces, focal, camera, width, height,
                duration_s, chain=None, recorded_boxes=None):
    """Judge EVERY recorded face of a shot (gate repair
    Z2 — the dominant-only selection let a larger manual
    box displace the real face). Returns {state,
    dominant, assessments} where state is PASS / FAIL /
    NO_DOMINANT_FACE (faces recorded, none judged) /
    NO_FACE (no faces recorded at all). The adapter maps
    the last two to INCOMPLETE on an in-scope carrier —
    they are not verdicts and never a pass. `dominant`
    (the largest derived height at the end state) is kept
    as a reporting convenience only; it carries no part
    of the verdict. `chain` injects the carrier's own
    transform (the DocPage chain for doc carriers,
    supplement S6); the photo chain is built from
    focal/camera when none is given.

    Round 9: every face is still ASSESSED (Z2 stands —
    no face's fill/containment verdict is displaced),
    but the eye-target prongs bind only the carrier's
    TARGET: the face the camera is authored on — when
    exactly one engaged detector face contains the
    focal point, that face; else the dominant engaged
    face among the DETECTOR faces (a manual_face row
    may add scrutiny, never become the camera's target
    in place of a detected face — the Z2 displacement
    in its round-9 form; with no judged detector face
    the dominant manual face is the target and the
    adapter's SOLE_MANUAL rule owns the verdict). When the
    target's eye line is outside the centre interval
    every legal focal can reach at the end state, the
    target's violations collapse to the single design
    verdict EYE_TARGET_UNREACHABLE (the assessment
    records the achievable dy interval): the shot is
    unsatisfiable-as-authored and the author re-treats
    it. `recorded_boxes` (the face stage's recorded
    boxes for the asset, raw px [x, y, w, h]) scopes
    containment to the faces the shot's records are
    about; None (the pure-assessor fixtures) binds
    containment on every face, as before round 9. The
    return also carries material_face_present: an
    unjudged face at/above MATERIAL_FRAC, or one the
    focal aims at that itself reaches
    CONTAINMENT_MIN_FRAC (in a dense crowd any focal
    lands inside some small face's box by chance; an
    aim is material only on a face big enough to aim
    at) — the adapter's Z3 line between an INCOMPLETE
    and a proven out-of-scope."""
    if not faces:
        return {"state": "NO_FACE", "dominant": None,
                "assessments": [],
                "material_face_present": False,
                "target": None}
    if chain is None:
        chain = fo.photo_chain(iw, ih, focal, camera, width,
                               height)
    fps = 30
    last_frame, total = _last_frame(duration_s, fps)
    maps = [chain.at(0, total, duration_s, fps),
            chain.at(last_frame, total, duration_s, fps)]
    ay1 = maps[1][1]

    def _geom(face):
        fx = float(face["x"]); fy = float(face["y"])
        fw = float(face["w"]); fh = float(face["h"])
        hs = []
        offs = []
        for (ax, ay, bx, by) in maps:
            hs.append(fh * ay / height)
            sx0 = ax * fx + bx; sy0 = ay * fy + by
            sx1 = ax * (fx + fw) + bx
            sy1 = ay * (fy + fh) + by
            offs.append(
                min(sx1, float(width)) - max(sx0, 0.0) <= 0
                or min(sy1, float(height)) - max(sy0, 0.0)
                <= 0)
        judged = hs[1] >= ENGAGE_FRAC - _EPS \
            or hs[0] >= ENGAGE_FRAC - _EPS
        return {"start_h": hs[0], "end_h": hs[1],
                "judged": judged, "off": offs}

    geoms = [_geom(f) for f in faces]
    focal_pt = None
    if isinstance(focal, dict) \
            and isinstance(focal.get("x"), (int, float)) \
            and isinstance(focal.get("y"), (int, float)):
        focal_pt = (float(focal["x"]) * iw,
                    float(focal["y"]) * ih)

    def _focal_inside(face):
        if focal_pt is None:
            return False
        return float(face["x"]) <= focal_pt[0] \
            <= float(face["x"]) + float(face["w"]) \
            and float(face["y"]) <= focal_pt[1] \
            <= float(face["y"]) + float(face["h"])

    def _recorded(face):
        if recorded_boxes is None:
            return True
        box = (float(face["x"]), float(face["y"]),
               float(face["x"]) + float(face["w"]),
               float(face["y"]) + float(face["h"]))
        for rb in recorded_boxes:
            rbox = (float(rb[0]), float(rb[1]),
                    float(rb[0]) + float(rb[2]),
                    float(rb[1]) + float(rb[3]))
            if _box_iou(box, rbox) >= RECORDED_IOU_MIN:
                return True
        return False

    # The target: the dominant engaged face, detector
    # faces first (Z2's lesson in round-9 form).
    judged_idx = [i for i, g in enumerate(geoms)
                  if g["judged"]]
    det_idx = [i for i in judged_idx
               if faces[i].get("source") != "manual"]
    pool = det_idx if det_idx else judged_idx
    target_idx = None
    if pool:
        # The camera is authored on the face its focal
        # aims at: when exactly one pooled face contains
        # the focal point, that face is the target (the
        # E15_05 twin examiners — dominance alone picked
        # the un-aimed twin by 0.00007 of frame height).
        aimed = [i for i in pool if _focal_inside(faces[i])]
        if len(aimed) == 1:
            target_idx = aimed[0]
        else:
            target_idx = max(
                pool, key=lambda i: (geoms[i]["end_h"],
                                     geoms[i]["start_h"],
                                     float(faces[i]["h"])))
    assessments = []
    for i, f in enumerate(faces):
        is_t = i == target_idx
        rec = _recorded(f)
        bind_off = is_t or (
            _focal_inside(f) and geoms[i]["off"][0]
            and geoms[i]["off"][1])
        a = assess_face(iw, ih, f, focal, camera, width,
                        height, duration_s, chain=chain,
                        is_target=is_t,
                        containment_bound=rec or is_t,
                        bind_fully_off=bind_off)
        a["is_target"] = is_t
        a["recorded"] = rec
        assessments.append(a)
    # Round 9 (b): the design verdict for a target no
    # legal focal can centre. The end-state centre is
    # affine in focal_y, so the two legal extremes bound
    # the reachable interval; focal_x does not move the
    # vertical centre in a photo chain.
    if target_idx is not None and focal_pt is not None \
            and getattr(chain, "kind", None) == "photo":
        tf = faces[target_idx]
        tfh = float(tf["h"])
        eye_line = float(tf["y"]) \
            + _eye_frac(tf) * tfh
        cys = []
        for fyv in (0.0, 1.0):
            ch = fo.photo_chain(
                iw, ih,
                {"x": float(focal["x"]), "y": fyv},
                camera, width, height)
            _ax, _ay, _bx, _by = ch.at(
                last_frame, total, duration_s, fps)
            cys.append((height / 2.0 - _by) / _ay)
        lo, hi = min(cys), max(cys)
        if eye_line < lo - TOL_DY * tfh - _EPS \
                or eye_line > hi + TOL_DY * tfh + _EPS:
            ta = assessments[target_idx]
            ta["violations"] = ["EYE_TARGET_UNREACHABLE"]
            ta["eye_target_unreachable"] = True
            ta["reachable_dy"] = [
                (lo - float(tf["y"])) / tfh
                - _eye_frac(tf),
                (hi - float(tf["y"])) / tfh
                - _eye_frac(tf)]
    material = any(
        max(g["start_h"], g["end_h"]) >= MATERIAL_FRAC - _EPS
        or (_focal_inside(f)
            and max(g["start_h"], g["end_h"])
            >= CONTAINMENT_MIN_FRAC - _EPS)
        for f, g in zip(faces, geoms))
    dom = max(faces, key=lambda f: float(f["h"]) * ay1)
    if any(a["violations"] for a in assessments):
        state = "FAIL"
    elif any(a["judged"] for a in assessments):
        state = "PASS"
    else:
        state = "NO_DOMINANT_FACE"
    return {"state": state, "dominant": dom,
            "assessments": assessments,
            "material_face_present": material,
            "target": faces[target_idx]
            if target_idx is not None else None}


def camera_moves(camera):
    """A camera record engages the gate iff it is present
    and non-identity (a scale or tx move)."""
    if not camera:
        return False
    return not (
        float(camera.get("scaleFrom", 1.0))
        == float(camera.get("scaleTo", 1.0))
        and float(camera.get("txFrom", 0.0))
        == float(camera.get("txTo", 0.0))
        and float(camera.get("tyFrom", 0.0))
        == float(camera.get("tyTo", 0.0)))


def vertical_overflow(iw, ih, width, height):
    """Cover-fit vertical overflow in px: <= 0 means the
    whole asset height is always visible and the focal y
    cannot move the framing (the no-op class)."""
    cs = max(width / iw, height / ih)
    return ih * cs - height


#: A bbox within this fraction of the frame in BOTH
#: dimensions IS the frame (round-3 P1). Layout emits the
#: exact frame; renderer rounding can shave a pixel — a
#: deliberate region inset leaves a visible margin, never
#: a hairline. 1919x1080 at 1920x1080 is 99.95% of the
#: frame: a backing, not a region.
FULL_FRAME_TOL_FRAC = 0.025


def is_region_carrier(bbox, width, height):
    """A manifest element is a REGION carrier iff its
    bbox is smaller than the frame — beyond tolerance —
    in either dimension (gate repair Z1; round-3 P1).
    layout gives EVERY element a bbox — a full-bleed
    photo's bbox IS the frame ({0, 0, 1920, 1080}) — so
    the mere presence of a bbox says nothing; before the
    Z1 repair the adapter's bbox branch marked all 70 of
    E14's full-bleed photo/map carriers OUT_OF_SCOPE and
    the gate judged nothing. The Z1 test then compared
    pixel-exactly, and the fifth re-attack exited through
    the 1px gap: every bbox rewritten to {0, 0, 1919,
    1080} read as "region", all 70 carriers skipped,
    engaged = 0, layer PASS. Region-ness is therefore
    not a pixel comparison: a bbox within
    FULL_FRAME_TOL_FRAC of the frame is full-frame, and
    the adapter additionally decides by ROLE — layout
    emits a photo/map element carrying the shot's camera
    record ONLY as the shot's backing (every emission
    site in layout.mjs pairs kind photo/map with the
    full-frame bbox and the camera), so a camera-carrying
    element is a carrier whatever its bbox claims."""
    if not isinstance(bbox, dict):
        return False
    try:
        w = float(bbox.get("w"))
        h = float(bbox.get("h"))
    except (TypeError, ValueError):
        return False
    return w < width * (1.0 - FULL_FRAME_TOL_FRAC) \
        or h < height * (1.0 - FULL_FRAME_TOL_FRAC)


def layer_pass_is_sound(layer):
    """Whether a zoom layer's PASS verdict is sound
    (round-3 P1): PASS with zero engaged carriers while
    carriers exist is impossible unless every carrier
    record carries a PROVEN out-of-scope verdict — a
    chain proof (the cover chain never crops), an
    enumeration proof (faces were enumerated; none
    engaged / no portrait on the page), or a standing
    attestation (a live no_face adjudication row). A
    record skipped by classification alone (the region
    label) is unproven by construction: scope_proven is
    False unless the adapter set it from one of those
    proofs, so any future skip label defaults to
    unsound. Returns (sound, reason). The adapter's
    aggregation and the preflight record writer both
    consult this — the invariant holds at the writer
    level too, not only inside the layer."""
    records = layer.get("shots") or []
    if layer.get("status") != "PASS":
        return True, None
    if any(r.get("state") in ("FAIL", "INCOMPLETE")
           for r in records):
        return False, ("the layer claims PASS over a "
                       "FAIL/INCOMPLETE carrier record")
    if (layer.get("shots_engaged") or 0) >= 1:
        return True, None
    if not records:
        return True, None
    unproven = [r for r in records
                if r.get("state") == "OUT_OF_SCOPE"
                and not r.get("scope_proven")]
    if unproven:
        return False, (
            f"{len(unproven)} carrier(s) stand "
            f"OUT_OF_SCOPE without a proven scope verdict "
            f"and no carrier was engaged — PASS by "
            f"emptiness is not a verdict (round-3 P1)")
    return True, None


def carrier_scope(iw, ih, camera, width, height):
    """Whether a full-bleed photo/map carrier is in the
    gate's scope, and if not, the proven reason (gate
    repair Z5). Returns (in_scope, reason).

    In scope: the camera moves AND the cover chain crops
    the asset height at some state of the move — the
    chain's max scale (cover * max(scaleFrom, scaleTo);
    the backdrop drift (half spring, half linear) is
    monotonic in u, so
    the extreme scale is an end state) times the asset
    height exceeds the frame height. The old test asked
    only whether COVER-FIT overflows, which excluded
    landscape assets a zoom still crops vertically about
    the centre (2400x1200 at 2x would score dy +1.895).

    Out of scope, proven inert: the camera is static, or
    at every instant of the move the whole asset height
    is visible (ih * max_scale <= frame height), so the
    focal y cannot select a vertical window at all —
    there is no zoom target to judge. That is the
    banknote-portrait class, narrowed from an assertion
    about cover-fit to a property of the whole chain."""
    if not camera_moves(camera):
        return False, "static camera"
    chain = fo.photo_chain(iw, ih, None, camera, width,
                           height)
    if ih * chain.max_scale() <= height + _EPS:
        return False, ("focal-y no-op: the cover chain "
                       "never crops the asset height — "
                       "the whole asset height is visible "
                       "at every instant")
    return True, None
