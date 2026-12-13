#!/usr/bin/env python3
"""The ONE loader for the deliverable spec
(src/deliverable-spec.json, tal-deliverable-spec v1).

Until v2.11 Batch 15 every consumer parsed the spec with
its own inline `json.loads` + schema check (ten tools).
None of them validated VALUES: Python's json accepts the
non-standard literals NaN / Infinity / -Infinity, an
overflowing exponent (1e999) parses to inf, and a
duplicated key silently keeps the last value — so a spec
carrying a NaN threshold or a doubled key loaded
everywhere and gates compared against nonsense or a
shadowed value (Hark, Batch 15 item G).

Batch 16 (Class P) closes the rest of the class: the
re-check proved the loader's walk inspected only float
instances, so STRING-typed values ("nan", "inf", "false")
loaded and consumers float()ed or truthiness-tested
them into inert gates (verify-a A4 — the real flash
check flipped FAIL to ok on `luma_delta = "nan"`), and
no TYPE, RANGE or CROSS-FIELD validation existed at all
(verify-e E7: detect_min_s above the fail threshold
silenced the black/silence legs; `faststart: 0` disarmed
the moov leg; `integrated_max_lufs: true` coerced to a
1.0 ceiling; `version: true` loaded; `media: []` loaded;
flash min_separation_ms=0 / area_frac=1.01 passed a
strobe). Three spec groups also had CODE fallbacks that
silently outlived the spec (probe_rules group/kind,
small_speaker group — mutation-sweep class (d)); those
fallbacks are deleted in the consumers, and this loader
now requires EVERY group and EVERY consumer-read key,
so absence is a load error everywhere, never a default.

This loader is the single door. It refuses, at LOAD:

  * duplicate keys at any depth (object_pairs_hook);
  * NaN / Infinity / -Infinity literals (parse_constant)
    and any non-finite number anywhere in the document
    (a full walk — 1e999 never reaches parse_constant);
  * a wrong or missing schema marker;
  * a version that is not exactly the integer 1 (a bool
    or a float is not the version — type-strict);
  * an unknown top-level key (the schema is closed;
    the version field governs its evolution);
  * a missing group — ALL groups consumers read
    (av_parity, silence, black, loudness, media, flash,
    music, small_speaker, word_sync, first_reveal,
    determinism, render_checks, probe_rules);
  * a group that is not an object, a missing key, an
    unknown key, or a value of the wrong TYPE (a bool
    is not a number; a string is never a number);
  * a value outside its RANGE, and cross-field
    inversions (a detector minimum above the fail
    threshold it feeds; a loudness band whose min is
    not below its max; plate pad min above max; a
    bitrate ceiling below its floor).

Consumers keep their own reads beyond this schema; a
spec that passes here can still be incomplete for a
particular consumer, which keeps failing closed on its
own reads exactly as before.
"""
import hashlib
import json
import math
from pathlib import Path

CORE_GROUPS = ("silence", "black",
               "media", "flash")

ALL_GROUPS = CORE_GROUPS + (
    "music", "small_speaker", "word_sync",
    "first_reveal", "determinism", "render_checks",
    "probe_rules")

MEDIA_KEYS = ("codec", "profile", "level", "pix_fmt",
              "field_order", "width", "height",
              "color_primaries", "color_transfer",
              "color_space", "fps",
              "video_bitrate_floor_kbps",
              "video_bitrate_ceiling_kbps",
              "video_maxrate_kbps",
              "video_bufsize_max_kbit",
              "audio_codec",
              "audio_profile", "audio_sample_rate",
              "audio_channels", "audio_bitrate_floor_kbps",
              "faststart", "edit_list_allowed")

# The element kinds check_render's section B probes; the
# probe_rules group must carry a rule for every one (a
# missing kind was the sweep's sharpest class-(d) hole:
# the probe fell back to a generic permissive default).
PROBE_KINDS = ("text", "plate", "band", "path", "chart",
               "credit", "photo", "doc", "map", "backdrop",
               "matte", "icon", "diagram-node", "diagram-edge",
               "diagram-lift", "compare-bar")

# The flash decode classes pinned by the re-check شورا
# (Duck Q1): the decode follows the file's own tags —
# BT.709 content is BT.1886 / limited-range referred —
# and the spec records which decode governs the
# deliverable class. One class is pinned today; a second
# content class lands here as a new enum value, never as
# a code branch chosen at runtime.
FLASH_DECODES = ("bt1886_limited",)

RENDER_CHECK_KEYS = (
    "blackscreen_mean_max", "blackscreen_std_max",
    "centre_content_chart_mean_max",
    "centre_content_chart_std_max",
    "centre_content_mean_max", "centre_content_std_max",
    "credit_endstate_max_mean_luma",
    "credit_endstate_min_std", "docpage_min_ink_frac",
    "highlight_min_warmth_delta",
    "map_line_min_on_line_frac",
    "map_line_min_warmth_delta",
    "map_registration_max_drift_px_at_1080",
    "photo_min_camera_path", "photo_min_scale_travel",
    "plate_max_lead_s", "plate_pad_max_px_at_1080",
    "plate_pad_min_px_at_1080",
    "text_completeness_min_span_frac")


def _no_dup_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(
                f"deliverable spec carries the key {key!r} "
                "twice — a duplicated key would silently "
                "shadow its first value")
        out[key] = value
    return out


def _bad_constant(name):
    raise ValueError(
        f"deliverable spec carries the non-finite literal "
        f"{name} — spec values must be finite numbers")


def _check_finite(node, where="spec"):
    if isinstance(node, float) and not math.isfinite(node):
        raise ValueError(
            f"deliverable spec value at {where} is not "
            f"finite ({node!r}) — spec values must be "
            "finite numbers")
    if isinstance(node, dict):
        for key, value in node.items():
            _check_finite(value, f"{where}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _check_finite(value, f"{where}[{i}]")


def _is_num(v):
    return isinstance(v, (int, float)) \
        and not isinstance(v, bool) and math.isfinite(v)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


class _Group:
    """Per-key validation for one spec group. Each entry
    is (kind, lo, hi) with kind in {"num", "int", "str",
    "bool"}; lo/hi are inclusive bounds for num/int
    (None = unbounded on that side). Every listed key is
    required; an unlisted key is refused."""

    def __init__(self, name, keys):
        self.name = name
        self.keys = keys

    def validate(self, doc):
        g = doc.get(self.name)
        if not isinstance(g, dict):
            raise ValueError(
                f"spec group {self.name} is missing or is "
                f"not an object ({type(g).__name__}) — "
                "every group is required and object-shaped")
        for key in g:
            if key not in self.keys:
                raise ValueError(
                    f"spec group {self.name} carries the "
                    f"unknown key {key!r} — the schema is "
                    "closed; an unlisted key is a typo or "
                    "a value no gate reads")
        for key, (kind, lo, hi) in self.keys.items():
            if key not in g:
                raise ValueError(
                    f"spec group {self.name} missing key "
                    f"{key!r} — a deleted key must fail "
                    "the load, never silently drop its leg")
            v = g[key]
            where = f"{self.name}.{key}"
            if kind == "num":
                if not _is_num(v):
                    raise ValueError(
                        f"spec value {where} must be a "
                        f"number, got {v!r} — a string or "
                        "bool is never a number")
            elif kind == "int":
                if not _is_int(v):
                    raise ValueError(
                        f"spec value {where} must be an "
                        f"integer, got {v!r}")
            elif kind == "str":
                if not isinstance(v, str) or not v:
                    raise ValueError(
                        f"spec value {where} must be a "
                        f"non-empty string, got {v!r}")
                continue
            elif kind == "bool":
                if not isinstance(v, bool):
                    raise ValueError(
                        f"spec value {where} must be a "
                        f"boolean, got {v!r} — 0/1 and "
                        "\"true\"/\"false\" strings are not "
                        "booleans")
                continue
            if lo is not None and v < lo:
                raise ValueError(
                    f"spec value {where} = {v!r} is below "
                    f"its range floor {lo!r}")
            if hi is not None and v > hi:
                raise ValueError(
                    f"spec value {where} = {v!r} is above "
                    f"its range ceiling {hi!r}")
        return g


_GROUPS = [
    _Group("silence", {
        "detect_min_s": ("num", 0.000001, 60.0),
        "fail_run_s": ("num", 0.000001, 3600.0),
        "noise_db": ("num", -120.0, -0.000001)}),
    _Group("black", {
        "detect_min_s": ("num", 0.000001, 60.0),
        "fail_event_s": ("num", 0.000001, 3600.0),
        "pix_th": ("num", 0.000001, 1.0)}),
    _Group("media", {
        "codec": ("str", None, None),
        "profile": ("str", None, None),
        # v2.11 Batch 17 (B17-4): every numeric key
        # carries a FINITE plausibility range — the
        # pre-fix ranges were type limits (level
        # unbounded above, dims from 1), so in-range
        # values could disarm or absurdly bind a leg
        # (the P cluster). Bounds are the format's
        # own domain: H.264 levels run 1..62; a
        # deliverable frame is at most 16K; rates
        # and counts sit inside what the containers
        # and the level's caps admit.
        "level": ("int", 1, 62),
        "pix_fmt": ("str", None, None),
        "field_order": ("str", None, None),
        "width": ("int", 16, 16384),
        "height": ("int", 16, 16384),
        "color_primaries": ("str", None, None),
        "color_transfer": ("str", None, None),
        "color_space": ("str", None, None),
        "fps": ("num", 1.0, 120.0),
        "video_bitrate_floor_kbps": ("int", 1, 25000),
        # Batch 17 (B17-7): the measured-average ceiling
        # (final_gates' media leg) — bounded by the
        # level's VCL cap like the maxrate beside it.
        "video_bitrate_ceiling_kbps": ("int", 1, 25000),
        # Q6 (re-check شورا): High@L4.0 caps the VCL at
        # 25 Mbit/s and the CPB at 31.25 Mbit — the
        # bufsize range ceiling IS the level's CPB cap,
        # a fact of the standard, not a house value.
        "video_maxrate_kbps": ("int", 1, 25000),
        "video_bufsize_max_kbit": ("int", 1, 31250),
        "audio_codec": ("str", None, None),
        "audio_profile": ("str", None, None),
        "audio_sample_rate": ("int", 8000, 192000),
        "audio_channels": ("int", 1, 8),
        "audio_bitrate_floor_kbps": ("int", 1, 2000),
        "faststart": ("bool", None, None),
        "edit_list_allowed": ("bool", None, None)}),
    # v2.11 Batch 17 (B17-4): the flash group keeps
    # ONLY its decode key. The verdict values
    # (luma_delta, dark_mean_max, area_frac, red_ratio,
    # max_flashes_in_window, window_s) are
    # photosensitivity SAFETY constants — they live
    # in flash_check as code constants at the shipped
    # values, and min_separation is DERIVED there from
    # the measured frame period (334 ms guideline in
    # exact frame counts). A spec that could retune
    # them could disarm the gate in-range (P-1:
    # min_separation_ms 0.0004 loaded and rounded the
    # separation to 0 — every flash exempt). The
    # av_parity and loudness groups left the spec the
    # same way: final_gates owns AV_PARITY_MAX_ABS_S
    # and the loudness band as code constants at the
    # settled values (0.05 s; −15.5..−14.5 LUFS;
    # −1.0 dBTP).
    _Group("flash", {
        "decode": ("str", None, None)}),
    _Group("music", {
        "approved_gap_rel_db": ("num", -60.0, 0.0),
        "ratio_tolerance_db": ("num", 0.000001, 20.0)}),
    _Group("small_speaker", {
        "band_loss_min_db": ("num", -60.0, 0.0),
        "mono_sum_loss_min_db": ("num", -60.0, 0.0),
        "lr_correlation_min": ("num", 0.0, 1.0),
        "recovery_frac_min": ("num", 0.0, 1.0)}),
    _Group("word_sync", {
        "early_tolerance_s": ("num", 0.0, 5.0),
        "late_tolerance_s": ("num", 0.0, 5.0),
        # lib-2.16: the acoustic-onset binding's measurement
        # parameters (acoustic_onsets.py, consumed by
        # still_preflight's word-sync/assembly layers).
        "acoustic_silence_threshold_db": ("num", -120.0, 0.0),
        "acoustic_min_silence_s": ("num", 0.01, 2.0)}),
    _Group("first_reveal", {
        "max_offset_s": ("num", 0.000001, 60.0)}),
    _Group("determinism", {
        "channel_delta": ("int", 1, 255),
        # lib-2.17 (programme item (g)): the normalised
        # comparison model — a temporal search window around
        # the nominal key frame, a raw-match band, and the
        # structural caps judged at the selected frame. The
        # old single raw threshold (diff_threshold_pct) is
        # retired: measured on E14's real probe set it failed
        # 49 of 76 identical-content probes (probe-frame
        # phase + encode/raster noise on fine detail), so it
        # could not separate drift from noise and the check
        # ran as advisory only.
        "window_before_frames": ("int", 0, 120),
        "window_after_frames": ("int", 0, 120),
        "band_epsilon_pct": ("num", 0.0, 10.0),
        "raw_ceiling_pct": ("num", 0.000001, 100.0),
        "block_mean_max": ("num", 0.000001, 255.0),
        "block_bad_pct_max": ("num", 0.000001, 100.0),
        "thumb_mean_max": ("num", 0.000001, 255.0),
        "thumb_bad_pct_max": ("num", 0.000001, 100.0),
        "edge_disagree_pct_max": ("num", 0.000001, 100.0),
        "shift_max_px": ("int", 0, 960)}),
]

# v2.11 Batch 17 (B17-4): EVERY render_checks key
# carries a finite range. The pre-fix table covered
# four keys and defaulted the rest to (0.0, None) —
# blackscreen_mean_max=0.0 and
# credit_endstate_min_std=0.0 LOADED and disarmed
# their legs in-range (Sol-7). Luma/std/warmth keys
# sit in the 8-bit domain; fraction floors must stay
# positive (0 disables the leg they floor); travel
# floors likewise; ceilings that merely bound a
# quantity (drift, pads, lead) may touch 0.
_RENDER_CHECK_RANGES = {
    "blackscreen_mean_max": (0.000001, 255.0),
    "blackscreen_std_max": (0.000001, 255.0),
    "centre_content_chart_mean_max": (0.000001, 255.0),
    "centre_content_chart_std_max": (0.000001, 255.0),
    "centre_content_mean_max": (0.000001, 255.0),
    "centre_content_std_max": (0.000001, 255.0),
    "credit_endstate_max_mean_luma": (0.000001, 255.0),
    "credit_endstate_min_std": (0.000001, 255.0),
    "docpage_min_ink_frac": (0.000001, 1.0),
    "highlight_min_warmth_delta": (0.000001, 255.0),
    "map_line_min_on_line_frac": (0.000001, 1.0),
    "map_line_min_warmth_delta": (0.000001, 255.0),
    "map_registration_max_drift_px_at_1080": (0.0, 4096.0),
    "photo_min_camera_path": (0.000001, 10.0),
    "photo_min_scale_travel": (0.000001, 10.0),
    "plate_max_lead_s": (0.0, 60.0),
    "plate_pad_max_px_at_1080": (0.0, 4096.0),
    "plate_pad_min_px_at_1080": (0.0, 4096.0),
    "text_completeness_min_span_frac": (0.000001, 1.0),
}
_GROUPS.append(_Group("render_checks", {
    k: ("num",) + _RENDER_CHECK_RANGES[k]
    for k in RENDER_CHECK_KEYS}))


# probe_rules bounds (B17-4, Opus-7): a [min_std,
# min_mean] pair lives in the 8-bit pooled domain —
# std in (0, 255], mean null or in [0, 255]. The
# pre-fix check required only std > 0 and a numeric
# mean, so [1e-9, null] (a probe that accepts
# everything) and [8.0, -1e9] (a probe that can
# never pass) both loaded.
PROBE_STD_RANGE = (0.000001, 255.0)
PROBE_MEAN_RANGE = (0.0, 255.0)


def _validate_probe_rules(doc):
    g = doc.get("probe_rules")
    if not isinstance(g, dict):
        raise ValueError(
            "spec group probe_rules is missing or is not "
            "an object — every group is required")
    for kind in g:
        if kind not in PROBE_KINDS:
            raise ValueError(
                f"spec group probe_rules carries the "
                f"unknown kind {kind!r}")
    for kind in PROBE_KINDS:
        if kind not in g:
            raise ValueError(
                f"spec group probe_rules missing kind "
                f"{kind!r} — a deleted kind must fail "
                "the load, never fall back to a code "
                "default")
        rule = g[kind]
        if not isinstance(rule, (list, tuple)) \
                or len(rule) != 2:
            raise ValueError(
                f"spec probe_rules.{kind} must be a "
                f"[min_std, min_mean] pair, got {rule!r}")
        std, mean = rule
        if not _is_num(std) \
                or not (PROBE_STD_RANGE[0] < std
                        <= PROBE_STD_RANGE[1]):
            raise ValueError(
                f"spec probe_rules.{kind} min_std must "
                f"be in (0, 255], got {std!r} — a std "
                f"at the domain edge disarms the probe "
                f"or makes it unpassable (B17-4)")
        if mean is not None and (
                not _is_num(mean)
                or not (PROBE_MEAN_RANGE[0] <= mean
                        <= PROBE_MEAN_RANGE[1])):
            raise ValueError(
                f"spec probe_rules.{kind} min_mean must "
                f"be null or in [0, 255], got {mean!r} "
                f"(B17-4)")


def _validate_flash_decode(doc):
    v = doc["flash"].get("decode")
    if v not in FLASH_DECODES:
        raise ValueError(
            f"spec flash.decode must name the pinned "
            f"decode class {FLASH_DECODES}, got {v!r} — "
            "the decode is recorded in the spec (re-check "
            "شورا Q1), never chosen by the checker")


def _cross_field(doc):
    sil, blk = doc["silence"], doc["black"]
    if sil["detect_min_s"] > sil["fail_run_s"]:
        raise ValueError(
            "spec silence.detect_min_s "
            f"({sil['detect_min_s']}) exceeds "
            f"fail_run_s ({sil['fail_run_s']}) — the "
            "detector could never report a run the fail "
            "threshold judges; the leg would be inert")
    if blk["detect_min_s"] > blk["fail_event_s"]:
        raise ValueError(
            "spec black.detect_min_s "
            f"({blk['detect_min_s']}) exceeds "
            f"fail_event_s ({blk['fail_event_s']}) — "
            "the detector could never report an event "
            "the fail threshold judges; the leg would "
            "be inert")
    media = doc["media"]
    if media["video_maxrate_kbps"] \
            < media["video_bitrate_floor_kbps"]:
        raise ValueError(
            "spec media.video_maxrate_kbps "
            f"({media['video_maxrate_kbps']}) is below "
            f"video_bitrate_floor_kbps "
            f"({media['video_bitrate_floor_kbps']}) — "
            "no encode could satisfy both")
    # B17-4: the measured-average ceiling must sit
    # between the floor and the maxrate — below the
    # floor no encode satisfies both bitrate legs;
    # above the maxrate the ceiling leg is inert.
    if not (media["video_bitrate_floor_kbps"]
            <= media["video_bitrate_ceiling_kbps"]
            <= media["video_maxrate_kbps"]):
        raise ValueError(
            "spec media.video_bitrate_ceiling_kbps "
            f"({media['video_bitrate_ceiling_kbps']}) "
            f"must sit between the floor "
            f"({media['video_bitrate_floor_kbps']}) "
            f"and the maxrate "
            f"({media['video_maxrate_kbps']}) — "
            "outside that band a bitrate leg is "
            "unsatisfiable or inert (B17-4)")
    if media["video_bufsize_max_kbit"] \
            < media["video_maxrate_kbps"]:
        raise ValueError(
            "spec media.video_bufsize_max_kbit "
            f"({media['video_bufsize_max_kbit']}) is "
            f"below video_maxrate_kbps "
            f"({media['video_maxrate_kbps']}) — the "
            "CPB cannot hold one second of maxrate; "
            "no conforming encode exists (B17-4)")
    rc = doc["render_checks"]
    if rc["plate_pad_min_px_at_1080"] \
            > rc["plate_pad_max_px_at_1080"]:
        raise ValueError(
            "spec render_checks plate pad band is "
            "inverted: plate_pad_min_px_at_1080 "
            f"({rc['plate_pad_min_px_at_1080']}) exceeds "
            f"plate_pad_max_px_at_1080 "
            f"({rc['plate_pad_max_px_at_1080']})")


EXPECTED_SPEC_VERSION = 1

_TOP_LEVEL = frozenset(
    {"schema", "version", "comment"} | set(ALL_GROUPS))


def load_spec_bytes(raw):
    """Parse + validate a deliverable spec from BYTES
    (Batch 16, Class R adjacency — the Opus minor):
    callers that also hash the spec must validate the
    exact bytes they hashed; reading the file twice
    lets a change between the reads validate one spec
    and bind another's hash."""
    doc = json.loads(raw.decode("utf-8"),
                     object_pairs_hook=_no_dup_keys,
                     parse_constant=_bad_constant)
    return _validate_doc(doc)


def load_spec(path):
    """Parse + validate the deliverable spec at `path`.

    Raises ValueError on any defect (unreadable file
    raises OSError from the read). Returns the document.
    """
    doc = json.loads(Path(path).read_text(),
                     object_pairs_hook=_no_dup_keys,
                     parse_constant=_bad_constant)
    return _validate_doc(doc)


DEFAULT_SPEC_PATH = Path(__file__).resolve().parent.parent \
    / "src" / "deliverable-spec.json"


def resolve_spec(path=None):
    """THE ResolvedSpec (v2.11 Batch 17, INV-2 — one
    authority per quantity): read the spec's bytes
    ONCE and return (document, raw_bytes, sha256) —
    the validated document and the bound hash are the
    same bytes by construction. Every consumer that
    both judges against the spec and names its hash
    resolves through here: render_chunks' evidence,
    final_gates, the seal's in-force comparison and
    still_preflight's stamp. Before this, final_gates
    read the file twice (a FIFO could serve a lax spec
    to the loader and the canonical bytes to the hash)
    and each consumer kept its own read."""
    p = Path(path).expanduser() if path \
        else DEFAULT_SPEC_PATH
    raw = p.read_bytes()
    doc = load_spec_bytes(raw)
    return doc, raw, hashlib.sha256(raw).hexdigest()


def _validate_doc(doc):
    if not isinstance(doc, dict) \
            or doc.get("schema") != "tal-deliverable-spec":
        raise ValueError("not a tal-deliverable-spec file")
    # H8(2) (Batch 15): the schema VERSION is asserted,
    # not merely present — a spec written for another
    # schema version must fail to load in every consumer,
    # not parse as if it were this one. Batch 16 (Class
    # P): the assertion is TYPE-STRICT — `true` satisfies
    # `== 1` in Python and loaded (verify-e E7); a bool
    # or a float is not the version.
    version = doc.get("version")
    if not _is_int(version) \
            or version != EXPECTED_SPEC_VERSION:
        raise ValueError(
            f"spec version {version!r} != expected "
            f"{EXPECTED_SPEC_VERSION} (an integer)")
    _check_finite(doc)
    for key in doc:
        if key not in _TOP_LEVEL:
            raise ValueError(
                f"spec carries the unknown top-level key "
                f"{key!r} — the schema is closed")
    if "comment" in doc \
            and not isinstance(doc["comment"], str):
        raise ValueError("spec comment must be a string")
    for group in _GROUPS:
        group.validate(doc)
    _validate_probe_rules(doc)
    _validate_flash_decode(doc)
    _cross_field(doc)
    return doc
