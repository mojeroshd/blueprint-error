#!/usr/bin/env python3
"""face_overlap.py — the face gate (v2.11, Class B rebuild).

No text plate / statement / card placed over a photographic
backing may cover a human face. The v2.10 gate detected on
the COMPOSITE key still and measured coverage against the
detected box at one probe frame; the OQ-12 evidence pack
measured that basis as broken: a frosted band over both eyes
at 8.27% of the box passes it (the area row cannot express
an eye rule), planted coverage dilutes on the detected box
(20% true reads 13.6–18.2%, so the 15% limit really trips
at ~20–30%), marginal faces fail SILENT (occlusion pushes
them under the score line and the gate reports no face at
all), and on E9_32 the composite detector returns a box
truncated by the very plate being judged (height −25…−38%,
score 0.52–0.61 vs 0.90 on the raw backing).

The rebuilt gate (values: OQ-12 RULING, decided by شورا from
the evidence pack BEFORE this build — never back-fitted):

  * ENUMERATION runs ONLY on the raw backing asset, at
    multiple scales (native, 0.5×, 0.25×, an on-screen-scale
    tiled pass when the shot magnifies its raw, 2× for small
    natives), unioned and deduped. Frame-side detection is
    never the enumerator. INGESTION IS CAPPED (programme
    item (i), F19): a backing whose long edge exceeds
    INGESTION_CAP_LONG_EDGE_PX is downscaled — a copy, for
    detection only; the asset file is never modified — and
    every detection is remapped back to raw coordinates
    through the same affine remap the scale passes use, so
    a recorded face box never moves (the capped-vs-native
    agreement is pinned by face_ingestion_cap_negative_
    tests on a real oversized portrait scan). A face is a
    raw detection at
    score >= 0.5; scores in [0.3, 0.5) are a REVIEW BAND —
    recorded, never silently dropped; scores in [0.5, 0.7)
    are faces carrying a REVIEW flag (marginal — landmark
    accuracy there is unproven). Zero faces is an explicit
    logged state. Manual additions are recorded rows.
  * GEOMETRY is DERIVED from the transform chain starting
    from the raw backing (ERRATA E-3) — cover-fit × focal ×
    the baked-spring camera for photos/maps, crop → view ×
    the spring cam/zoom for documents — as a general 2D
    affine map per frame; the derived box is the tightest
    axis-aligned box around the mapped raw box (no
    composite-detector slack enters the area denominator).
  * A face is PROTECTED iff its derived on-screen width
    reaches >= 2% of frame width (the maximum over the
    shot, per frame along the camera path). Faces at
    1.5–2% are GLANCE records: logged, not protected.
  * LANDMARK rule: covering EITHER EYE or the MOUTH is a
    violation at any area (mouth added E21 correction
    round 2, owner 2026-12-15: quote plates over Nixon's
    mouth passed because only eyes were judged). Each eye
    is a disk of radius 10% of the derived face width;
    the mouth is the YuNet mouth-corner segment (landmarks
    3-4) judged as disks at both corners and the midpoint,
    radius 8% of face width, with the covered fraction of
    the mouth segment recorded. Occluders are dilated by
    the shot's transform-error bound before the test.
    Landmark validity fails closed: unreliable landmarks
    (profile geometry) fall back to the EYE BAND (0.34-0.37
    of box height) and MOUTH BAND (0.72-0.85); only when
    neither can be evaluated is the face INCOMPLETE.
  * REQUIRE-FACE (E21+): a portrait/quote/name shot whose
    backing enumerates no protected face is a violation
    (rule no-face-registered), never a silent NO_FACES —
    the E21_10 pool record carried no face for Nixon
    because single-scale detection scored 0.555.
  * AREA rule: the UNION of all occluders covering >= 15%
    of the derived true box is a violation. When the frame
    edge crops a face, the denominator is the VISIBLE
    portion; the floor still reads the full derived width;
    the frame crop itself is not occlusion.
  * Every backing asset is enumerated, including faces
    printed inside document scans. No raw backing (or a
    backing on which floor-sized faces cannot be resolved)
    is INCOMPLETE — never a pass, never "no face".
  * Depictions on objects (coin portraits, statues,
    engravings) take the recorded adjudication path, as
    before. A FALSE FACE (poster, statue, pattern) is
    excused only by an item-9 adjudication carrying the
    gate's own re-detection at the gate-FIXED parameters
    plus a viewed-crop receipt — never an author-written
    pass row. The same discipline extends to cross-check
    events (F-1b): a persistent texture feature of a
    registered backing that corroborates across probe
    stills is excused only by a row naming the event whose
    raw PREIMAGE on that carrier re-detects faceless at
    the gate-fixed parameters, with a viewed crop of the
    still itself as the receipt.
  * Fail closed: when cv2 or the model is unavailable the
    check raises FaceCheckUnavailable — a gate that cannot
    run must never report a pass.
"""
import datetime
import json
import math
import sys
from pathlib import Path

TOOL_ID = "face_overlap/2.11"
MODEL_NAME = "face_detection_yunet_2023mar.onnx"
MODEL_PATH = (Path(__file__).resolve().parent.parent
              / "assets" / MODEL_NAME)

# --- the OQ-12 ratified values (inputs, not tunables) ------
SCORE_THRESHOLD = 0.5        # a face, on the raw backing
REVIEW_BAND_MIN = 0.3        # [0.3, 0.5): recorded, not faces
MARGINAL_REVIEW_MAX = 0.7    # [0.5, 0.7): faces, REVIEW flag
FACE_FLOOR_FRAC = 0.02       # protected at >= 2% of frame width
GLANCE_FLOOR_FRAC = 0.015    # 1.5–2%: glance records
COVERAGE_LIMIT = 0.15        # area rule, on the derived true box
EYE_DISK_RADIUS_FRAC = 0.10  # of the derived face width
MOUTH_DISK_RADIUS_FRAC = 0.08  # of the derived face width
MOUTH_BAND_FRAC = (0.72, 0.85)  # mouth strip, box-height frac
MOUTH_PLAUSIBLE_HEIGHT = (0.55, 0.98)
FACE_OCCLUSION_BLOCKING_FROM_EPISODE = 2  # era skip removed 2026-12-25
# The shot's transform-error bound (evidence pack §4: the
# derived centre lands within 3–24 px of the measured one on
# the clean shipped shot) — occluders are dilated by this
# before the landmark test, so derivation slack cannot flip
# a verdict. Stated at 1920 frame width, scaled linearly.
TRANSFORM_ERROR_BOUND_PX = 24.0
TRANSFORM_ERROR_REF_WIDTH = 1920.0
# Eye-band fallback strip (pack §3: frontal eyes sit at
# 0.34–0.37 of box height).
EYE_BAND_FRac = (0.34, 0.37)
# Landmark reliability: frontal faces measure inter-eye
# distance 0.45–0.47 of box width; the shipped profile
# measures 0.136 with its landmarks clustered on one side.
# Below this fraction the landmarks are treated as
# unreliable and the eye band decides (measured, pack §3 +
# the batch-6 landmark probe).
EYE_RELIABILITY_MIN_INTEREYE_FRAC = 0.25
EYE_PLAUSIBLE_HEIGHT = (0.15, 0.55)
# The pack's raw-side supplement: native faces are detected
# down to ~11 px wide on shipped crowd photos. A shot whose
# floor-equivalent native width falls below this cannot
# certify "no face" when nothing is resolved.
NATIVE_DETECT_MIN_PX = 11.0
ADJUDICATION_IOU = 0.3

# Ingestion cap (programme item (i), F19): a native YuNet
# pass over an 80 MP archival scan (10016x8011) allocates
# several GB and OOM-killed still_preflight three times on
# E12 (RSS 73 MB -> 6.1 GB in ~30 s); E12's per-episode
# answer rewrote the assets at 4096 px, originals preserved.
# The standing fix lives here instead: detection ingests a
# COPY downscaled to this long edge (the asset is never
# modified) and every detection is remapped back to raw
# coordinates. 4000 px keeps the full pass set's peak near
# the measured ~1.3 GB on a 10008x7752 original (whose
# uncapped pass is OOM-killed on this VM) while a
# 1920x1080 frame never samples more than ~3264 px across,
# so no gate-visible detail is lost (the capped-vs-native
# box agreement is pinned by
# face_ingestion_cap_negative_tests.py).
INGESTION_CAP_LONG_EDGE_PX = 4000

# The gate-FIXED re-detection parameter set (item 9): an
# adjudication's re-detection proof stands only when it
# names exactly this set — the gate's own enumeration
# parameters: the full multi-scale pass set enumeration
# itself runs (native, 0.5x, 0.25x, the onscreen-tiles
# pass at the carrier's own magnification, 2x for small
# natives). Batch 17 (G-4): the set previously ran the
# enumeration core at magnification 1.0, so the
# onscreen-tiles pass — the one pass that finds a small
# face on a magnified carrier — never ran in
# re-detection, and a false_face row could stand on a
# face enumeration itself had found. The id is
# unchanged: the set only ever gets STRONGER, and the
# gate re-derives every proof itself at verdict time,
# so a row that stood under the weaker search is
# re-judged under this one, never grandfathered by it.
REDETECTION_PARAMS_ID = "gate-fixed/1"
REDETECTION_PARAMS = {
    "params_id": REDETECTION_PARAMS_ID,
    "detector": "yunet-2023mar",
    "score_threshold": SCORE_THRESHOLD,
    "nms_threshold": 0.3,
    "top_k": 5000,
    "input": "raw-backing, enumeration pass set "
             "(native / 0.5x / 0.25x / onscreen-tiles "
             "at the carrier magnification / 2x "
             "small-native), ingested through the "
             "4000 px long-edge cap (programme item "
             "(i)) with detections remapped to raw "
             "coordinates",
}

ENUMERATION_SCORE_FLOOR = REVIEW_BAND_MIN  # detector creation


class FaceCheckUnavailable(Exception):
    """The detector cannot run here (no cv2, no model). The
    caller must fail closed, never treat this as a pass."""


class FaceDataError(Exception):
    """A named validation error in the gate's input data
    (e.g. a malformed occluder row). The caller reports it
    as a validation failure — never a traceback, never a
    pass."""


# --- detector ------------------------------------------------

_detectors = {}


def _get_detector(width, height, score_threshold):
    key = score_threshold
    try:
        import cv2
    except ImportError as exc:
        raise FaceCheckUnavailable(
            "opencv (cv2) is not importable — the face check "
            "cannot run; install opencv-python-headless") from exc
    if not MODEL_PATH.is_file():
        raise FaceCheckUnavailable(
            f"the YuNet model is missing from the toolchain "
            f"assets ({MODEL_PATH}) — the face check cannot "
            f"run")
    det = _detectors.get(key)
    if det is None:
        try:
            det = cv2.FaceDetectorYN.create(
                str(MODEL_PATH), "", (width, height),
                score_threshold=score_threshold,
                nms_threshold=0.3, top_k=5000)
        except Exception as exc:  # cv2.error on a bad model
            raise FaceCheckUnavailable(
                f"the YuNet model failed to load: {exc}"
            ) from exc
        _detectors[key] = det
    det.setInputSize((width, height))
    return det


def _apply_orientation(im, image_path=None):
    """Transpose a PIL image by its recorded orientation.
    THE one authority (Batch 17, B17-6 / Hark G-3):
    ImageOps.exif_transpose — the same call bake_grade,
    still_preflight and the renderer make, so detection
    and derivation can never judge different dimensions
    of the same file.

    The Batch 16 XMP fallback this replaces regex-
    searched the WHOLE RAW FILE for tiff:Orientation
    when EXIF carried none. Executed evidence (Hark
    G-3, re-verified at this batch): a PNG whose tEXt
    Comment chunk merely MENTIONS tiff:Orientation="6"
    was rotated by detection and not by any derivation
    path — the two paths judged different dimensions
    of one file. The fallback's premise does not hold
    on this stack: no other reader honours raw XMP
    text, and where a genuine XMP packet exists
    Pillow folds it into getexif (the iTXt fixture's
    EXIF reads 6), so exif_transpose already honours
    every orientation any other path can see. A
    regex over raw bytes is not an orientation
    authority; it is a second one, and it is gone."""
    from PIL import ImageOps
    return ImageOps.exif_transpose(im)


def _read_image(image_path):
    try:
        import cv2
    except ImportError as exc:
        raise FaceCheckUnavailable(
            "opencv (cv2) is not importable — the face check "
            "cannot run") from exc
    # Batch 16 (E6 partial): detection reads the image AS
    # PRESENTED — orientation applied through the one
    # transpose authority (ImageOps.exif_transpose;
    # Batch 17 removed the raw-file XMP regex fallback,
    # see _apply_orientation) before the detector sees
    # a pixel. cv2.imread applies neither, so the read
    # goes through PIL and converts to the BGR layout
    # the detector stack expects.
    try:
        from PIL import Image
        with Image.open(str(image_path)) as im:
            im = _apply_orientation(im, image_path)
            rgb = im.convert("RGB")
            import numpy as np
            img = cv2.cvtColor(np.asarray(rgb),
                               cv2.COLOR_RGB2BGR)
    except Exception:
        img = cv2.imread(str(image_path))
    if img is None:
        raise FaceCheckUnavailable(
            f"cannot read image {image_path} for face "
            f"detection")
    return img


def _detect_on_image(img, score_threshold):
    """All detections at the given threshold on an in-memory
    image: [{x, y, w, h, score, landmarks}] in image pixels.
    Landmarks are YuNet's five points (right eye, left eye,
    nose, right mouth, left mouth)."""
    h, w = img.shape[:2]
    det = _get_detector(w, h, score_threshold)
    _, faces = det.detect(img)
    out = []
    if faces is not None:
        for row in faces:
            lm = [(float(row[4 + 2 * i]), float(row[5 + 2 * i]))
                  for i in range(5)]
            out.append({
                "x": float(row[0]), "y": float(row[1]),
                "w": float(row[2]), "h": float(row[3]),
                "score": float(row[14]), "landmarks": lm,
            })
    return out


def _cap_for_detection(img):
    """The ingestion cap (programme item (i)): (image the
    detector may see, factor). An image whose long edge
    exceeds INGESTION_CAP_LONG_EDGE_PX is downscaled — a
    copy; the caller's image and the asset on disk are
    never modified — and the factor (< 1) is what every
    detection on the copy must be remapped by (see
    _remap). At or under the cap the image passes through
    untouched with factor 1.0, so an under-cap input's
    detection path is byte-identical to the pre-cap gate."""
    h, w = img.shape[:2]
    long_edge = max(w, h)
    if long_edge <= INGESTION_CAP_LONG_EDGE_PX:
        return img, 1.0
    import cv2
    factor = INGESTION_CAP_LONG_EDGE_PX / long_edge
    capped = cv2.resize(
        img, (max(1, round(w * factor)),
              max(1, round(h * factor))),
        interpolation=cv2.INTER_AREA)
    return capped, factor


def detect_faces_review(image_path):
    """Review-band detections (score >= 0.3): presence evidence
    for the eye-framing absence judgement — a weak detection
    still proves a face is in frame (E21_21 mid). Served
    through the content-keyed detection cache (see
    _cached_detection): identical bytes, identical result."""
    return _cached_detection("detect_faces_review", image_path,
                             (), _detect_faces_review_uncached)


def _detect_faces_review_uncached(image_path):
    img = _read_image(image_path)
    img, factor = _cap_for_detection(img)
    dets = _detect_on_image(img, 0.3)
    if factor != 1.0:
        dets = _remap(dets, factor)
    return dets


def detect_faces(image_path):
    """All detections at score >= SCORE_THRESHOLD on one
    image, as [{x, y, w, h, score, landmarks}] in image
    pixels. (The composite cross-check and the seal's
    matcher consume this; enumeration is enumerate_backing.)
    An oversized image is ingested through the cap
    (programme item (i)); the returned boxes are in the
    ORIGINAL image's coordinates either way. Served through
    the content-keyed detection cache (see _cached_detection).
    """
    return _cached_detection("detect_faces", image_path, (),
                             _detect_faces_uncached)


def _detect_faces_uncached(image_path):
    img = _read_image(image_path)
    img, factor = _cap_for_detection(img)
    dets = _detect_on_image(img, SCORE_THRESHOLD)
    if factor != 1.0:
        dets = _remap(dets, factor)
    return dets


# --- classification ------------------------------------------

def _iou(a, b):
    ax0, ay0 = a["x"], a["y"]
    ax1, ay1 = ax0 + a["w"], ay0 + a["h"]
    bx0, by0 = b["x"], b["y"]
    bx1, by1 = bx0 + b["w"], by0 + b["h"]
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    if inter <= 0:
        return 0.0
    union = a["w"] * a["h"] + b["w"] * b["h"] - inter
    return inter / union if union > 0 else 0.0


def eye_path(face):
    """How this face's eyes may be judged: 'landmarks' when
    the YuNet eye landmarks are geometrically reliable,
    'band' when they are not (profile geometry, missing or
    implausible points — the eye-band strip decides), and
    'none' when neither can be evaluated (a degenerate box).
    Reliability is measured, not assumed: frontal faces
    carry inter-eye distance ~0.45 of box width with eyes at
    0.34–0.37 of box height; the shipped profile carries
    0.136 with clustered, lower landmarks."""
    w, h = face.get("w") or 0, face.get("h") or 0
    if w <= 0 or h <= 0:
        return "none"
    lm = face.get("landmarks")
    if not lm or len(lm) < 2:
        return "band"
    (rx, ry), (lx, ly) = lm[0], lm[1]
    for ex, ey in ((rx, ry), (lx, ly)):
        if not (math.isfinite(ex) and math.isfinite(ey)):
            return "band"
        if not (face["x"] <= ex <= face["x"] + w):
            return "band"
        rel_y = (ey - face["y"]) / h
        if not (EYE_PLAUSIBLE_HEIGHT[0] <= rel_y
                <= EYE_PLAUSIBLE_HEIGHT[1]):
            return "band"
    ied = abs(lx - rx) / w
    return ("landmarks" if ied
            >= EYE_RELIABILITY_MIN_INTEREYE_FRAC else "band")


def mouth_path(face):
    """How this face's mouth may be judged: 'landmarks'
    when the YuNet mouth corners (landmarks 3, 4) are
    geometrically reliable, 'band' when they are not
    (missing/implausible/profile-clustered points — the
    mouth-band strip decides), 'none' for a degenerate
    box. Reliability mirrors eye_path: corners inside the
    box, plausible height, and a mouth width that is a
    real fraction of the box (frontal ~0.35-0.45)."""
    w, h = face.get("w") or 0, face.get("h") or 0
    if w <= 0 or h <= 0:
        return "none"
    lm = face.get("landmarks")
    if not lm or len(lm) < 5:
        return "band"
    (rx, ry), (lx, ly) = lm[3], lm[4]
    for mx, my in ((rx, ry), (lx, ly)):
        if not (math.isfinite(mx) and math.isfinite(my)):
            return "band"
        if not (face["x"] - 0.1 * w <= mx
                <= face["x"] + 1.1 * w):
            return "band"
        rel_y = (my - face["y"]) / h
        if not (MOUTH_PLAUSIBLE_HEIGHT[0] <= rel_y
                <= MOUTH_PLAUSIBLE_HEIGHT[1]):
            return "band"
    if abs(lx - rx) / w < 0.12:
        return "band"
    return "landmarks"


def landmark_points(face):
    """The named YuNet landmarks a face record emits:
    eyes (0, 1), nose (2), mouth corners (3, 4) — raw
    coordinates, rounded; None when unmeasured. This is
    the emission pool/build consumers read; before E21
    round 2 the mouth corners were parsed by the detector
    and then dropped by every record writer."""
    lm = face.get("landmarks")
    if not lm or len(lm) < 5:
        return None
    names = ("right_eye", "left_eye", "nose",
             "right_mouth", "left_mouth")
    return {n: [round(float(x), 2), round(float(y), 2)]
            for n, (x, y) in zip(names, lm)}


def classify_detections(dets):
    """Classify scored raw detections (any scale, already
    mapped to raw coordinates) into faces (>= 0.5, with
    the marginal REVIEW flag and the eye path) and the
    review band ([0.3, 0.5) — recorded, never faces,
    never silently dropped). Pure function of the
    detections.

    SEED-ANCHORED clustering (v2.11 Batch 16, Class G —
    verify-b B3, report #4 N5/N6): the Batch 15 rule
    merged clusters TRANSITIVELY (any cross-pair IoU
    >= 0.3, repeated to fixpoint) and judged the full
    UNION box, so a chain of weak detections stretched
    the measured face far past the scored detection —
    a 20% plate read 0.1333 against the dilated union,
    and a false_face row matched on the union's junk
    extension excused a real 0.94 face. The measured
    box is now THE SCORED DETECTION'S box, extended
    only by detections of the SAME face under a stated
    rule: faces are seeded by detections >= 0.5 in
    score order; a detection joins a face only via
    IoU >= 0.3 WITH THE SEED BOX (never with another
    member — no chaining), joins AT MOST ONE face
    (the highest-scoring seed that claims it), and
    EXTENDS the box only when its centre lies inside
    the seed box expanded by 25% (12.5% per side).
    Landmarks are the seed's, always — never another
    member's. The H10 pair still unions under this
    rule (the truncated 400x200 @ 0.90 seed plus the
    full 400x400 @ 0.60 whose centre sits inside the
    expanded seed gives the true 400x400), while a
    forehead detection whose centre sits outside the
    expanded seed cannot stretch the box it merely
    overlaps. Review-band detections cluster by the
    same seed rule among themselves.

    Batch 17 (G-1): claiming and extending are the
    SAME act — a detection whose centre falls
    outside the expanded seed is not claimed at
    all (the pre-fix code claimed it and dropped
    it, silently). It seeds its own entry instead.
    Each face record carries its members; the eye
    judgement runs per member (see _evaluate_face),
    so a member's eyes are judged on the member's
    own geometry, never on the union's."""
    ordered = sorted(dets, key=lambda d: -d["score"])
    claimed = [False] * len(ordered)

    def _extend(seed, members):
        ex0 = seed["x"] - 0.125 * seed["w"]
        ey0 = seed["y"] - 0.125 * seed["h"]
        ex1 = seed["x"] + 1.125 * seed["w"]
        ey1 = seed["y"] + 1.125 * seed["h"]
        for j, d in enumerate(ordered):
            if claimed[j] or d is seed:
                continue
            if _iou(d, seed) < ADJUDICATION_IOU:
                continue
            cx = d["x"] + d["w"] / 2
            cy = d["y"] + d["h"] / 2
            if ex0 <= cx <= ex1 and ey0 <= cy <= ey1:
                claimed[j] = True  # joins at most one face
                members.append(d)
            # Batch 17 (B17-6, G-1): a detection the
            # seed overlaps (IoU >= 0.3) but does NOT
            # extend — its centre outside the expanded
            # seed box — is NOT claimed. The pre-fix
            # rule claimed it and then dropped it from
            # the members, so it vanished from every
            # record: at the executed geometry (a
            # truncated seed claiming the full
            # detection at IoU 0.44) the full face was
            # never judged and plates over both its
            # eyes PASSed; which face survived also
            # flipped with input order at tied scores.
            # Unclaimed, it seeds its own face (or
            # review-band entry) below and is judged
            # on its own geometry — no absorption
            # without extension, no silent drop.

    def _union(seed, members):
        x0 = min(d["x"] for d in members)
        y0 = min(d["y"] for d in members)
        x1 = max(d["x"] + d["w"] for d in members)
        y1 = max(d["y"] + d["h"] for d in members)
        rec = dict(seed)
        rec.update({"x": x0, "y": y0, "w": x1 - x0,
                    "h": y1 - y0, "score": seed["score"]})
        return rec

    faces, review_band = [], []
    for i, seed in enumerate(ordered):
        if claimed[i] or seed["score"] < SCORE_THRESHOLD:
            continue
        claimed[i] = True
        members = [seed]
        _extend(seed, members)
        face = _union(seed, members)
        # Batch 17 (B17-6): the members ride along —
        # the eye judgement runs PER MEMBER on each
        # member's own box and landmarks (see
        # _evaluate_face). The union box remains the
        # measured box for width/coverage (the
        # ratified seed-anchored rule); what changes
        # is only whose eyes are judged, and where.
        face["members"] = list(members)
        face["review"] = seed["score"] < MARGINAL_REVIEW_MAX
        face["eye_path"] = eye_path(face)
        face["mouth_path"] = mouth_path(face)
        face["source"] = "detector"
        faces.append(face)
    for i, seed in enumerate(ordered):
        if claimed[i] or not (REVIEW_BAND_MIN
                              <= seed["score"]
                              < SCORE_THRESHOLD):
            continue
        claimed[i] = True
        members = [seed]
        _extend(seed, members)
        review_band.append(_union(seed, members))
    return {"faces": faces, "review_band": review_band}


# --- multi-scale enumeration ---------------------------------

def _scaled(img, factor):
    import cv2
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, round(w * factor)),
                            max(1, round(h * factor))))


def _remap(dets, factor, off_x=0.0, off_y=0.0):
    out = []
    for d in dets:
        nd = {"x": d["x"] / factor + off_x,
              "y": d["y"] / factor + off_y,
              "w": d["w"] / factor, "h": d["h"] / factor,
              "score": d["score"],
              "landmarks": [(x / factor + off_x,
                             y / factor + off_y)
                            for (x, y) in d["landmarks"]]}
        out.append(nd)
    return out


def _enumerate_dets(img, max_magnification=1.0):
    """The multi-scale detection core (Batch 16, Class G,
    C9): every scale enumerate_backing searches, as raw
    detections mapped to image coordinates + the pass
    list + the ingestion record. Redetection consumes
    THIS core — before the split, redetection ran the
    detector once at native scale, so a face enumeration
    found at 0.5x or 2x could be 'not_found' by the very
    check meant to confirm it.

    Programme item (i): the image is ingested through
    _cap_for_detection FIRST; the pass set runs on the
    capped copy (its scales and the tiles magnification
    are ratios and keep their meaning), and every
    detection is remapped back to the original image's
    coordinates before returning, so callers see raw
    coordinates exactly as before. The ingestion record
    states whether the cap fired and by what factor."""
    native_h, native_w = img.shape[:2]
    img, cap_factor = _cap_for_detection(img)
    ingestion = {
        "capped": cap_factor != 1.0,
        "factor": cap_factor,
        "native_size": [native_w, native_h],
        "detection_size": [img.shape[1], img.shape[0]],
        "cap_long_edge_px": INGESTION_CAP_LONG_EDGE_PX,
    }
    h, w = img.shape[:2]
    dets, passes = [], []
    if cap_factor != 1.0:
        passes.append({"pass": "ingestion-cap",
                       "factor": cap_factor,
                       "from_size": [native_w, native_h],
                       "to_size": [w, h]})

    def run(name, image, factor, off=(0.0, 0.0)):
        found = _detect_on_image(image, ENUMERATION_SCORE_FLOOR)
        passes.append({"pass": name, "detections": len(found)})
        dets.extend(_remap(found, factor, off[0], off[1]))

    run("native", img, 1.0)
    run("downscale-0.5", _scaled(img, 0.5), 0.5)
    run("downscale-0.25", _scaled(img, 0.25), 0.25)
    if max_magnification > 1.05:
        import cv2
        big = _scaled(img, max_magnification)
        bh, bw = big.shape[:2]
        tile_w, tile_h = 1920, 1080
        step_x, step_y = 1440, 810  # 25% overlap
        count = 0
        ty = 0
        while True:
            tx = 0
            while True:
                tile = big[ty:ty + tile_h, tx:tx + tile_w]
                if tile.size:
                    found = _detect_on_image(
                        tile, ENUMERATION_SCORE_FLOOR)
                    count += len(found)
                    dets.extend(_remap(
                        found, max_magnification,
                        tx / max_magnification,
                        ty / max_magnification))
                if tx + tile_w >= bw:
                    break
                tx += step_x
            if ty + tile_h >= bh:
                break
            ty += step_y
        passes.append({"pass": "onscreen-tiles",
                       "detections": count})
    if w < 960:
        run("upscale-2x", _scaled(img, 2.0), 2.0)
    if cap_factor != 1.0:
        dets = _remap(dets, cap_factor)
    return dets, passes, ingestion


def enumerate_backing(image_path, max_magnification=1.0):
    """Enumerate faces on the RAW backing asset, at multiple
    scales, unioned: native; 0.5× and 0.25× downscales (the
    measured profile dead band dies here — the planted
    profile invisible at native and in native tiles is found
    at 0.552/0.651 by the downscale passes); an on-screen-
    scale tiled pass when the shot magnifies its raw (every
    face also evaluated at its effective on-screen scale);
    2× for small natives. Returns {faces, review_band,
    passes, ingestion} with every face's raw box, score,
    landmarks, REVIEW flag and eye path; ingestion records
    the programme-(i) cap (whether it fired, the factor,
    the native and detection sizes). Raises
    FaceCheckUnavailable when the detector cannot run.
    Served through the content-keyed detection cache (see
    _cached_detection), keyed on the exact magnification."""
    return _cached_detection(
        "enumerate_backing", image_path,
        (repr(float(max_magnification)),),
        lambda path: _enumerate_backing_uncached(
            path, max_magnification))


def _enumerate_backing_uncached(image_path, max_magnification):
    img = _read_image(image_path)
    dets, passes, ingestion = _enumerate_dets(
        img, max_magnification)
    out = classify_detections(dets)
    out["passes"] = passes
    out["ingestion"] = ingestion
    return out



# --- content-keyed detection cache (perf pass 2026-12-23) ---
# YuNet is deterministic for a given (image bytes, model bytes,
# detector parameters, library build). The face stage, the
# face layer and the zoom layer used to re-run the whole
# multi-scale pass set on the same unchanged backings in every
# preflight run (~100 s of a ~180 s run on E26). Results are
# now memoised in-process and on disk, keyed by:
#   sha256(image bytes), sha256(model bytes), the public entry
#   point and its arguments, every detection constant, the
#   sha256 of THIS module's source (any code change empties the
#   cache by construction), and the cv2 / numpy / Pillow
#   versions.
# A hit returns a deep copy of exactly what the uncached call
# returned (pickle round-trip keeps floats, tuples and dict
# order bit-identical). Fail-closed behaviour is unchanged:
# cv2 must import and the model must exist BEFORE any lookup,
# so a missing detector still raises FaceCheckUnavailable.
# When a test or caller has replaced one of the detection
# internals, the cache steps aside and the call runs uncached.
# Disable with KB_FACE_CACHE=0; relocate with
# KB_FACE_CACHE_DIR (default: <repo>/.cache/face-detect, which
# .gitignore already excludes).
import copy as _copy
import hashlib as _hashlib
import os as _os
import pickle as _pickle

FACE_CACHE_SCHEMA = "face-detect-cache/1"
_FACE_CACHE_MEM = {}
_FACE_CACHE_STATS = {"hits_mem": 0, "hits_disk": 0,
                     "misses": 0, "bypassed": 0}
_MODEL_SHA_MEMO = {}
_SOURCE_SHA = None


def _cache_enabled():
    return _os.environ.get("KB_FACE_CACHE", "1") not in (
        "0", "off", "false", "no")


def _cache_dir():
    env = _os.environ.get("KB_FACE_CACHE_DIR")
    if env:
        return Path(env)
    return (Path(__file__).resolve().parents[2]
            / ".cache" / "face-detect")


def _file_sha256(path):
    h = _hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _model_sha256():
    p = Path(MODEL_PATH)
    st = p.stat()
    memo_key = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    sha = _MODEL_SHA_MEMO.get(memo_key)
    if sha is None:
        sha = _file_sha256(p)
        _MODEL_SHA_MEMO[memo_key] = sha
    return sha


def _source_sha256():
    global _SOURCE_SHA
    if _SOURCE_SHA is None:
        _SOURCE_SHA = _file_sha256(Path(__file__).resolve())
    return _SOURCE_SHA


def _internals_pristine():
    g = globals()
    return all(g.get(name) is fn
               for name, fn in _PRISTINE_INTERNALS.items())


def _cached_detection(entry, image_path, args, compute):
    """Run compute(image_path) through the detection cache."""
    if not _cache_enabled() or not _internals_pristine():
        _FACE_CACHE_STATS["bypassed"] += 1
        return compute(image_path)
    # Fail closed exactly as the uncached path would, before
    # any lookup: the detector must be able to run here.
    try:
        import cv2
    except ImportError as exc:
        raise FaceCheckUnavailable(
            "opencv (cv2) is not importable — the face check "
            "cannot run; install opencv-python-headless") from exc
    if not Path(MODEL_PATH).is_file():
        raise FaceCheckUnavailable(
            f"the YuNet model is missing from the toolchain "
            f"assets ({MODEL_PATH}) — the face check cannot "
            f"run")
    try:
        image_sha = _file_sha256(image_path)
    except OSError:
        # Unreadable path: let the uncached path raise its own
        # error, exactly as before.
        _FACE_CACHE_STATS["bypassed"] += 1
        return compute(image_path)
    import numpy
    import PIL
    key_doc = {
        "schema": FACE_CACHE_SCHEMA,
        "entry": entry, "args": list(args),
        "image_sha256": image_sha,
        "model_sha256": _model_sha256(),
        "module_sha256": _source_sha256(),
        "params": [SCORE_THRESHOLD, ENUMERATION_SCORE_FLOOR,
                   REVIEW_BAND_MIN, INGESTION_CAP_LONG_EDGE_PX,
                   0.3, 5000],
        "libs": [cv2.__version__, numpy.__version__,
                 PIL.__version__],
    }
    key = _hashlib.sha256(json.dumps(
        key_doc, sort_keys=True).encode()).hexdigest()
    hit = _FACE_CACHE_MEM.get(key)
    if hit is not None:
        _FACE_CACHE_STATS["hits_mem"] += 1
        return _copy.deepcopy(hit)
    cdir = _cache_dir()
    cfile = cdir / key[:2] / (key + ".pkl")
    try:
        blob = cfile.read_bytes()
        doc = _pickle.loads(blob)
        if isinstance(doc, dict) and doc.get("key") == key:
            value = doc["value"]
            _FACE_CACHE_MEM[key] = value
            _FACE_CACHE_STATS["hits_disk"] += 1
            return _copy.deepcopy(value)
    except FileNotFoundError:
        pass
    except Exception:
        pass  # unreadable entry: recompute and overwrite
    value = compute(image_path)
    _FACE_CACHE_STATS["misses"] += 1
    _FACE_CACHE_MEM[key] = _copy.deepcopy(value)
    try:
        cfile.parent.mkdir(parents=True, exist_ok=True)
        tmp = cfile.with_suffix(f".tmp{_os.getpid()}")
        tmp.write_bytes(_pickle.dumps(
            {"key": key, "key_doc": key_doc, "value": value},
            protocol=4))
        _os.replace(tmp, cfile)
    except Exception:
        pass  # cache is an optimisation; never a failure
    return value


def face_cache_stats():
    return dict(_FACE_CACHE_STATS)

# --- transform chains (E-3: derived, never asserted) ---------
# A chain maps raw asset pixels to frame pixels per frame as
# an affine map (ax, ay, bx, by): screen = (ax*qx + bx,
# ay*qy + by). The formulas mirror the renderer exactly
# (templates.tsx PhotoBg / DocPage + camera.mjs's baked
# spring); the batch-6 B-16 fixture proves the agreement
# against the real rendered E9 stills.

_SPRING_OMEGA = 6.0
_SPRING_RAW_END = 1 - (1 + _SPRING_OMEGA) * math.exp(-_SPRING_OMEGA)


def spring_progress(u):
    """camera.mjs springProgress: the normalized critically
    damped step response, 0 at u=0 and exactly 1 at u=1."""
    c = min(1.0, max(0.0, u))
    return (1 - (1 + _SPRING_OMEGA * c)
            * math.exp(-_SPRING_OMEGA * c)) / _SPRING_RAW_END


#: camera.mjs BACKDROP_SPRING_WEIGHT (2026-12-24).
BACKDROP_SPRING_WEIGHT = 0.5


def backdrop_progress(u):
    """camera.mjs backdropProgress: the photo/map backdrop
    drift, a 50/50 blend of the normalized spring and a
    linear ramp (2026-12-24 — the photo keeps moving to the
    cut). 0 at u=0, exactly 1 at u=1, monotone in [0, 1].
    DocPage zooms and event camera paths keep the pure
    spring_progress."""
    c = min(1.0, max(0.0, u))
    return (BACKDROP_SPRING_WEIGHT * spring_progress(c)
            + (1 - BACKDROP_SPRING_WEIGHT) * c)


def _lerp(a, b, p):
    return a + (b - a) * p


class _Chain:
    def __init__(self, kind, params, at_fn, max_scale,
                 cam_at_fn=None):
        self.kind = kind
        self.params = params
        self._at_fn = at_fn
        self._max_scale = max_scale
        self._cam_at_fn = cam_at_fn

    def at(self, frame, frames_total, duration_s, fps):
        return self._at_fn(frame, frames_total, duration_s, fps)

    def cam_at(self, frame, frames_total, duration_s, fps):
        """The camera-only map (screen = C + z·(b − O))
        for content already living in the element's base
        (view) space — a DocPage's highlight band rides
        INSIDE the doc div in view coordinates
        (templates.tsx), so its occluder bbox must be
        mapped by the camera alone, NOT by the full
        raw→screen chain (v2.11 Batch 15, §H F4). None
        for chains with no camera stage."""
        if self._cam_at_fn is None:
            return None
        return self._cam_at_fn(frame, frames_total,
                               duration_s, fps)

    def max_scale(self):
        return self._max_scale


def _require_numbers(obj, keys, label):
    """Batch 17 (B17-6, Hark G medium): a malformed
    camera record must fail as a NAMED validation
    error at chain construction, not as a KeyError
    traceback mid-evaluation (check_render's own
    zoom reader falls back silently on the same
    data — the two readers disagreed about whether
    the record was even readable). Raises
    FaceDataError naming the record and the field."""
    if not isinstance(obj, dict):
        raise FaceDataError(
            f"{label}: a camera record must be an "
            f"object carrying {list(keys)}, got "
            f"{type(obj).__name__}")
    for k in keys:
        v = obj.get(k)
        if not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            raise FaceDataError(
                f"{label}: field {k!r} must be a "
                f"finite number, got {v!r}")


def photo_chain(iw, ih, focal, camera, width, height):
    """The PhotoBg / MapShot chain: cover-fit with
    object-position = focal, then translate(tx%, ty%)
    scale(s) about the frame centre, s/tx/ty lerped along
    backdrop_progress (camera.mjs backdropTable: half
    spring, half linear) over the shot's duration."""
    cs = max(width / iw, height / ih)
    fx, fy = (focal or {}).get("x", 0.5), (focal or {}).get("y", 0.5)
    off_x = (width - iw * cs) * fx
    off_y = (height - ih * cs) * fy
    if camera is not None:
        _require_numbers(
            camera, ("scaleFrom", "scaleTo", "txFrom",
                     "txTo"), "photo camera")
    cam = camera or {"scaleFrom": 1.0, "scaleTo": 1.0,
                     "txFrom": 0.0, "txTo": 0.0,
                     "tyFrom": 0.0, "tyTo": 0.0}

    def at(frame, frames_total, duration_s, fps):
        u = (frame / fps) / duration_s if duration_s > 0 else 1.0
        p = backdrop_progress(u)
        s = _lerp(cam["scaleFrom"], cam["scaleTo"], p)
        tx = _lerp(cam["txFrom"], cam["txTo"], p) / 100 * width
        ty = _lerp(cam.get("tyFrom", 0.0),
                   cam.get("tyTo", 0.0), p) / 100 * height
        a = cs * s
        bx = width / 2 + tx + s * (off_x - width / 2)
        by = height / 2 + ty + s * (off_y - height / 2)
        return (a, a, bx, by)

    return _Chain("photo",
                  {"cover_scale": cs, "focal": [fx, fy],
                   "camera": dict(cam)},
                  at, cs * max(cam["scaleFrom"], cam["scaleTo"]))


def camera_path_at(keys, t):
    """events.mjs cameraPathAt: keyed {at, scale, x, y, blur}
    camera, spring-eased between keys (camera.mjs)."""
    if not keys:
        return {"scale": 1.0, "x": 0.0, "y": 0.0}
    if t <= keys[0]["at"]:
        k = keys[0]
        return {"scale": k["scale"], "x": k.get("x", 0.0), "y": k.get("y", 0.0)}
    for a, b in zip(keys, keys[1:]):
        if t <= b["at"]:
            span = b["at"] - a["at"]
            p = 1.0 if span <= 0 else spring_progress((t - a["at"]) / span)
            return {"scale": _lerp(a["scale"], b["scale"], p),
                    "x": _lerp(a.get("x", 0.0), b.get("x", 0.0), p),
                    "y": _lerp(a.get("y", 0.0), b.get("y", 0.0), p)}
    k = keys[-1]
    return {"scale": k["scale"], "x": k.get("x", 0.0), "y": k.get("y", 0.0)}


PARALLAX_GAIN = 0.6  # events.mjs PARALLAX_GAIN


def event_photo_chain(iw, ih, focal, keys, depth, width, height):
    """The scene-as-event photo chain (motion prototype):
    cover-fit with object-position = focal, then
    translate(x%, y%) scale(s) about the frame centre with
    (s, x, y) from the shot's keyed camera path; on a
    parallax layer of depth d the displacement is scaled
    by (1 + PARALLAX_GAIN * d) — faces ride the subject
    layer, d = 1 (events.mjs parallaxLayer)."""
    cs = max(width / iw, height / ih)
    fx, fy = (focal or {}).get("x", 0.5), (focal or {}).get("y", 0.5)
    off_x = (width - iw * cs) * fx
    off_y = (height - ih * cs) * fy
    g = 1 + PARALLAX_GAIN * depth if depth is not None else 1.0
    smax = 1.0

    def cam(t):
        c = camera_path_at(keys, t)
        return 1 + (c["scale"] - 1) * g, c["x"] * g, c["y"] * g

    for k in keys:
        smax = max(smax, 1 + (k["scale"] - 1) * g)

    def at(frame, frames_total, duration_s, fps):
        s, x, y = cam(frame / fps)
        a = cs * s
        bx = width / 2 + x / 100 * width + s * (off_x - width / 2)
        by = height / 2 + y / 100 * height + s * (off_y - height / 2)
        return (a, a, bx, by)

    return _Chain("photo", {"cover_scale": cs, "focal": [fx, fy],
                            "camera_path": keys, "depth": depth},
                  at, cs * smax)


def backdrop_chain(iw, ih, width, height):
    """The QuoteCard backdrop chain: cover-fit, static (no
    camera — the backdrop is atmosphere, not evidence)."""
    cs = max(width / iw, height / ih)
    off_x = (width - iw * cs) * 0.5
    off_y = (height - ih * cs) * 0.5

    def at(frame, frames_total, duration_s, fps):
        return (cs, cs, off_x, off_y)

    return _Chain("backdrop", {"cover_scale": cs}, at, cs)


def doc_chain(pw, ph, doc_el, width, height):
    """The DocPage chain: the recorded crop exactly fills
    the doc view (objectFit fill — the axes scale
    independently), then the camera P_screen = C(t) +
    z(t)·(P − O) about the doc view's centre O, with z/C
    spring-lerped over [0, land_s] (cam record), or the
    legacy zoom (z: 1→zoom.z, C: O→zoom centre), or the
    plain 1+0.05p drift when neither is recorded."""
    if not isinstance(doc_el.get("bbox"), dict):
        raise FaceDataError(
            "doc element: a bbox object carrying "
            "x/y/w/h is required, got "
            f"{doc_el.get('bbox')!r}")
    db = doc_el["bbox"]
    _require_numbers(db, ("x", "y", "w", "h"),
                     "doc element bbox")
    crop = doc_el.get("crop") or {"x0": 0.0, "y0": 0.0,
                                  "x1": 1.0, "y1": 1.0}
    kx = db["w"] / ((crop["x1"] - crop["x0"]) * pw)
    ky = db["h"] / ((crop["y1"] - crop["y0"]) * ph)
    mx = db["x"] - crop["x0"] * pw * kx
    my = db["y"] - crop["y0"] * ph * ky
    ox, oy = db["x"] + db["w"] / 2, db["y"] + db["h"] / 2
    cam = doc_el.get("cam")
    zoom = doc_el.get("zoom")
    if cam is not None:
        if not isinstance(cam, dict) \
                or not isinstance(cam.get("from"), dict) \
                or not isinstance(cam.get("to"), dict):
            raise FaceDataError(
                "doc camera: a cam record must carry "
                f"'from' and 'to' objects, got {cam!r}")
        _require_numbers(cam["from"], ("z", "cx", "cy"),
                         "doc camera 'from'")
        _require_numbers(cam["to"], ("z", "cx", "cy"),
                         "doc camera 'to'")
        if cam.get("land_s") is not None:
            _require_numbers(cam, ("land_s",),
                             "doc camera")
    if zoom is not None:
        _require_numbers(zoom, ("z", "cx", "cy"),
                         "doc zoom")
    if cam:
        land_s = cam.get("land_s")
        z_max = max(cam["from"]["z"], cam["to"]["z"])
    elif zoom:
        land_s = zoom.get("land_s")
        z_max = max(1.0, zoom["z"])
    else:
        land_s, z_max = None, 1.05

    def _cam(frame, frames_total, duration_s, fps):
        t = frame / fps
        if cam or zoom:
            win = land_s if land_s else duration_s
            p = spring_progress(t / win) if win > 0 else 1.0
            if cam:
                z = _lerp(cam["from"]["z"], cam["to"]["z"], p)
                cx = _lerp(cam["from"]["cx"], cam["to"]["cx"], p)
                cy = _lerp(cam["from"]["cy"], cam["to"]["cy"], p)
            else:
                z = _lerp(1.0, zoom["z"], p)
                cx = _lerp(ox, zoom["cx"], p)
                cy = _lerp(oy, zoom["cy"], p)
        else:
            p = spring_progress(t / duration_s) \
                if duration_s > 0 else 1.0
            z, cx, cy = 1 + 0.05 * p, ox, oy
        return z, cx, cy

    def at(frame, frames_total, duration_s, fps):
        z, cx, cy = _cam(frame, frames_total, duration_s,
                         fps)
        # screen = C + z*(base(q) - O), base(q) = (kx*qx+mx,
        # ky*qy+my)
        return (z * kx, z * ky,
                cx + z * (mx - ox), cy + z * (my - oy))

    def cam_at(frame, frames_total, duration_s, fps):
        # screen = C + z*(b - O) for a box b already in
        # the view's base coordinates (the band's space).
        z, cx, cy = _cam(frame, frames_total, duration_s,
                         fps)
        return (z, z, cx - z * ox, cy - z * oy)

    return _Chain("doc",
                  {"view_scale": [kx, ky],
                   "crop": dict(crop),
                   "cam": cam, "zoom": zoom},
                  at, kx * z_max, cam_at_fn=cam_at)


def _map_box(chain_at, box):
    """The tightest axis-aligned box around the affine-mapped
    raw box (its four corners mapped)."""
    ax, ay, bx, by = chain_at
    xs, ys = [], []
    for qx in (box["x"], box["x"] + box["w"]):
        for qy in (box["y"], box["y"] + box["h"]):
            xs.append(ax * qx + bx)
            ys.append(ay * qy + by)
    return {"x": min(xs), "y": min(ys),
            "w": max(xs) - min(xs), "h": max(ys) - min(ys)}


def _map_point(chain_at, pt):
    ax, ay, bx, by = chain_at
    return (ax * pt[0] + bx, ay * pt[1] + by)


def _unmap_box(chain_at, box):
    """The inverse of _map_box for the (axis-aligned) chain
    maps: the raw-asset region a frame-space box came from
    — the event's PREIMAGE on a carrier (F-1b). None when
    the chain degenerates at this frame."""
    ax, ay, bx, by = chain_at
    if ax == 0 or ay == 0:
        return None
    xs = [(box["x"] - bx) / ax,
          (box["x"] + box["w"] - bx) / ax]
    ys = [(box["y"] - by) / ay,
          (box["y"] + box["h"] - by) / ay]
    return {"x": min(xs), "y": min(ys),
            "w": abs(xs[1] - xs[0]), "h": abs(ys[1] - ys[0])}


# --- coverage -------------------------------------------------

def union_coverage(face, occluders):
    """The fraction of the face box covered by the UNION of
    the occluder boxes ([x, y, w, h] each), exact by
    coordinate compression. (Unchanged from v2.10 — the
    exact-union primitive the area rule consumes, now fed
    the derived visible box instead of a detected box.)"""
    fx0, fy0 = face["x"], face["y"]
    fx1, fy1 = fx0 + face["w"], fy0 + face["h"]
    if fx1 <= fx0 or fy1 <= fy0:
        return 0.0
    clipped = []
    for (ox, oy, ow, oh) in occluders:
        cx0, cy0 = max(ox, fx0), max(oy, fy0)
        cx1, cy1 = min(ox + ow, fx1), min(oy + oh, fy1)
        if cx1 > cx0 and cy1 > cy0:
            clipped.append((cx0, cy0, cx1, cy1))
    if not clipped:
        return 0.0
    xs = sorted({fx0, fx1} | {c[0] for c in clipped}
                | {c[2] for c in clipped})
    ys = sorted({fy0, fy1} | {c[1] for c in clipped}
                | {c[3] for c in clipped})
    covered = 0.0
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            mx = (xs[i] + xs[i + 1]) / 2
            my = (ys[j] + ys[j + 1]) / 2
            if any(c[0] <= mx <= c[2] and c[1] <= my <= c[3]
                   for c in clipped):
                covered += (xs[i + 1] - xs[i]) * (ys[j + 1]
                                                  - ys[j])
    return covered / ((fx1 - fx0) * (fy1 - fy0))


def _dilate(rect, d):
    x, y, w, h = rect
    return (x - d, y - d, w + 2 * d, h + 2 * d)


def _clip_rect(rect, x0, y0, x1, y1):
    """rect ([x, y, w, h]) intersected with the window
    (x0, y0)-(x1, y1); None when the intersection is
    empty. The H16 visible-part clip (Batch 17 FIX-21)."""
    cx0, cy0 = max(rect[0], x0), max(rect[1], y0)
    cx1 = min(rect[0] + rect[2], x1)
    cy1 = min(rect[1] + rect[3], y1)
    if cx1 - cx0 <= 0 or cy1 - cy0 <= 0:
        return None
    return (cx0, cy0, cx1 - cx0, cy1 - cy0)


def _disk_hits_rect(cx, cy, r, rect):
    x, y, w, h = rect
    nx = min(max(cx, x), x + w)
    ny = min(max(cy, y), y + h)
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= r * r


def _rects_overlap(a, b):
    return (a[0] < b[0] + b[2] and a[0] + a[2] > b[0]
            and a[1] < b[1] + b[3] and a[1] + a[3] > b[1])


# --- adjudications ---------------------------------------------

def adjudication_row_live(row, today=None):
    """Whether a face-adjudication row STANDS (round-3 P6).
    Every real row carries an `expires` date — E14's file
    carries one on all 14 rows — but until this round no
    preflight consumer read the field, so an expired row
    excused exactly as a live one did, and a bare row
    (shot + kind, nothing else) flipped carriers to
    OUT_OF_SCOPE with no expiry, no decider, no re-check.
    A row whose expires is present but unparseable, or in
    the past, is VOID for every kind and every consumer.
    A row without expires is legacy and stands — except
    where a caller requires the receipt shape outright
    (no_face_attestation_stands): the seal side already
    refuses a receipt without a parseable expiry
    (episode_state._receipt_standing_errors), and the
    preflight now holds its one pure-assertion kind to
    the same shape."""
    if not isinstance(row, dict):
        return False
    expires = row.get("expires")
    if expires is None:
        return True
    try:
        exp = datetime.date.fromisoformat(str(expires)[:10])
    except ValueError:
        return False
    if today is None:
        today = datetime.date.today()
    return exp >= today


def no_face_attestation_stands(row, shot_id):
    """Whether a no_face row attests a backing's absence
    of faces (round-3 P6). A no_face row is a pure
    assertion — no detector output corroborates it — so
    it stands only as a RECEIPT: the shot matches, a
    decider is named (`by`), a note records what was
    viewed, and a live `expires` bounds it. A bare row
    ({shot_id, kind}) attests nothing."""
    if not isinstance(row, dict):
        return False
    if row.get("kind") != "no_face" \
            or row.get("shot_id") != shot_id:
        return False
    if not str(row.get("by") or "").strip():
        return False
    if not str(row.get("note") or "").strip():
        return False
    if row.get("expires") is None:
        return False
    return adjudication_row_live(row)


DEPICTION_SURFACES = ("matte", "diagram")


def depiction_row_stands(row, backing=None):
    """A depiction exemption stands only on a matte/diagram
    surface (tenth audit 2026-12-15: a depiction row excused
    a real photographic face). The row must declare typed
    surface matte|diagram, and when the shot backing is
    known it must itself be matte|diagram — a depiction
    claim on a photo/doc/map backing never excuses."""
    if not isinstance(row, dict):
        return False
    if row.get("surface") not in DEPICTION_SURFACES:
        return False
    if backing is not None and backing not in DEPICTION_SURFACES:
        return False
    return True


def adjudication_for(rows, shot_id, face, backing=None):
    """The adjudication row covering this detection, or None.
    A row is {shot_id, kind: "depiction", surface:
    "matte"|"diagram", face: [x, y, w, h], note} recorded
    in the episode's face-adjudications file; it matches on
    shot + box IoU >= ADJUDICATION_IOU and stands only on
    a matte/diagram surface/backing (depiction_row_stands).
    Rows of any other kind never adjudicate — photographic
    faces are a hard exclusion with no excuse path. Expired
    rows are void (round-3 P6) and never adjudicate."""
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if not adjudication_row_live(row):
            continue
        if row.get("shot_id") != shot_id:
            continue
        if row.get("kind") != "depiction":
            continue
        if not depiction_row_stands(row, backing):
            continue
        box = row.get("face")
        if not (isinstance(box, (list, tuple))
                and len(box) == 4):
            continue
        want = {"x": float(box[0]), "y": float(box[1]),
                "w": float(box[2]), "h": float(box[3])}
        if _iou(face, want) >= ADJUDICATION_IOU:
            return row
    return None


def redetection_outcome(image_path, claimed_box,
                        max_magnification=1.0):
    """The gate's own re-detection at the gate-FIXED
    parameters (REDETECTION_PARAMS) on the raw backing:
    'found' when a detection at the fixed threshold overlaps
    the claimed box, else 'not_found'. An item-9 adjudication
    stands only on a 'not_found' outcome it did not choose
    the parameters for."""
    # Batch 16 (Class G, C9): the outcome is computed
    # from the SAME multi-scale search enumeration
    # uses — a face found only at 0.5x or 2x is 'found'
    # here too; the single native-scale pass this
    # replaced could contradict the enumeration it was
    # meant to confirm.
    # Batch 17 (G-4): the search runs at the CARRIER's
    # magnification, as enumeration does — at the
    # default 1.0 the onscreen-tiles pass never ran,
    # so the one pass that finds a small face on a
    # magnified carrier was missing from the very
    # proof meant to confirm enumeration's result.
    img = _read_image(image_path)
    dets, _passes, _ingestion = _enumerate_dets(
        img, max_magnification)
    for d in classify_detections(dets)["faces"]:
        if _iou(d, claimed_box) >= ADJUDICATION_IOU:
            return "found"
    return "not_found"


def redetection_outcome_region(image_path, region,
                               max_magnification=1.0):
    """The gate's own re-detection at the gate-FIXED
    parameters (REDETECTION_PARAMS) over a REGION of the
    raw backing — the cross-check false_face shape (F-1b):
    the detector runs on the region itself (clipped to the
    asset), and the outcome is 'found' when it detects any
    face there, else 'not_found'. Same detector, same
    threshold, same parameter set as redetection_outcome;
    only the input window differs — the event's raw
    preimage region, not the whole backing."""
    img = _read_image(image_path)
    h, w = img.shape[:2]
    x0 = max(0, int(math.floor(region["x"])))
    y0 = max(0, int(math.floor(region["y"])))
    x1 = min(w, int(math.ceil(region["x"] + region["w"])))
    y1 = min(h, int(math.ceil(region["y"] + region["h"])))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return "not_found"
    # Batch 16 (Class G, C9): same multi-scale core as
    # enumeration, run on the region — a face small in
    # its region is searched at 2x here too, not only
    # at the region's native scale. Batch 17 (G-4):
    # and at the carrier's magnification, as in
    # redetection_outcome.
    dets, _passes, _ingestion = _enumerate_dets(
        img[y0:y1, x0:x1], max_magnification)
    faces = classify_detections(dets)["faces"]
    return "found" if faces else "not_found"


# --- input validation -------------------------------------------

def _validate_occluder(raw, idx):
    """One occluder row -> a normalized record, or a named
    FaceDataError. A malformed row is a validation error,
    never a traceback (brief row 6)."""
    label = f"occluder {idx}"
    if not isinstance(raw, dict):
        raise FaceDataError(
            f"{label}: an occluder row must be an object "
            f"carrying a bbox, got {type(raw).__name__}")
    bbox = raw.get("bbox")
    if isinstance(bbox, dict):
        vals = [bbox.get(k) for k in ("x", "y", "w", "h")]
    elif isinstance(bbox, (list, tuple)):
        vals = list(bbox)
    else:
        vals = []
    if len(vals) != 4 or any(
            not isinstance(v, (int, float))
            or not math.isfinite(v) for v in vals):
        raise FaceDataError(
            f"{label}: the occluder bbox must be 4 finite "
            f"numbers [x, y, w, h], got {bbox!r}")
    frames = raw.get("frames") or {}
    return {"id": raw.get("id", label),
            "bbox": [float(v) for v in vals],
            "from": int(frames.get("from", 0)),
            "to": int(frames.get("to", 0)),
            "space": raw.get("space", "frame"),
            "chain": raw.get("chain")}


# --- composite cross-check helpers --------------------------------
#
# The §7.1 matching shapes, shared by the derived-face match
# and the F-1 cross-still corroboration: within a still,
# detections cluster at overlap >= 40% of the smaller box;
# an event matches a box by centre distance (<= the
# transform bound + 25% of the event width) or by the
# truncation shape (top edge within the bound, horizontal
# overlap >= 50% of the event width, bottom inside the box
# dilated by the bound).

def _overlap_frac(a, b):
    ix = max(0.0, min(a["x"] + a["w"], b["x"] + b["w"])
             - max(a["x"], b["x"]))
    iy = max(0.0, min(a["y"] + a["h"], b["y"] + b["h"])
             - max(a["y"], b["y"]))
    return ix * iy / max(min(a["w"] * a["h"],
                             b["w"] * b["h"]), 1e-9)


def _still_events(still_path, width, height):
    """One probe still's detection events, in frame
    coordinates: YuNet detections at/above the floor,
    clustered (§7.1) and represented by each cluster's
    highest-score box."""
    dets = detect_faces(still_path)
    from PIL import Image
    with Image.open(still_path) as im:
        sw, sh = im.size
    sx, sy = sw / width, sh / height
    events = []
    for d in sorted(dets, key=lambda d: -d["score"]):
        if d["w"] < FACE_FLOOR_FRAC * sw:
            continue
        box = {"x": d["x"] / sx, "y": d["y"] / sy,
               "w": d["w"] / sx, "h": d["h"] / sy,
               "score": d["score"]}
        if any(_overlap_frac(ev, box) >= 0.40
               for ev in events):
            continue
        events.append(box)
    return events


def _centre_match(a, b, bound, ref_w):
    return ((a["x"] + a["w"] / 2 - b["x"] - b["w"] / 2) ** 2
            + (a["y"] + a["h"] / 2 - b["y"]
               - b["h"] / 2) ** 2) ** 0.5 \
        <= bound + 0.25 * ref_w


def _trunc_match(ev, box, bound):
    """The truncation shape: the still detector cuts the
    box height by 25-38% with the top edge roughly
    preserved, so an event matches a fuller box when its
    top edge is within the bound, its horizontal overlap
    is >= 50% of its width, and its bottom stays inside
    the box dilated by the bound."""
    hov = max(0.0, min(box["x"] + box["w"], ev["x"] + ev["w"])
              - max(box["x"], ev["x"]))
    return abs(ev["y"] - box["y"]) <= bound \
        and hov >= 0.5 * ev["w"] \
        and ev["y"] + ev["h"] <= box["y"] + box["h"] + bound


def _event_matched(ev, face_chains, frame, frames_total,
                   duration_s, fps, bound):
    """Does the still event match any face derived from a
    registered backing, at this still's frame?"""
    for raw_face, chain in face_chains:
        at = chain.at(frame, frames_total, duration_s, fps)
        at_box = _map_box(at, raw_face)
        if _centre_match(ev, at_box, bound, ev["w"]) \
                or _trunc_match(ev, at_box, bound):
            return True
    return False


def _events_same(a, b, bound):
    """Cross-still identity of two unmatched events (the
    §7.1 shapes, symmetric): the clustering overlap, the
    centre shape on the narrower width, or the truncation
    shape in either direction."""
    if _overlap_frac(a, b) >= 0.40:
        return True
    if _centre_match(a, b, bound, min(a["w"], b["w"])):
        return True
    return _trunc_match(a, b, bound) \
        or _trunc_match(b, a, bound)


def _cluster_unmatched(unmatched, bound):
    """Group unmatched events across probe stills into
    same-event clusters (union-find). Only events from
    DIFFERENT stills are unioned directly — within one
    still the §7.1 clustering already decided which
    detections are one event."""
    parent = list(range(len(unmatched)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(unmatched)):
        for j in range(i + 1, len(unmatched)):
            if unmatched[i]["still"] == unmatched[j]["still"]:
                continue
            if _events_same(unmatched[i], unmatched[j], bound):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    clusters = {}
    for i, ev in enumerate(unmatched):
        clusters.setdefault(find(i), []).append(ev)
    return list(clusters.values())


# --- cross-check adjudication (F-1b) ------------------------------
#
# The item-9 discipline extended to cross-check events. A
# corroborated unmatched event can be a persistent texture
# feature OF a registered backing (E10_03's vault door: it
# fires in every probe still and corroborates, yet raw
# enumeration finds no face on the asset at any scale) —
# corroboration cannot clear it, and without a path it stays
# refused forever. A false_face row naming the shot + the
# still-event box (frame space) excuses it ONLY when the
# event maps onto a registered carrier and gate-FIXED
# re-detection over the event's raw PREIMAGE region on that
# carrier finds no face, plus the standing receipt fields
# and a viewed-crop receipt (a crop OF THE STILL at the
# event — a human looked at the actual pixels). An event
# mapping onto no carrier has no preimage and its row can
# never stand; a face found in any mapped preimage is a
# real enumeration miss and the row fails.

def _event_preimages(ev, frame, carriers, frames_total,
                     duration_s, fps, width, height):
    """Every (carrier index, raw preimage box) the frame-
    space event maps onto: the carriers whose recorded
    frame footprint the event overlaps while the carrier
    is active at the event's frame. A carrier without a
    recorded bbox fills the frame. Empty when the event
    maps onto no carrier — then there is no preimage."""
    out = []
    ev_rect = (ev["x"], ev["y"], ev["w"], ev["h"])
    for ci, carrier in enumerate(carriers):
        fr = carrier.get("frames") or {}
        if not (int(fr.get("from", 0)) <= frame
                <= int(fr.get("to", frames_total - 1))):
            continue
        fb = carrier.get("bbox")
        if isinstance(fb, dict):
            foot = (float(fb["x"]), float(fb["y"]),
                    float(fb["w"]), float(fb["h"]))
        elif isinstance(fb, (list, tuple)) and len(fb) == 4:
            foot = tuple(float(v) for v in fb)
        else:
            foot = (0.0, 0.0, float(width), float(height))
        if not _rects_overlap(ev_rect, foot):
            continue
        at = carrier["chain"].at(frame, frames_total,
                                 duration_s, fps)
        pre = _unmap_box(at, ev)
        if pre is not None:
            out.append((ci, pre))
    return out


def _cross_check_adjudication(sid, cluster, rep_face,
                              stills_hit, corroborated, rows,
                              carriers, frames_total,
                              duration_s, fps, width, height,
                              bound):
    """The adjudicated entry for a corroborated (or
    single-still-exception) unmatched event when a
    false_face row naming it STANDS under the F-1b
    conditions, else None (the violation remains). The
    gate re-derives the re-detection itself, at the
    gate-FIXED parameters, over the event's raw preimage
    on every carrier it maps onto: any 'found' is
    decisive against the row, and a row whose event maps
    onto no carrier can never stand."""
    for row in rows or []:
        if not isinstance(row, dict) \
                or row.get("kind") != "false_face" \
                or row.get("shot_id") != sid:
            continue
        ev = row.get("event")
        if not (isinstance(ev, (list, tuple))
                and len(ev) == 4):
            continue
        proof = row.get("redetection") or {}
        if proof.get("params_id") != REDETECTION_PARAMS_ID:
            continue  # author-chosen parameters never stand
        want = {"x": float(ev[0]), "y": float(ev[1]),
                "w": float(ev[2]), "h": float(ev[3])}
        members = [e for e in
                   sorted(cluster, key=lambda e: -e["score"])
                   if _events_same(want, e, bound)]
        if not members:
            continue
        found_any = False
        first_clean = None
        for member in members:
            mapped = _event_preimages(
                member, member["frame"], carriers,
                frames_total, duration_s, fps, width, height)
            if not mapped:
                continue
            for ci, pre in mapped:
                if redetection_outcome_region(
                        carriers[ci]["asset"], pre,
                        carriers[ci]["chain"]
                        .max_scale()) \
                        == "found":
                    found_any = True
                    break
            if found_any:
                break
            if first_clean is None:
                first_clean = (member, mapped[0])
        if found_any or first_clean is None:
            continue
        member, (ci, pre) = first_clean
        return {
            "shot_id": sid, "kind": "false_face",
            "shape": "cross_check",
            "rule": "unregistered-face",
            "event": {"x": round(want["x"], 2),
                      "y": round(want["y"], 2),
                      "w": round(want["w"], 2),
                      "h": round(want["h"], 2)},
            "face": rep_face,
            "frame": member["frame"],
            "stills": len(stills_hit),
            "corroborated": bool(corroborated),
            "carrier": ci,
            "preimage": {"x": round(pre["x"], 2),
                         "y": round(pre["y"], 2),
                         "w": round(pre["w"], 2),
                         "h": round(pre["h"], 2)},
            "note": row.get("note"),
            "by": row.get("by"),
            "expires": row.get("expires"),
            "redetection": {
                "params_id": REDETECTION_PARAMS_ID,
                "outcome": "not_found"},
            "viewed_crop_sha256":
                row.get("viewed_crop_sha256")}
    return None


# --- the shot gate -----------------------------------------------

def check_shot(spec):
    """Evaluate one shot on the raw-backing basis.

    spec: {shot_id, frames, duration_s, fps, env {width,
    height}, carriers: [{asset, chain, kind, bbox, frames}],
    occluders: [{bbox, frames, space, chain}], manual_faces:
    [{carrier, face, row}], adjudications: [rows],
    require_face: bool (portrait/quote/name shot, E21+ —
    no protected face enumerated is a violation),
    probe_stills: [(path, frame)] — up to 3 of the shot's
    stills (first, key/last, mid when present)}

    Returns the shot's record: state (PASS / FAIL /
    INCOMPLETE / NO_FACES / NO_CARRIER), faces with their
    derivation, violations (each naming the rule that
    fired), adjudicated entries, review-band and glance
    records, cross-check review records, and incomplete
    reasons."""
    sid = spec["shot_id"]
    env = spec["env"]
    width, height = env["width"], env["height"]
    frames_total = int(spec["frames"])
    duration_s = float(spec.get("duration_s") or 0)
    fps = spec.get("fps") or 30
    occluders = [_validate_occluder(o, i) for i, o in
                 enumerate(spec.get("occluders") or [])]
    carriers = spec.get("carriers") or []
    # Round-3 P6: expired adjudication rows are void for
    # every kind — filter once, at the gate's entry, so
    # the depiction, item-9 and cross-check paths below
    # never see a dead row.
    rows = [r for r in (spec.get("adjudications") or [])
            if adjudication_row_live(r)]
    bound = TRANSFORM_ERROR_BOUND_PX * width \
        / TRANSFORM_ERROR_REF_WIDTH
    result = {"shot_id": sid, "state": "NO_CARRIER",
              "faces": [], "violations": [], "adjudicated": [],
              "review_band": [], "glance": [],
              "cross_check_review": [],
              "incomplete_reasons": []}
    if not carriers:
        if spec.get("require_face"):
            result["violations"].append({
                "shot_id": sid, "rule": "no-face-registered",
                "frame": 0, "face": None,
                "detail": "portrait/quote/name shot has no "
                          "carrier backing to register a "
                          "face on"})
            result["state"] = "FAIL"
        return result

    # Layered carriers occlude each other: a carrier element
    # drawn over the one being checked is an occluder with
    # its recorded frame-space box.
    def occluders_for(carrier_idx, frame):
        active = []
        for occ in occluders:
            if not (occ["from"] <= frame <= occ["to"]):
                continue
            if occ["space"] == "doc-camera":
                if occ["chain"] is None:
                    raise FaceDataError(
                        f"occluder {occ['id']}: doc-camera "
                        f"space without the doc chain to "
                        f"derive through")
                # §H (F4): the bbox lives in the doc
                # view's BASE coordinates (the band rides
                # inside the doc div — templates.tsx); the
                # map is the doc element's CAMERA alone
                # (C + z·(b − O)), never the full
                # raw→screen chain, which double-applies
                # the crop fit and maps the band off the
                # face it paints over (gate coverage 0.00
                # vs true 1.00 on the report's geometry).
                at = occ["chain"].cam_at(
                    frame, frames_total, duration_s, fps)
                if at is None:
                    raise FaceDataError(
                        f"occluder {occ['id']}: doc-camera "
                        f"space on a chain with no camera "
                        f"map to derive through")
                b = _map_box(at, {"x": occ["bbox"][0],
                                  "y": occ["bbox"][1],
                                  "w": occ["bbox"][2],
                                  "h": occ["bbox"][3]})
                active.append((b["x"], b["y"], b["w"], b["h"]))
            else:
                active.append(tuple(occ["bbox"]))
        for j, other in enumerate(carriers):
            if j == carrier_idx or not other.get("bbox"):
                continue
            fr = other.get("frames") or {}
            if fr.get("from", 0) <= frame <= fr.get("to", 0):
                b = other["bbox"]
                active.append((b["x"], b["y"], b["w"], b["h"]))
        return active

    any_faces = False
    face_chains = []  # (raw face, chain) for the cross-check
    for ci, carrier in enumerate(carriers):
        asset = carrier["asset"]
        chain = carrier["chain"]
        # Item-9 adjudications are adjudicated FIRST, against
        # their claimed box, by the gate's own re-detection
        # at the gate-FIXED parameters on this carrier's raw
        # backing: a row stands only when re-detection finds
        # no face at the claimed box. A stood row then
        # excuses an enumerated face at that box (it was a
        # poster / statue / pattern, not a person).
        stood_ff = []
        for row in rows:
            if row.get("kind") != "false_face":
                continue
            box = row.get("face")
            if not (isinstance(box, (list, tuple))
                    and len(box) == 4):
                continue
            proof = row.get("redetection") or {}
            if proof.get("params_id") != REDETECTION_PARAMS_ID:
                continue  # author-chosen parameters never stand
            claimed = {"x": float(box[0]), "y": float(box[1]),
                       "w": float(box[2]), "h": float(box[3])}
            if redetection_outcome(
                    asset, claimed, chain.max_scale()) \
                    == "not_found":
                stood_ff.append((row, claimed))
        enum = enumerate_backing(asset, chain.max_scale())
        for rb in enum["review_band"]:
            result["review_band"].append(
                {"carrier": ci, "raw": _raw_out(rb)})
        faces = list(enum["faces"])
        for mf in spec.get("manual_faces") or []:
            if mf.get("carrier", 0) != ci:
                continue
            if mf.get("row") is not None \
                    and not adjudication_row_live(mf["row"]):
                continue  # round-3 P6: an expired manual
                # row adds no face
            box = mf["face"]
            faces.append({"x": float(box[0]), "y": float(box[1]),
                          "w": float(box[2]), "h": float(box[3]),
                          "score": None, "landmarks": None,
                          "review": False, "eye_path": "band",
                          "mouth_path": "band",
                          "source": "manual",
                          "row": mf.get("row")})
        floor_native = FACE_FLOOR_FRAC * width \
            / max(chain.max_scale(), 1e-9)
        if not faces:
            # Resolution limit: floor-sized faces below the
            # measured native detectability floor cannot be
            # certified absent on this backing at this
            # magnification — fail closed (ruling §2).
            if floor_native < NATIVE_DETECT_MIN_PX:
                result["incomplete_reasons"].append(
                    {"reason": "resolution_limited",
                     "carrier": ci,
                     "floor_native_px": round(floor_native, 2)})
            continue
        if floor_native < NATIVE_DETECT_MIN_PX:
            # Per-face resolution limit (Batch 15, E
            # medium): other faces being found does not
            # certify a SUB-RESOLUTION face under an
            # occluder on this carrier — a face at the
            # floor would present below the detectability
            # floor here, and the occluder is exactly
            # where it would hide. INCOMPLETE, recorded.
            _cb = carrier.get("bbox") or {}
            if isinstance(_cb, (list, tuple)):
                _cb = {"x": _cb[0], "y": _cb[1],
                       "w": _cb[2], "h": _cb[3]}
            if _cb.get("w") and _cb.get("h"):
                _rect = (float(_cb["x"]), float(_cb["y"]),
                         float(_cb["w"]), float(_cb["h"]))
                for _fr in range(frames_total):
                    if any(_rects_overlap(_rect, o)
                           for o in occluders_for(ci, _fr)):
                        result["incomplete_reasons"].append(
                            {"reason": "resolution_limited",
                             "carrier": ci,
                             "floor_native_px":
                                 round(floor_native, 2)})
                        break
        any_faces = True
        for face in faces:
            face_chains.append((face, chain))
            rec = _evaluate_face(
                face, ci, carrier, chain, spec, occluders_for,
                bound, width, height, frames_total, duration_s,
                fps)
            # adjudication paths, on the RAW box; depiction
            # only on matte/diagram backing (spec-declared,
            # else the carrier kind — photo/doc/map/backdrop
            # never stand)
            dep = adjudication_for(
                rows, sid, face,
                backing=spec.get("backing")
                or carrier.get("kind"))
            ff_row = None
            for row, claimed in stood_ff:
                if _iou(face, claimed) >= ADJUDICATION_IOU:
                    ff_row = row
                    break
            if ff_row is not None \
                    and face["source"] == "detector":
                rec["violations"] = []
                result["adjudicated"].append({
                    "shot_id": sid, "kind": "false_face",
                    "face": _raw_out(face),
                    "coverage": rec.get("max_coverage"),
                    "note": ff_row.get("note"),
                    "by": ff_row.get("by"),
                    "expires": ff_row.get("expires"),
                    "redetection": {
                        "params_id": REDETECTION_PARAMS_ID,
                        "outcome": "not_found"},
                    "viewed_crop_sha256":
                        ff_row.get("viewed_crop_sha256")})
                result["faces"].append(rec)
                continue
            if dep is not None and rec["violations"]:
                for v in rec["violations"]:
                    result["adjudicated"].append({
                        "shot_id": sid, "kind": "depiction",
                        "surface": dep.get("surface"),
                        "face": _raw_out(face),
                        "coverage": v.get("coverage"),
                        "rule": v["rule"],
                        "note": dep.get("note"),
                        "by": dep.get("by"),
                        "expires": dep.get("expires")})
                rec["violations"] = []
            result["faces"].append(rec)
            for v in rec["violations"]:
                result["violations"].append(
                    {"shot_id": sid, **v})
            if rec.get("glance"):
                result["glance"].append(
                    {"shot_id": sid, **rec["glance"]})
            if rec.get("incomplete"):
                result["incomplete_reasons"].append(
                    {"reason": rec["incomplete"], "carrier": ci,
                     "face": _raw_out(face)})

    # composite cross-check (addendum-sol #6): a face on a
    # composited still that matches NO derived face is an
    # unregistered face. The still-side detector is noisy in
    # a measured way (evidence pack §4): on composites it
    # returns the same face in overlapping duplicate boxes
    # and truncates the box height by 25-38% (top edge
    # roughly preserved). Detections are therefore clustered
    # first (overlap >= 40% of the smaller box = one event,
    # represented by its highest-score box), and an event
    # matches a derived face by centre distance OR by the
    # truncation shape: top edge within the transform bound,
    # horizontal overlap >= 50% of the event width, bottom
    # inside the derived box (dilated by the bound).
    #
    # F-1 corroboration (coordinator fix, 2026-11-26): an
    # unmatched event fires `unregistered-face` only when
    # the SAME event — matched across stills by those same
    # clustering/truncation shapes — appears in >= 2
    # distinct probe stills of the shot. A real unregistered
    # face persists across the shot's frames; a still-side
    # adjudication row would be circular (the same detector
    # verifying itself), so corroboration across independent
    # frames is the root fix. An unmatched event seen in
    # exactly ONE of >= 2 stills becomes a recorded
    # cross-check REVIEW record (visible, not silent, not a
    # violation). Exception: a shot with exactly ONE probe
    # still keeps the old behaviour (fires on 1) and the
    # violation is marked uncorroborated-single-still.
    probes = [(p, int(f))
              for p, f in (spec.get("probe_stills") or [])]
    if probes:
        unmatched = []
        for si, (still_path, s_frame) in enumerate(probes):
            for ev in _still_events(still_path, width, height):
                if not _event_matched(
                        ev, face_chains, s_frame, frames_total,
                        duration_s, fps, bound):
                    unmatched.append({**ev, "frame": s_frame,
                                      "still": si})
        for cluster in _cluster_unmatched(unmatched, bound):
            stills_hit = sorted({e["still"] for e in cluster})
            rep = max(cluster, key=lambda e: e["score"])
            face = {"x": rep["x"], "y": rep["y"],
                    "w": rep["w"], "h": rep["h"],
                    "score": rep["score"]}
            violation = None
            if len(stills_hit) >= 2:
                violation = {
                    "shot_id": sid, "rule": "unregistered-face",
                    "frame": rep["frame"], "face": face,
                    "stills": len(stills_hit),
                    "corroborated": True,
                    "detail": "a face on the composited stills "
                              "matches no face derived from a "
                              "registered backing asset, "
                              "corroborated in "
                              f"{len(stills_hit)} probe stills"}
            elif len(probes) == 1:
                violation = {
                    "shot_id": sid, "rule": "unregistered-face",
                    "frame": rep["frame"], "face": face,
                    "stills": 1, "corroborated": False,
                    "uncorroborated_single_still": True,
                    "detail": "a face on the composited still "
                              "matches no face derived from a "
                              "registered backing asset (the "
                              "shot has ONE probe still — "
                              "uncorroborated, kept firing per "
                              "the F-1 exception)"}
            if violation is not None:
                # F-1b: a false_face row naming this event
                # may excuse it — the item-9 discipline
                # extended to cross-check events (carrier
                # mapping + gate-fixed re-detection over
                # the raw preimage + viewed-crop receipt).
                # A stood row converts the violation into
                # an adjudicated entry, never a silent drop.
                adj = _cross_check_adjudication(
                    sid, cluster, face, stills_hit,
                    len(stills_hit) >= 2, rows, carriers,
                    frames_total, duration_s, fps, width,
                    height, bound)
                if adj is not None:
                    result["adjudicated"].append(adj)
                else:
                    result["violations"].append(violation)
            else:
                result["cross_check_review"].append({
                    "shot_id": sid, "rule": "unregistered-face",
                    "frame": rep["frame"], "face": face,
                    "stills": 1, "corroborated": False,
                    "detail": "a face on ONE probe still "
                              "matches no face derived from a "
                              "registered backing asset and is "
                              "corroborated in no other still "
                              "— recorded for review (F-1), "
                              "not a violation"})

    if spec.get("require_face") and not any(
            f.get("protected") for f in result["faces"]):
        # Fail closed (E21 round 2): a portrait/quote/name
        # shot with no registered protected face cannot be
        # judged clear of its plates — absence is a
        # violation, never NO_FACES-as-pass. A manual_face
        # row registers the face explicitly and satisfies
        # this (it enumerates as a protected face).
        result["violations"].append({
            "shot_id": sid, "rule": "no-face-registered",
            "frame": 0, "face": None,
            "detail": "portrait/quote/name shot enumerates "
                      "no protected face on its backing — "
                      "register the face (manual_face row) "
                      "or redesign the shot; absence never "
                      "passes"})
    if result["violations"]:
        result["state"] = "FAIL"
    elif result["incomplete_reasons"]:
        result["state"] = "INCOMPLETE"
    elif not any_faces and not result["faces"]:
        result["state"] = "NO_FACES"
    else:
        result["state"] = "PASS"
    return result


def _raw_out(face):
    out = {"x": round(face["x"], 2), "y": round(face["y"], 2),
           "w": round(face["w"], 2), "h": round(face["h"], 2),
           "score": (round(face["score"], 4)
                     if face.get("score") is not None else None)}
    lm = landmark_points(face)
    if lm is not None:
        out["landmarks"] = lm
        out["mouth"] = [lm["right_mouth"], lm["left_mouth"]]
    return out


def _evaluate_face(face, ci, carrier, chain, spec,
                   occluders_for, bound, width, height,
                   frames_total, duration_s, fps):
    """Per-frame derivation + verdicts for one enumerated
    face. The worst frame decides."""
    rec = {"carrier": ci, "source": face["source"],
           "raw": _raw_out(face),
           "review": bool(face.get("review")),
           "eye_path": face.get("eye_path") or eye_path(face),
           "mouth_path": face.get("mouth_path")
           or mouth_path(face),
           "derivation": {"chain": chain.kind,
                          **{k: v for k, v in chain.params.items()
                             if k in ("cover_scale", "focal",
                                      "view_scale", "crop")}},
           "protected": False, "violations": [],
           "derived_at": {}}
    if "cover_scale" in chain.params:
        rec["derivation"]["cover_scale"] = \
            chain.params["cover_scale"]
    max_w, max_frame = 0.0, None
    worst_area, worst_area_frame = 0.0, None
    eye_hit = None
    mouth_hit = None
    derived_at = {}
    for frame in range(frames_total):
        at = chain.at(frame, frames_total, duration_s, fps)
        box = _map_box(at, face)
        if frame in (0, frames_total - 1) or frame % 30 == 0:
            derived_at[str(frame)] = {
                k: round(v, 2) for k, v in box.items()}
        if box["w"] > max_w:
            max_w, max_frame = box["w"], frame
        if not rec["protected"] and box["w"] \
                >= FACE_FLOOR_FRAC * width:
            rec["protected"] = True
    rec["max_width_px"] = round(max_w, 2)
    rec["max_width_frac"] = round(max_w / width, 5)
    rec["max_width_frame"] = max_frame
    if not rec["protected"]:
        if max_w >= GLANCE_FLOOR_FRAC * width:
            rec["glance"] = {"max_width_px": rec["max_width_px"],
                             "max_width_frac":
                                 rec["max_width_frac"]}
        return rec
    # Batch 17 (B17-6): the eye judgement runs PER
    # MEMBER — each member detection's eyes are
    # judged on ITS OWN box and landmarks. The
    # pre-fix code judged the seed's landmarks
    # against the UNION box: a member extending
    # below the seed moved the union's eye-band
    # strip off the real eyes, and a second face
    # absorbed as a member was judged with the
    # first face's eyes entirely (Opus-3 / G-5 /
    # the IoU-0.333 merge). The face is unjudgable
    # only when NO member carries a judgable path.
    members = face.get("members") or [face]
    member_paths = [(m, eye_path(m)) for m in members]
    if all(p == "none" for _, p in member_paths):
        rec["incomplete"] = "landmarks_unmeasurable"
        return rec
    # H16: the visible portion is the derived box
    # clipped to the FRAME and to the carrier's own view
    # (a DocPage's overflow:hidden crop): the part of the
    # face outside the view is not presented, so it is
    # not part of the coverage denominator — in either
    # direction (a plate over only the off-view part
    # covers nothing that is shown).
    _cb = carrier.get("bbox") or {}
    if isinstance(_cb, (list, tuple)):
        _cb = {"x": _cb[0], "y": _cb[1], "w": _cb[2],
               "h": _cb[3]}
    view = None
    if _cb.get("w") and _cb.get("h"):
        view = (float(_cb["x"]), float(_cb["y"]),
                float(_cb["x"]) + float(_cb["w"]),
                float(_cb["y"]) + float(_cb["h"]))
    for frame in range(frames_total):
        at = chain.at(frame, frames_total, duration_s, fps)
        box = _map_box(at, face)
        vx0, vy0 = max(box["x"], 0.0), max(box["y"], 0.0)
        vx1 = min(box["x"] + box["w"], width)
        vy1 = min(box["y"] + box["h"], height)
        if view is not None:
            # Batch 16 (Class G, E1/N7): the view clip
            # passes through the SAME camera transform
            # as the face — the carrier's base box lives
            # in view coordinates, and under a DocPage
            # camera the view's screen footprint moves
            # and scales with it. Clipping to the STATIC
            # base box judged coverage against a window
            # the viewer never saw (measured: gate PASS
            # at true coverage 0.8146). Chains without a
            # camera stage (photo/backdrop) keep the
            # static clip.
            vrect = view
            cam = chain.cam_at(frame, frames_total,
                               duration_s, fps)
            if cam is not None:
                vb = _map_box(cam, {
                    "x": view[0], "y": view[1],
                    "w": view[2] - view[0],
                    "h": view[3] - view[1]})
                vrect = (vb["x"], vb["y"],
                         vb["x"] + vb["w"],
                         vb["y"] + vb["h"])
            vx0, vy0 = max(vx0, vrect[0]), max(vy0, vrect[1])
            vx1, vy1 = min(vx1, vrect[2]), min(vy1, vrect[3])
        vis = {"x": vx0, "y": vy0, "w": vx1 - vx0,
               "h": vy1 - vy0}
        if vis["w"] <= 0 or vis["h"] <= 0:
            continue  # fully off-frame/off-view: not shown
        occ = occluders_for(ci, frame)
        if not occ:
            continue
        cov = union_coverage(vis, occ)
        if cov > worst_area:
            worst_area, worst_area_frame = cov, frame
        if eye_hit is None:
            for m, mp in member_paths:
                if mp == "none":
                    continue
                mbox = _map_box(at, m)
                mvx0, mvy0 = max(mbox["x"], 0.0), \
                    max(mbox["y"], 0.0)
                mvx1 = min(mbox["x"] + mbox["w"], width)
                mvy1 = min(mbox["y"] + mbox["h"], height)
                if view is not None:
                    mvx0 = max(mvx0, vrect[0])
                    mvy0 = max(mvy0, vrect[1])
                    mvx1 = min(mvx1, vrect[2])
                    mvy1 = min(mvy1, vrect[3])
                if mvx1 - mvx0 <= 0 or mvy1 - mvy0 <= 0:
                    continue  # member not presented
                if mp == "landmarks":
                    r = EYE_DISK_RADIUS_FRAC * mbox["w"]
                    for lm_idx in (0, 1):
                        pt = _map_point(
                            at, m["landmarks"][lm_idx])
                        if not (mvx0 - r <= pt[0]
                                <= mvx1 + r
                                and mvy0 - r <= pt[1]
                                <= mvy1 + r):
                            continue  # eye not presented
                        # Batch 17 (FIX-21; H16): the
                        # disk is judged on its VISIBLE
                        # part only — the dilated
                        # occluder is clipped to the
                        # member's visible rect before
                        # the hit test, exactly as the
                        # coverage leg judges the visible
                        # box. An occluder touching only
                        # the off-view part of the disk
                        # covers nothing that is shown
                        # (B15-E2 dir2 is the pin).
                        if any(_disk_hits_rect(
                                pt[0], pt[1], r, clipped)
                                for clipped in (
                                    _clip_rect(
                                        _dilate(o, bound),
                                        mvx0, mvy0, mvx1,
                                        mvy1)
                                    for o in occ)
                                if clipped is not None):
                            eye_hit = {
                                "frame": frame,
                                "eye": lm_idx,
                                "member": _raw_out(m)}
                            break
                else:  # eye-band fallback, member's box
                    strip = (mbox["x"],
                             mbox["y"]
                             + EYE_BAND_FRac[0] * mbox["h"],
                             mbox["w"],
                             (EYE_BAND_FRac[1]
                              - EYE_BAND_FRac[0])
                             * mbox["h"])
                    # Batch 17 (FIX-21; H16): the strip
                    # is likewise judged on its visible
                    # part only.
                    strip = _clip_rect(strip, mvx0, mvy0,
                                       mvx1, mvy1)
                    if strip is not None and any(
                            _rects_overlap(
                                strip, _dilate(o, bound))
                            for o in occ):
                        eye_hit = {
                            "frame": frame, "eye": "band",
                            "member": _raw_out(m)}
                if eye_hit is not None:
                    break
        if mouth_hit is None:
            # Mouth rule (E21 round 2): the YuNet mouth
            # segment (landmarks 3-4), disks at both
            # corners + midpoint; band fallback when the
            # corners are unreliable. Same visible-part
            # clipping and dilation as the eye rule.
            for m in members:
                mp = mouth_path(m)
                if mp == "none":
                    continue
                mbox = _map_box(at, m)
                mvx0, mvy0 = max(mbox["x"], 0.0), \
                    max(mbox["y"], 0.0)
                mvx1 = min(mbox["x"] + mbox["w"], width)
                mvy1 = min(mbox["y"] + mbox["h"], height)
                if view is not None:
                    mvx0 = max(mvx0, vrect[0])
                    mvy0 = max(mvy0, vrect[1])
                    mvx1 = min(mvx1, vrect[2])
                    mvy1 = min(mvy1, vrect[3])
                if mvx1 - mvx0 <= 0 or mvy1 - mvy0 <= 0:
                    continue
                clipped_occ = [
                    c for c in (_clip_rect(
                        _dilate(o, bound),
                        mvx0, mvy0, mvx1, mvy1)
                        for o in occ) if c is not None]
                if mp == "landmarks":
                    r = MOUTH_DISK_RADIUS_FRAC * mbox["w"]
                    a_pt = _map_point(at, m["landmarks"][3])
                    b_pt = _map_point(at, m["landmarks"][4])
                    mid = ((a_pt[0] + b_pt[0]) / 2,
                           (a_pt[1] + b_pt[1]) / 2)
                    # Covered fraction of the mouth segment
                    # by the UNDILATED occluders (the
                    # recorded measure; E21_10 read 0.87).
                    covered = 0
                    for i in range(101):
                        t = i / 100
                        px = a_pt[0] + (b_pt[0] - a_pt[0]) * t
                        py = a_pt[1] + (b_pt[1] - a_pt[1]) * t
                        if any(o[0] <= px <= o[0] + o[2]
                               and o[1] <= py <= o[1] + o[3]
                               for o in occ):
                            covered += 1
                    frac = covered / 101
                    hit = any(
                        _disk_hits_rect(pt[0], pt[1], r, c)
                        for pt in (a_pt, mid, b_pt)
                        if (mvx0 - r <= pt[0] <= mvx1 + r
                            and mvy0 - r <= pt[1]
                            <= mvy1 + r)
                        for c in clipped_occ)
                    if hit:
                        mouth_hit = {
                            "frame": frame, "mouth": "landmarks",
                            "mouth_coverage": round(frac, 4),
                            "member": _raw_out(m)}
                        break
                else:  # mouth-band fallback
                    strip = (mbox["x"],
                             mbox["y"]
                             + MOUTH_BAND_FRAC[0] * mbox["h"],
                             mbox["w"],
                             (MOUTH_BAND_FRAC[1]
                              - MOUTH_BAND_FRAC[0])
                             * mbox["h"])
                    strip = _clip_rect(strip, mvx0, mvy0,
                                       mvx1, mvy1)
                    if strip is not None and any(
                            _rects_overlap(strip, c)
                            for c in clipped_occ):
                        mouth_hit = {
                            "frame": frame, "mouth": "band",
                            "mouth_coverage": None,
                            "member": _raw_out(m)}
                        break
    rec["max_coverage"] = round(worst_area, 4)
    if eye_hit is not None:
        violation = {
            "rule": "landmark-eye", "frame": eye_hit["frame"],
            "eye": eye_hit["eye"],
            "face": _raw_out(face),
            "detail": "an occluder covers an eye (disk / "
                      "eye-band test, occluders dilated by "
                      "the transform-error bound)"}
        if eye_hit.get("member") is not None:
            violation["member"] = eye_hit["member"]
        rec["violations"].append(violation)
    if mouth_hit is not None:
        rec["violations"].append({
            "rule": "landmark-mouth",
            "frame": mouth_hit["frame"],
            "mouth": mouth_hit["mouth"],
            "mouth_coverage": mouth_hit["mouth_coverage"],
            "face": _raw_out(face),
            "member": mouth_hit.get("member"),
            "detail": "an occluder covers the mouth "
                      "(mouth-corner segment / mouth-band "
                      "test, occluders dilated by the "
                      "transform-error bound)"})
    if worst_area >= COVERAGE_LIMIT:
        rec["violations"].append(
            {"rule": "area", "frame": worst_area_frame,
             "coverage": round(worst_area, 4),
             "face": _raw_out(face),
             "detail": "the union of occluders covers "
                       ">= 15% of the derived true box "
                       "(visible portion when frame-cropped)"})
    rec["derived_at"] = derived_at
    return rec


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(
        description="Face gate probe: enumerate faces on one "
                    "raw backing asset (the still_preflight "
                    "layer runs the full shot gate).")
    ap.add_argument("asset")
    ap.add_argument("--magnification", type=float, default=1.0)
    a = ap.parse_args(argv)
    try:
        out = enumerate_backing(a.asset, a.magnification)
    except FaceCheckUnavailable as exc:
        print(f"FACE CHECK UNAVAILABLE: {exc}")
        return 3
    print(json.dumps(
        {"faces": [{**_raw_out(f),
                    "review": f["review"],
                    "eye_path": f["eye_path"],
                    "mouth_path": f.get("mouth_path")
                    or mouth_path(f)}
                   for f in out["faces"]],
         "review_band": [_raw_out(d)
                         for d in out["review_band"]],
         "passes": out["passes"],
         "ingestion": out["ingestion"]}, indent=1))
    return 0


# The detection internals the cache trusts; if any is replaced
# at runtime (a test fake, a monkeypatch), the cache steps
# aside for that call.
_PRISTINE_INTERNALS = {
    "_read_image": _read_image,
    "_detect_on_image": _detect_on_image,
    "_enumerate_dets": _enumerate_dets,
    "_cap_for_detection": _cap_for_detection,
    "_get_detector": _get_detector,
    "classify_detections": classify_detections,
    "_detect_faces_uncached": _detect_faces_uncached,
    "_detect_faces_review_uncached": _detect_faces_review_uncached,
    "_enumerate_backing_uncached": _enumerate_backing_uncached,
}


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
