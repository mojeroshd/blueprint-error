#!/usr/bin/env python3
"""FROZEN FORMAT — still-preflight BEFORE the full render
(stability build, 2026-11-24; shora #4 item 3).

The episode still-preflight: every data layer and the stills
pack run BEFORE any full render is packaged or started, and
the run is bound into a preflight record the render entry
points demand:

    validate_shotlist.py        (contracts + limits + audits)
    build_manifest.mjs          (the layout record)
    tools/geometry_check.mjs    (resolved boxes, no pixels)
    word_sync_audit.py          (word reveals vs ASR onsets;
                                 R7-F3, post-E8 fix build — a
                                 FAIL here fails the preflight,
                                 no bypass flag)
    window_gates.py             (the limits.json window gates
                                 from shotlist + manifest data:
                                 plate lead per element, text
                                 hold, band draw, count window,
                                 first reveal; R5-#15/#16 with the
                                 addendum's corrected plate logic)
    asset_mix.py                (the episode's asset mix from
                                 shotlist + pool data: text-page
                                 subject vs flat backing, people,
                                 maps, objects/places, graphics-
                                 only; W2, post-E8 fix build — a
                                 measurement embedded in the
                                 record, gated by episode_state
                                 D15, never by this tool)
    build_stills_pack.py        (the cold-review pack)

Layer order rationale: both new layers are pure-data checks on
inputs that already exist at that point (word-sync needs only
the shotlist + the ASR word timings; the window gates need the
shotlist + the manifest the layout layer just built), so they
run after geometry and before the host-render/pack steps —
a desynced or window-violating episode fails before any still
is rendered or packed, not after.

The stills themselves are rendered by the host project between
the geometry check and the pack (the library has no renderer);
this tool takes --stills-dir as an input and binds the key
still of every shot into the record:

    preflight-record.json {
      shotlist_sha256, pool_sha256, cues_sha256,
      manifest_sha256, pack_sha256,
      manifest_540p_sha256,   <- v2.10 (D3): the layout also
                ran at 960x540; feasibility is resolution-
                dependent and samples render at 540p
      face_check: {...}       <- v2.11 (Class B): the face
                gate's section (tools/face_overlap.py) —
                faces enumerated on the raw backings, judged
                on derived geometry; layers.face_overlap
                carries its verdict, face_adjudications_
                sha256 binds the episode's face adjudications
                (depiction / false_face / manual_face rows)
      zoom_framing: {...}   <- 2026-12-04 root fix; gate
                repair 2026-12-04: the camera's end target
                vs the recorded eye band plus the natural-
                framing band, every recorded face judged,
                on the raw backings
                (tools/zoom_framing_check.py);
                layers.zoom_framing carries its verdict
      endcard: {...}        <- 2026-12-04 root fix; gate
                repair 2026-12-04: every card (any
                template, all fields) vs the series
                catalogue and the production queue
                (tools/endcard_check.py, record:
                docs/series-catalogue.json), the
                catalogue's SHA-256 bound in the section;
                layers.endcard carries its verdict
      audio_denylist: {...} <- root-fix batch 2, item 6:
                the banned horn sting refused by content
                hash over the episode's audio assets (the
                packet directory's audio files plus any
                --audio-file assets; tools/
                audio_denylist.py); layers.audio_denylist
                carries PASS, or NO_AUDIO when the episode
                presented no audio file to hash
      probes: [{shot_id, key_still, key_still_sha256,
                frame_in_shot}]   <- the key still's ACTUAL
                frame: in film mode the extracted final
                probe's shot-relative coordinate (plus
                key_still_timestamp_s, its film PTS), the
                frame tools/determinism_check.py compares
                against the joined render; pre-render, the
                held-final convention (the shot's last
                frame)
      window_gates: {...}   <- window_gates.compute output,
                               verbatim (the shared contract;
                               tools/window_gates.py)
      asset_mix: {...}      <- asset_mix.compute_mix output's
                               mix section, verbatim (the shared
                               contract; tools/asset_mix.py) —
                               the D15 gate reads text_flat_pct
                               from here
      asr_words_sha256      <- the ASR word timings the
                               word-sync layer audited against
      asr_master_sha256,    <- the v2.12 item-9 binding:
      asr_binding,             the sealed alignment's master
      asr_correction_log_      stream hash, whether the
        sha256                   consumed stream IS that
                               master ("master") or a corrected
                               derivative chained to it through
                               its derivation log ("derivative"),
                               and that log's hash (null in
                               master mode). The binding is
                               verified before any layer runs;
                               an unbound stream fails the
                               preflight and a missing
                               --alignment makes it INCOMPLETE
      stills: {dir, count, fingerprint, files: [{name,
                sha256}]}   <- provenance (R5-#15 half): the
                fingerprint is a hash over the sorted
                (name, sha256) pairs of ALL stills in the
                host-rendered stills dir, not only the key
                stills bound in probes — a still in the pack
                can be tied to the render step that produced
                this dir
      record_sha256         <- self-hash (R6-F12): SHA-256
                               over the canonical record JSON
                               minus this field (the
                               episode_state _seal pattern);
                               verify with --verify-record
    }

package_render_inputs.py and render_chunks.py (full mode)
refuse a shotlist whose hash no record matches: a full render
can no longer start from data no preflight ever saw.

Usage:
  python3 tools/still_preflight.py --shotlist S --pool P \
      --cues C --assets-dir A --stills-dir D --asr-words W \
      --out preflight-record.json [--work-dir W] [--fps 30]
  python3 tools/still_preflight.py --verify-record R
Exit 0 and the record written when every layer passes;
exit 1 (and NO record) on the first failing layer.

WS2 (2026-12-10): the seal record above is still written
only on a full pass — but every run, pass or fail, now also
appends one line to an append-only run log (JSONL;
preflight-runs.jsonl beside --out, or --run-log): the
per-layer verdicts and timings the yield ledger is built
from (tools/build_yield_ledger.py). A failing preflight
used to leave no trace of the layers that ran before the
failure (red-team finding Y1); now it leaves exactly one
run record, and the layers it never reached are named
not_run in it, never passed.
--asr-words is required: without ASR word timings the
word-sync layer cannot run, and the preflight fails closed.
--verify-record recomputes the record's self-hash
(record_sha256) and exits 0 only when it matches.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import acoustic_onsets as ao  # noqa: E402  (lib-2.16 acoustic binding)
import asset_mix  # noqa: E402  (the asset-mix contract)
import audio_denylist as ad  # noqa: E402  (root-fix batch 2, item 6)
import build_stills_pack as bsp  # noqa: E402  (key-still rules)
import chart_plate_margin as cpm  # noqa: E402  (lib-2.16 label reserve)
import check_runner as cr  # noqa: E402  (v2.11 status model)
import endcard_check as ec  # noqa: E402  (2026-12-04 root-fix layer)
import face_overlap as fo  # noqa: E402  (v2.10 item B layer)
import lean_contract as lc  # noqa: E402  (WS3 honest producer)
import narration_assembly as na  # noqa: E402  (v2.9 assembly layer)
import spec_parity_check as spc  # noqa: E402  (programme item (h): spec <-> manifest parity)
import window_gates  # noqa: E402  (the window-gates contract)
import word_sync_audit as wsa  # noqa: E402  (R7-F3 layer logic)
import zoom_framing_check as zf  # noqa: E402  (2026-12-04 root-fix layer)

VALIDATOR = HERE / "validate_shotlist.py"
MANIFEST = HERE / "build_manifest.mjs"
GEOMETRY = HERE / "geometry_check.mjs"
PACKER = HERE / "build_stills_pack.py"
DEFAULT_LIMITS = HERE.parent / "src" / "limits.json"
DEFAULT_SPEC = HERE.parent / "src" / "deliverable-spec.json"


def _engaged_episode(shotlist):
    """The episode number the packet's requirements key
    to (round-3 hash binding): the shot ids' consistent
    E## prefix wins — the same fail-closed identity rule
    the validator applies (_episode_number_checked); the
    declared episode field is the fallback when the ids
    carry no consistent prefix. None when neither speaks.
    """
    declared = None
    ep = shotlist.get("episode")
    if isinstance(ep, str):
        m = re.match(r"e(\d+)\b", ep.strip().lower())
        if m:
            declared = int(m.group(1))
    ids = set()
    for s in shotlist.get("shots") or []:
        if isinstance(s, dict) \
                and isinstance(s.get("shot_id"), str):
            m = re.match(r"E(\d+)[_-]", s["shot_id"])
            if m:
                ids.add(int(m.group(1)))
    if len(ids) == 1:
        return ids.pop()
    return declared


def _headline_group_spoken_in_shot(group, shot, asr_words):
    """True when a headline group's content words are
    actually spoken inside its shot (same content-word
    rule as wsa.headline_group_anchor: len >= 3, not a
    stopword), whether or not any spoken word sits
    within the anchor tolerance of the group's reveal.

    This is what separates a genuinely unspoken
    paraphrase (exempt: no matching word in the shot)
    from a spoken-but-mistimed headline (CR, PR #8
    review 6426069946): the anchor helper rejects the
    latter, but its words ARE in the narration, seconds
    from where the text appears — dropping it from the
    coverage denominator let the layer PASS on the
    remaining groups while the headline sat on screen
    through measured silence. A group with no content
    words binds to nothing and is not spoken; a shot
    whose window cannot be read cannot prove the words
    fall outside it, so any matching spoken word counts
    (fail closed)."""
    if not isinstance(group, dict):
        return False
    # Normalised tokens (wsa.headline_tokens, CR PR
    # #8 review 6430401364): CAFÉ -> cafe, matching
    # the ASR form; ASCII tokenisation made it
    # "caf", so a spoken-but-mistimed accented
    # headline read as genuinely unspoken and left
    # the coverage denominator.
    group_words = wsa.headline_content_words(
        group.get("text"))
    if not group_words:
        return False
    start = shot.get("start")
    end = shot.get("end")
    if not isinstance(end, (int, float)) \
            and isinstance(start, (int, float)) \
            and isinstance(shot.get("duration_s"),
                           (int, float)):
        end = start + shot["duration_s"]
    window_known = isinstance(start, (int, float)) \
        and isinstance(end, (int, float))
    for word in asr_words or []:
        if not isinstance(word, dict):
            continue
        w_start = word.get("start")
        if not isinstance(w_start, (int, float)):
            continue
        forms = wsa.headline_tokens(word.get("word"))
        if not (group_words & set(forms)):
            continue
        if not window_known:
            return True
        w_end = word.get("end")
        if not isinstance(w_end, (int, float)) \
                or w_end < w_start:
            w_end = w_start
        # Spoken in the shot: the word's interval
        # overlaps [start, end). A word ending exactly
        # at the shot start belongs to the previous
        # shot; one starting at the end, to the next.
        if w_start < end and w_end > start:
            return True
    return False


def _bindable_reveal_count(shotlist_doc, early_tol=0.05,
                           asr_words=None, silences=None):
    """Reveals the acoustic binding could judge: statement
    words/groups, headline groups, and element bindings
    (diagram steps/subs, timeline/unitgrid elements,
    value/compare sync reveals). Applicability and the
    acoustic_checked==0 fail-closed rule derive from this
    count, never from a flag.

    Headline groups count when the audit would judge
    them OR when their content is spoken in the shot
    without a valid timing binding: with asr_words
    supplied, a headline group (the audit's headline
    branch: KineticStatement, headline, groups, no
    words) with no spoken anchor under
    wsa.headline_group_anchor — the audit's own rule —
    and no matching word spoken in the shot is a
    genuinely unspoken paraphrase: not word-bound, not
    counted as checked there, and it must not inflate
    this denominator, or a packet whose judged reveals
    all pass refuses INCOMPLETE (CR, PR #8 review
    6425046859). But a group whose words are spoken in
    the shot outside the anchor tolerance is a timing
    failure, not an exemption (CR, PR #8 review
    6426069946): it stays in the denominator, the audit
    never counts it checked, and the coverage rule
    refuses INCOMPLETE instead of PASSing on the
    remaining groups. Without asr_words the count is the
    potential total (every headline group counted): the
    applicability probe that decides whether the master
    must be measured at all, before silences exist to
    anchor against. A headline shot whose start is not a
    number cannot be anchor-matched and counts (fail
    closed; the audit itself refuses such a shot)."""
    n = 0
    for shot in (shotlist_doc or {}).get("shots") or []:
        props = shot.get("props") or {}
        st = props.get("statement") or {}
        # A diagram host suppresses the statement: the
        # renderer removes statement elements beside a
        # hero diagram (layout.mjs heroDiagramElements),
        # so its words/groups paint no pixels and are not
        # film reveals in ANY statement mode. Counting a
        # hidden group whose words are spoken later in
        # the shot inflated the denominator past the
        # judged title/node reveals and refused
        # INCOMPLETE on text the viewer never sees (CR
        # PR #8 review 6429625073); the audit likewise
        # excludes suppressed words/groups from
        # acoustic_checked (review 6430044715), so neither
        # side of the coverage ratio counts them. The
        # painted title and node reveals below stay
        # counted.
        _suppressed = ((props.get("diagram") or {})
                       .get("layout") is not None)
        # Unspoken punctuation entries (a standalone dash
        # sharing the previous word's reveal) are timed by
        # the audit's ride-the-previous-word check but
        # never increment acoustic_checked — counting them
        # here made two checked spoken words read as
        # incomplete coverage (CR PR #8 review
        # 6429625073). Only entries carrying a spoken
        # token are acoustic reveals, judged by the
        # audit's own Unicode-aware norm (review
        # 6430044715): привет normalises to privet and
        # pairs with speech, so it is a bindable reveal;
        # an ASCII predicate counted it zero and could
        # skip acoustic-master measurement entirely. A
        # dash normalises to no alphanumeric character
        # and stays exempt.
        if not _suppressed:
            n += sum(
                1 for _w in st.get("words") or []
                if any(_c.isalnum() for _c in wsa.norm(
                    str(_w.get("text") or "")
                    if isinstance(_w, dict)
                    else str(_w or ""))))
        _groups = st.get("groups") or []
        if _suppressed:
            pass
        elif asr_words is not None and st.get("headline") \
                and _groups and not st.get("words") \
                and shot.get("template") == "KineticStatement" \
                and isinstance(shot.get("start"),
                               (int, float)):
            n += sum(
                1 for _g in _groups
                if wsa.headline_group_anchor(
                    _g, shot["start"], asr_words,
                    silences) is not None
                or _headline_group_spoken_in_shot(
                    _g, shot, asr_words))
        else:
            n += len(_groups)
        dg = props.get("diagram") or {}
        # Painted diagram titles are judged on every
        # painting host (CR PR #8 review 6431424242):
        # mirror word_sync_audit's scope and anchor rule
        # exactly — hero hosts carrying a diagram layout,
        # plus the KineticStatement headline-groups shape;
        # headline groups declare the anchor, other hosts
        # anchor at the shot start.
        _title_scope = dg.get("title") and (
            (shot.get("template")
             in wsa.HERO_DIAGRAM_HOSTS
             and dg.get("layout") is not None)
            or (shot.get("template") == "KineticStatement"
                and st.get("headline") and st.get("groups")
                and not st.get("words")))
        if _title_scope:
            # A judged painted title increments
            # acoustic_checked in word_sync_audit (bound
            # claim past the painter default, or titleAt
            # absent/null), so it must be in the bindable
            # total too — otherwise its measured check
            # offsets another unchecked reveal and the
            # coverage total passes (CR8, same offset class
            # as UnitGrid2 highlighted below). The
            # headline-first title (explicit titleAt,
            # anchor at shot start) is not counted: its
            # early side is exempt, and a late or
            # unmeasured explicit reveal blocks by
            # violation/INCOMPLETE, not by count.
            _ats = [g.get("at", 0)
                    for g in st.get("groups") or []
                    if isinstance(g, dict)
                    and isinstance(g.get("at", 0),
                                   (int, float))
                    and not isinstance(g.get("at", 0),
                                       bool)]
            _anc = (min(_ats)
                    if st.get("headline") and _ats
                    and not st.get("words") else 0.0)
            if _anc > 0.1 + early_tol \
                    or dg.get("titleAt") is None:
                n += 1
        n += len(dg.get("steps") or [])
        n += sum(1 for nd in dg.get("nodes") or []
                 if isinstance(nd, dict)
                 and nd.get("sub_at") is not None)
        chart = props.get("chart") or {}
        for key in ("events", "milestones", "states"):
            n += len(chart.get(key) or [])
        if shot.get("template") == "UnitGrid2" \
                and not chart.get("states") \
                and chart.get("highlighted") is not None:
            # Single-state form: element_binding_problems
            # judges it as one state element, so it must be
            # in the bindable total or its acoustic check
            # could offset another unchecked reveal (CR8).
            n += 1
        val = props.get("value") or {}
        n += len(val.get("anchors") or [])
        if val.get("sync"):
            n += 1
        compare = props.get("compare") or {}
        n += len(compare.get("items") or [])
        if (compare.get("delta") or {}).get("text"):
            n += 1
    return n


def _acoustic_unchecked(silences, bindable_reveals,
                        acoustic_checked):
    """True when silences were measured and bindable
    reveals exist but none was acoustically checked — the
    layer is INCOMPLETE, never PASS (E21 visual round:
    headline/element reveals skipped acoustic judging, so
    a measured master could still certify nothing)."""
    # CR10: coverage, not one-hit — every bindable reveal
    # must be acoustically checked; a skipped reveal is an
    # absent check, never a pass.
    return (silences is not None and bindable_reveals > 0
            and (acoustic_checked or 0) < bindable_reveals)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --- WS2 yield-ledger run records (lean-contract migration,
# 2026-12-10; red-team finding Y1) ---
#
# Until WS2, a FAILING preflight wrote no record at all: the
# run stopped at the first failing layer and every verdict the
# earlier layers had produced — including catches by blocking
# checks — vanished, so the yield ledger could never see them
# (the recorded case: word-sync's 34 E15 early reveals counted
# 0). The seal record above keeps its exact semantics (written
# only on a full pass; the render gates key on it). BESIDE it,
# every run now appends ONE line to an append-only run log
# (JSONL): per-layer verdicts in the ledger vocabulary
# (PASS / FAIL / INCOMPLETE / NOT_APPLICABLE), per-layer
# seconds, the run's input hashes and this tool's own hash,
# and the run's source (production | replay). A layer the run
# never reached is listed under not_run — never as a pass.
# tools/build_yield_ledger.py reconciles these logs into
# docs/ledger/yield-ledger.md.
RUN_LOG_NAME = "preflight-runs.jsonl"
RUN_LAYERS = [
    "input_gate", "asr_binding", "face_stage", "validator",
    "layout", "layout_540p", "geometry", "word_sync",
    "assembly", "window_gates", "chart_plate_margin",
    "spec_parity", "stills_pack", "band_fit", "face_overlap",
    "zoom_framing", "endcard", "audio_denylist",
]
# The layers' own verdict spellings, normalised into the
# ledger vocabulary. FINDINGS (spec-parity on a pre-era
# packet) means the check fired and found divergences the era
# does not enforce — a firing, recorded as FAIL with the raw
# spelling preserved beside it.
# WS3 honest producer (2026-12-10): every registry id this
# tool owns — preflight.* and layer.* — gets a verdict in
# the run record and the seal record; a layer that never
# ran reads INCOMPLETE / not_run, never absent. The owned
# set derives from the registry itself, so count equality
# cannot drift. layout + layout_540p are two executions of
# ONE registry check (preflight.layout): their verdicts
# merge FAIL-first, explicitly — never last-wins.
LAYER_CHECK_IDS = {
    "input_gate": "preflight.input_type",
    "asr_binding": "preflight.asr_binding",
    "face_stage": "preflight.face_stage",
    "validator": "preflight.validator",
    "layout": "preflight.layout",
    "layout_540p": "preflight.layout",
    "geometry": "preflight.geometry",
    "word_sync": "preflight.word_sync",
    "assembly": "preflight.assembly",
    "window_gates": "preflight.window_gates",
    "chart_plate_margin": "preflight.chart_plate_margin",
    "spec_parity": "preflight.spec_parity",
    "stills_pack": "preflight.stills_pack",
    "band_fit": "preflight.band_fit",
    "face_overlap": "layer.face_overlap",
    "zoom_framing": "layer.zoom_framing",
    "endcard": "preflight.endcard",
    "audio_denylist": "preflight.audio_denylist",
}
OWNED_CHECK_IDS = tuple(sorted(
    rid for rid in lc.CHECK_REGISTRY
    if rid.startswith(("preflight.", "layer."))))
# The validator subprocess owns validator.* + focal_face.*;
# its verdict document merges into this run's record.
VALIDATOR_CHECK_IDS = tuple(sorted(
    rid for rid in lc.CHECK_REGISTRY
    if rid.startswith(("validator.", "focal_face."))))
_VERDICT_RANK = {"FAIL": 3, "INCOMPLETE": 2,
                 "NOT_APPLICABLE": 1, "PASS": 0}


def _merge_layer_verdict(old, new):
    """Two executions of one registry check (layout at two
    resolutions): the worse verdict stands."""
    if old is None:
        return new
    return old if _VERDICT_RANK.get(old, 2) >= \
        _VERDICT_RANK.get(new, 2) else new


_RUN_VERDICT_MAP = {"PASS": "PASS", "FAIL": "FAIL",
                    "INCOMPLETE": "INCOMPLETE",
                    "NO_AUDIO": "NOT_APPLICABLE",
                    "FINDINGS": "FAIL"}


def _run_verdict(raw):
    return _RUN_VERDICT_MAP.get(raw, raw)


class RunRecorder:
    """One run's yield-ledger record, appended on EVERY exit.

    main() drives it with begin()/verdict() at the layer
    boundaries; finish() is called by the main() wrapper with
    the run's exit code. When a run stops inside a layer that
    never recorded a verdict, that layer carries the run's own
    exit verdict (FAIL for exit 1, INCOMPLETE for exit 3) —
    the layer in progress when the run stopped is the layer
    that stopped it. finish() never raises: a run-log failure
    must not change the preflight's own verdict or exit code.
    """

    def __init__(self, path, source, args):
        self.path = Path(path)
        self.source = source
        self.args = args
        self.started = datetime.now(timezone.utc)
        self._t0 = time.monotonic()
        self._verdicts = {}   # layer -> (verdict, raw, seconds)
        self._check_verdicts = {}  # registry id -> verdict
        self._check_conflicts = []
        self._begun = {}      # layer -> monotonic start
        self.current = None
        self.finished = False

    def begin(self, layer):
        self.current = layer
        self._begun[layer] = time.monotonic()

    def verdict(self, layer, raw, judged=None):
        start = self._begun.get(layer)
        seconds = (None if start is None
                   else round(time.monotonic() - start, 3))
        self._verdicts[layer] = (_run_verdict(raw), raw,
                                 seconds, judged)
        if self.current == layer:
            self.current = None

    def check_verdict(self, check_id, verdict):
        """Record one registry-id verdict (guard exits, the
        validator's document). A duplicate verdict for one
        id is REFUSED — recorded as a conflict and read
        INCOMPLETE, never last-wins (WS3)."""
        if check_id in self._check_verdicts and \
                self._check_verdicts[check_id] != verdict:
            self._check_conflicts.append(check_id)
            self._check_verdicts[check_id] = "INCOMPLETE"
            return
        self._check_verdicts[check_id] = verdict

    def absorb_check_verdicts(self, verdicts):
        for rid, verdict in (verdicts or {}).items():
            self.check_verdict(rid, verdict)

    def owned_check_verdicts(self):
        """Registry-id verdicts for every id this tool owns
        plus the validator's, from layer verdicts and the
        explicit check verdicts. Ids with no verdict are
        absent here and named by check_not_run()."""
        out = {}
        for layer, (verdict, _raw, _sec, *_j) in \
                self._verdicts.items():
            rid = LAYER_CHECK_IDS.get(layer)
            if rid is not None:
                out[rid] = _merge_layer_verdict(
                    out.get(rid), verdict)
        for rid, verdict in self._check_verdicts.items():
            if rid in out and out[rid] != verdict:
                out[rid] = "INCOMPLETE"
                if rid not in self._check_conflicts:
                    self._check_conflicts.append(rid)
            else:
                out[rid] = verdict
        return out

    def check_not_run(self):
        have = self.owned_check_verdicts()
        return [rid for rid in OWNED_CHECK_IDS
                + VALIDATOR_CHECK_IDS if rid not in have]

    def absorb(self, layers):
        """Fill verdicts from the seal record's layers dict
        (success path): any layer the explicit notes missed
        takes the record's own verdict, without timing."""
        for name, raw in (layers or {}).items():
            if name in RUN_LAYERS and name not in self._verdicts:
                self._verdicts[name] = (_run_verdict(raw), raw,
                                        None, None)

    def _input_hashes(self):
        out = {}
        for key, path in (("shotlist", self.args.shotlist),
                          ("pool", self.args.pool),
                          ("cues", self.args.cues),
                          ("narration", self.args.narration),
                          ("asr_words", self.args.asr_words)):
            sha = None
            if path:
                try:
                    sha = sha256_bytes(Path(path).read_bytes())
                except OSError:
                    sha = None
            out[key + "_sha256"] = sha
        return out

    def _episode(self):
        try:
            doc = json.loads(
                Path(self.args.shotlist).read_bytes())
            return _engaged_episode(doc)
        except (OSError, ValueError, AttributeError):
            return None

    def finish(self, exit_code, crashed=False):
        if self.finished:
            return True
        self.finished = True
        try:
            status = ("PASS" if exit_code == 0 else
                      "INCOMPLETE" if exit_code
                      == cr.EXIT_INCOMPLETE else "FAIL")
            failed_layer = None
            if status != "PASS" and self.current is not None:
                layer = self.current
                if layer not in self._verdicts:
                    start = self._begun.get(layer)
                    seconds = (None if start is None else
                               round(time.monotonic() - start,
                                     3))
                    self._verdicts[layer] = (status, status,
                                             seconds, None)
                failed_layer = layer
            checks = {}
            for layer in RUN_LAYERS:
                if layer not in self._verdicts:
                    continue
                verdict, raw, seconds, judged = \
                    self._verdicts[layer]
                entry = {"verdict": verdict, "seconds": seconds,
                         # A FAIL is a CANDIDATE catch only; it
                         # counts as a catch in the ledger when
                         # a human confirms it there. Editing
                         # content to please a checker is not a
                         # catch (yield-ledger rule, WS2).
                         "catch": "unconfirmed"}
                if raw != verdict:
                    entry["raw_verdict"] = raw
                if judged is not None:
                    # Items actually judged: zero judged
                    # is NOT_APPLICABLE in the ledger,
                    # never a PASS exposure (H).
                    entry["judged"] = judged
                checks[layer] = entry
            inputs = self._input_hashes()
            record = {
                "kind": "preflight_run",
                "schema": 1,
                "run_id": hashlib.sha256(
                    (self.started.isoformat()
                     + str(os.getpid())).encode()
                    + (inputs["shotlist_sha256"] or "")
                    .encode()).hexdigest()[:16],
                "started": self.started.isoformat(),
                "finished": datetime.now(timezone.utc)
                .isoformat(),
                "duration_s": round(
                    time.monotonic() - self._t0, 3),
                "source": self.source,
                "episode": self._episode(),
                "exit_status": status,
                "exit_code": exit_code,
                "crashed": crashed,
                "failed_layer": failed_layer,
                "inputs": inputs,
                "tool_sha256": sha256_bytes(
                    Path(__file__).resolve().read_bytes()),
                "checks": checks,
                "not_run": [layer for layer in RUN_LAYERS
                            if layer not in self._verdicts],
                # WS3: one verdict per owned registry id
                # (this tool's + the validator's); ids the
                # run never reached are named, not absent.
                "check_verdicts":
                    self.owned_check_verdicts(),
                "check_not_run": self.check_not_run(),
                "check_verdict_conflicts":
                    sorted(set(self._check_conflicts)),
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, sort_keys=True)
                         + "\n")
            return True
        except Exception as exc:
            # H: writer failure must not fail open — the
            # caller turns a PASS with no run record into
            # a refusal, so the ledger's incompleteness
            # is visible, never silent.
            print(f"preflight: ERROR — the yield-ledger run "
                  f"record could not be appended to {self.path} "
                  f"({exc})",
                  file=sys.stderr)
            return False


_BINARY_LABELS = (
    (b"RIFF", 8, b"WAVE", "a WAV audio file"),
    (b"fLaC", None, None, "a FLAC audio file"),
    (b"ID3", None, None, "an MP3 audio file"),
    (b"OggS", None, None, "an Ogg media container"),
    (b"MThd", None, None, "a MIDI file"),
)


def _binary_kind(raw: bytes):
    """Name a known binary container by its magic bytes."""
    for magic, off, magic2, label in _BINARY_LABELS:
        if raw[:len(magic)] != magic:
            continue
        if off is not None and raw[off:off + len(magic2)] != magic2:
            continue
        return label
    if len(raw) >= 8 and raw[4:8] == b"ftyp":
        return "an MP4/M4A media container"
    if raw[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "an MP3 audio file"
    return None


def input_type_error(flag: str, path):
    """Type-check one text/JSON input at the door (2026-12-05).

    A wrong-type input used to surface deep inside the run as a
    bare UnicodeDecodeError — the recorded case is the episode's
    WAV handed to --narration, whose text is forwarded to the
    validator. Returns a refusal message naming the flag and what
    the file actually looks like, or None when the head of the
    file is plausible UTF-8 text. An unreadable file returns None:
    the layers below already fail closed on it, as before.
    """
    try:
        raw = Path(path).read_bytes()[:8192]
    except OSError:
        return None
    label = _binary_kind(raw)
    if label is not None:
        return (f"--{flag} was handed {label} ({path}); this "
                f"input must be a text file")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        # A multi-byte character split by the 8192-byte cut is
        # OUR truncation, not the file's defect (E16, 2026-12-08:
        # the sealed narration's em-dash straddles byte 8192 and
        # the door refused a valid file). The split is ours only
        # when the file continues past the slice and the sole
        # failure is the partial character at the very tail;
        # every other decode failure is the file's own and the
        # refusal below stands.
        split_tail = False
        if exc.reason == "unexpected end of data" \
                and exc.start >= len(raw) - 3:
            try:
                split_tail = Path(path).stat().st_size > len(raw)
            except OSError:
                split_tail = False
        if not split_tail:
            return (f"--{flag} file is not UTF-8 text ({path}); "
                    f"this input must be a text file")
    return None


def verify_asr_binding(asr_raw, alignment_doc, log_doc):
    """v2.12 item 9 — bind the ASR stream the word-sync layer is
    about to audit to the episode's sealed narration alignment.

    The sealed alignment binds ONE master stream by hash
    (narration-alignment.json's asr_sha256 — the voice stage's
    raw ASR). The preflight may consume that master itself, or
    a corrected derivative of it; a derivative binds only
    through its derivation log, which must name the SAME master
    as both its raw source and its sealed-alignment cross-check
    (the episode correctors' recorded shape: raw_asr_sha256,
    sealed_alignment_asr_sha256, item9_crosscheck == "PASS").

    Returns (mode, master_sha256, derivative_sha256) with mode
    "master" or "derivative". Raises ValueError on any broken
    link — a stream that cannot chain to the sealed master is
    not a stream this preflight may pass on (the E11/E12 defect
    class: a scene-side stream silently differing from the
    sealed one)."""
    derivative_sha = sha256_bytes(asr_raw)
    master_sha = (alignment_doc.get("asr_sha256")
                  if isinstance(alignment_doc, dict) else None)
    if not (isinstance(master_sha, str) and len(master_sha) == 64
            and set(master_sha) <= set("0123456789abcdef")):
        raise ValueError(
            "the sealed alignment carries no usable asr_sha256 "
            "— there is no sealed master stream to bind to")
    if derivative_sha == master_sha:
        return ("master", master_sha, derivative_sha)
    if log_doc is None:
        raise ValueError(
            "the consumed ASR stream is not the sealed master "
            f"(its sha256 {derivative_sha[:12]}… != the sealed "
            f"asr_sha256 {master_sha[:12]}…) and no derivation "
            "log binds it to that master — a corrected stream "
            "must carry its corrector's log (v2.12 item 9)")
    if not isinstance(log_doc, dict) \
            or log_doc.get("raw_asr_sha256") != master_sha:
        raise ValueError(
            "the derivation log's raw_asr_sha256 does not name "
            "the sealed master — this derivative descends from "
            "a different stream than the voice stage sealed "
            "(v2.12 item 9)")
    if log_doc.get("sealed_alignment_asr_sha256") != master_sha \
            or log_doc.get("item9_crosscheck") != "PASS":
        raise ValueError(
            "the derivation log carries no PASS item-9 "
            "cross-check against the sealed alignment "
            "(v2.12 item 9)")
    return ("derivative", master_sha, derivative_sha)


def _canonical(record) -> bytes:
    """The episode_state _seal encoding: canonical JSON over
    the record minus its digest field."""
    return (json.dumps({k: v for k, v in record.items()
                        if k != "record_sha256"},
                       sort_keys=True, ensure_ascii=False, indent=2,
                       allow_nan=False) + "\n").encode()


def seal_record(record) -> dict:
    record["record_sha256"] = sha256_bytes(_canonical(record))
    return record


def verify_record(record) -> bool:
    """Recompute the record's self-hash and compare."""
    stored = record.get("record_sha256")
    if not stored:
        return False
    return sha256_bytes(_canonical(record)) == stored


def band_edge_crops(still_path, bbox, out_dir, shot_id,
                    frame_w, frame_h):
    """v2.7 D4: the band-fit visual proof. Crop a strip around
    each edge of the manifest band bbox (scaled from manifest
    frame pixels to the still's pixels), enlarge 2x, and save
    the four strips where a reviewer can SEE whether the band
    slices characters or encloses blank page — the check the
    owner's eye did on E9. Returns [{side, file, sha256}]."""
    from PIL import Image
    im = Image.open(still_path)
    sw, sh = im.size
    kx, ky = sw / frame_w, sh / frame_h
    bx, by = bbox["x"] * kx, bbox["y"] * ky
    bw, bh = bbox["w"] * kx, bbox["h"] * ky
    half = 24
    strips = {
        "left": (bx - half, by - 8, bx + half, by + bh + 8),
        "right": (bx + bw - half, by - 8, bx + bw + half, by + bh + 8),
        "top": (bx - 8, by - half, bx + bw + 8, by + half),
        "bottom": (bx - 8, by + bh - half, bx + bw + 8, by + bh + half),
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for side, (x0, y0, x1, y1) in strips.items():
        box = (max(0, int(x0)), max(0, int(y0)),
               min(sw, int(x1)), min(sh, int(y1)))
        crop = im.crop(box)
        crop = crop.resize((crop.width * 2, crop.height * 2),
                           Image.BILINEAR)
        f = out_dir / f"{shot_id}_edge-{side}.png"
        crop.save(f)
        out.append({"side": side, "file": f.name,
                    "sha256": sha256_bytes(f.read_bytes())})
    return out


BAND_SHEET_EDGE = (220, 30, 30)  # the contact sheet's
# boundary colour (v2.11, Class I): a saturated red no
# document page or gold band carries, so a boundary pixel
# on the sheet is unambiguously the DRAWN boundary.


def band_boundary_sheet(still_path, band_el, out_dir,
                        shot_id, frame_w, frame_h):
    """The band-boundary contact sheet (v2.11, Class I):
    the still cropped to the band's union bbox (with
    margin), enlarged 2x, with every derived per-line
    segment's boundary drawn over the still at its
    recorded position and the shot labelled — the
    reviewer's one-glance proof that each line's band
    hugs its ink and slices nothing. A band whose recorded
    boundaries sit off the ink (a shifted element) SHOWS
    the defect on the sheet: the drawn boundaries cut the
    glyphs. Returns {"file", "sha256"}."""
    from PIL import Image, ImageDraw
    im = Image.open(still_path).convert("RGB")
    sw, sh = im.size
    kx, ky = sw / frame_w, sh / frame_h
    bb = band_el["bbox"]
    bx, by = bb["x"] * kx, bb["y"] * ky
    bw, bh = bb["w"] * kx, bb["h"] * ky
    half = 24
    cx0 = max(0, int(bx - half))
    cy0 = max(0, int(by - half))
    cx1 = min(sw, int(bx + bw + half))
    cy1 = min(sh, int(by + bh + half))
    crop = im.crop((cx0, cy0, cx1, cy1))
    crop = crop.resize((crop.width * 2, crop.height * 2),
                       Image.BILINEAR)
    label_h = 28
    sheet = Image.new("RGB", (crop.width,
                              crop.height + label_h),
                      (16, 16, 16))
    sheet.paste(crop, (0, label_h))
    dr = ImageDraw.Draw(sheet)
    dr.text((8, 8), f"{shot_id} — BAND BOUNDARY (DERIVED)",
            fill=(240, 240, 240))
    for seg in band_el.get("lines") or []:
        x0 = (seg["x"] * kx - cx0) * 2
        y0 = label_h + (seg["y"] * ky - cy0) * 2
        x1 = (seg["x"] + seg["w"]) * kx
        y1 = (seg["y"] + seg["h"]) * ky
        dr.rectangle([x0, y0, (x1 - cx0) * 2,
                      label_h + (y1 - cy0) * 2],
                     outline=BAND_SHEET_EDGE, width=3)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"{shot_id}_sheet.png"
    sheet.save(f)
    return {"file": f.name,
            "sha256": sha256_bytes(f.read_bytes())}


def run_band_layer(shotlist, manifest_doc, pack_dir,
                   by_shot, env):
    """The band-fit layer (v2.7 D4; factored out v2.11
    Class I on the run_face_layer pattern): for every
    banded shot — props.passage names the band now; the
    authorable rectangle is deleted — the edge crops AND
    the band-boundary contact sheet from the still where
    the band is complete (the "band" probe when the build
    recorded one, else the key still). A banded shot with
    no manifest band element, no usable still, or a band
    element carrying no derived segments fails the layer:
    the fit must be visually verified per episode, not
    adjudicated from geometry. Returns (band_fit, fail) —
    fail is the failure message or None."""
    band_fit = {}
    band_els = {}
    for mshot in manifest_doc["shots"]:
        for el in mshot.get("elements", []):
            if el.get("kind") == "band":
                band_els[mshot["shot_id"]] = el
    for shot in shotlist["shots"]:
        sid = shot["shot_id"]
        if not (shot.get("props") or {}).get("passage"):
            continue
        el = band_els.get(sid)
        stills = by_shot.get(sid) or []
        chosen = next((probe.path for probe in stills
                       if probe.label.lower() == "band"),
                      None)
        if chosen is None and stills:
            chosen = bsp.key_still(stills)
        if el is None or chosen is None:
            return band_fit, (
                f"{sid} is banded but has "
                f"{'no manifest band element' if el is None else 'no usable still'} "
                f"— the band fit cannot be visually verified")
        if not el.get("lines"):
            return band_fit, (
                f"{sid}: the manifest band element carries "
                f"no derived per-line segments — the band "
                f"boundary cannot be shown (v2.11, Class I)")
        crops = band_edge_crops(
            chosen, el["bbox"], pack_dir / "band-edges", sid,
            env.get("width", 1920), env.get("height", 1080))
        # v2.9 (item 11; harvest-7 audit-4 F9): the strips
        # are CONTENT-CHECKED, not merely saved — a blank
        # or corrupt strip is not evidence of fit.
        for c in crops:
            f = pack_dir / "band-edges" / c["file"]
            ok = False
            try:
                from PIL import Image, ImageStat
                with Image.open(f) as im:
                    ok = ImageStat.Stat(
                        im.convert("L")).stddev[0] > 1.0
            except Exception:
                ok = False
            if not ok:
                return band_fit, (
                    f"{sid} edge strip {c['file']} carries "
                    f"no readable content (missing, "
                    f"unreadable or flat) — a saved file is "
                    f"not evidence of fit")
        sheet = band_boundary_sheet(
            chosen, el, pack_dir / "band-edges", sid,
            env.get("width", 1920), env.get("height", 1080))
        sf = pack_dir / "band-edges" / sheet["file"]
        ok = False
        try:
            from PIL import Image, ImageStat
            with Image.open(sf) as im:
                ok = ImageStat.Stat(
                    im.convert("L")).stddev[0] > 1.0
        except Exception:
            ok = False
        if not ok:
            return band_fit, (
                f"{sid} boundary sheet {sheet['file']} "
                f"carries no readable content — a saved "
                f"file is not evidence of fit")
        band_fit[sid] = {
            "still": chosen.name,
            "still_sha256": sha256_bytes(chosen.read_bytes()),
            "bbox": el["bbox"],
            "crops": crops,
            "sheet": sheet,
        }
    return band_fit, None


def stills_provenance(stills_dir: Path) -> dict:
    """Provenance for the host-render step (R5-#15 half): every
    still in the dir, bound by hash, plus a dir fingerprint =
    SHA-256 over the sorted (name, sha256) pairs."""
    files = []
    for p in sorted((p for p in stills_dir.iterdir() if p.is_file()),
                    key=lambda p: p.name):
        files.append({"name": p.name,
                      "sha256": sha256_bytes(p.read_bytes())})
    fp = hashlib.sha256()
    for f in files:
        fp.update(f["name"].encode())
        fp.update(b"\0")
        fp.update(f["sha256"].encode())
        fp.update(b"\n")
    return {
        "dir": str(stills_dir.resolve()),
        "render_step": "host-render: stills rendered by the host "
                       "project between the geometry and pack "
                       "layers, from the manifest this record "
                       "binds (manifest_sha256)",
        "count": len(files),
        "fingerprint": fp.hexdigest(),
        "files": files,
    }


def run(cmd):
    return subprocess.run([str(c) for c in cmd],
                          capture_output=True, text=True)


# --- Lean release contract (شورا decision, 2026-12-06) ---
# Six checks block a release: claim binding, the licence
# record, design-time framing, word-sync, render integrity
# and the final-film viewing. The face/framing layers the
# calibration proved miscalibrated against shipped,
# owner-approved episodes are ADVISORY: executed and
# reported, never blocking. This writer therefore records
# those layers' REAL verdicts and their findings under an
# `advisory` section naming the contract, and continues
# the run; the seal (episode_state.py) re-validates the
# marking — contract id, non-empty findings, and for the
# validator every finding's emitter-set kind — before
# reading any verdict as advisory (WS3: kind, never
# message text).
LEAN_RELEASE_CONTRACT = "lean-release-contract/2026-12-06"
# WS3 (2026-12-10): the private focal/face stamp copy that
# lived here is DELETED. Advisory eligibility is decided
# on the finding's emitter-set structural kind in the
# validator's verdict document (lean_contract.
# finding_advisory_eligible) — never on message text, so
# a filename or shot id carrying stamp-shaped text cannot
# steer a blocking finding into advisory (K3, executed).


def _load_validator_doc(path):
    """The validator's structured verdict document, or
    None on any doubt (missing, unparseable, duplicate
    keys, unknown ids) — the caller fails closed."""
    try:
        return lc.load_verdicts_doc(
            Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _validator_advisory_findings(doc):
    """The validator's structured findings when — and only
    when — its FAIL is entirely kind-eligible focal/face
    geometric judgements: the findings list, or None. An
    incomplete, an unmapped finding, a missing document,
    or one blocking-kind finding (a claim, licence or
    contract failure; the audit's own absence shapes)
    leaves the FAIL blocking."""
    if not doc or doc.get("incomplete") or doc.get("unmapped"):
        return None
    findings = doc.get("findings") or []
    if not findings:
        return None
    if not all(lc.finding_advisory_eligible(f)
               for f in findings):
        return None
    return list(findings)


def _face_advisory_findings(face_check):
    """One finding string per face_check violation plus
    one per recorded incomplete reason — the exact count
    the seal cross-checks against the record's own
    face_check content (_face_advisory_covers)."""
    out = []
    for v in face_check.get("violations") or []:
        out.append(
            f"{v.get('shot_id')}: rule {v.get('rule')} at "
            f"frame {v.get('frame')} — {v.get('detail', '')}")
    for s in face_check.get("shots") or []:
        for r in s.get("incomplete_reasons") or []:
            out.append(f"{s.get('shot_id')}: "
                       f"{r.get('reason')}")
    return out


def _zoom_advisory_findings(zoom_check):
    """One finding string per zoom violation on a FAIL,
    or the incomplete reason(s) on an INCOMPLETE — the
    counts the seal cross-checks (_zoom_advisory_covers)."""
    if zoom_check.get("status") == "FAIL":
        return [
            f"{v.get('shot_id')}: rule {v.get('rule')} "
            f"(dy={v.get('dy')}, end_h_frac="
            f"{v.get('end_h_frac')}, asset_share="
            f"{v.get('asset_share')})"
            for v in zoom_check.get("violations") or []]
    out = []
    if zoom_check.get("reason"):
        out.append(str(zoom_check["reason"]))
    for s in zoom_check.get("shots") or []:
        if s.get("state") == "INCOMPLETE":
            out.append(f"{s.get('shot_id')}: "
                       f"{s.get('scope_reason')}")
    return out


CARRIER_KINDS = ("photo", "doc", "map", "backdrop")
# Every painted non-carrier element occludes, whatever its
# kind or plate flag (2026-12-15 plants: a text element with
# plate=false, a diagram-node, an icon, a chart and a
# compare-bar planted over a mouth all PASSED the old
# kind whitelist plate/band/matte/map/credit + plated text,
# 2 of 4 plate forms blocked). The one exclusion is `path`:
# its element bbox is the full frame in map space, not its
# painted bounds (the route line itself is registered
# nowhere as a box; a face under a route line on a map
# carrier remains the pixel cross-check's job).
NON_OCCLUDER_KINDS = CARRIER_KINDS + ("path",)
# Registration records likewise: every record except the
# carrier itself and the route. Chart-internal drawables
# (labels, bars, nodes) sit inside the chart plate, so
# including them changes no honest verdict; a drawable
# painted over a face outside any plate now blocks.
NON_OCCLUDER_ROLES = ("face-carrier", "route")


def run_face_layer(shotlist, manifest_doc, assets_dir,
                   probe_stills, adjudication_rows, env, fps,
                   episode=None, pool_doc=None):
    """The face layer (v2.11, Class B): every shot's faces
    are enumerated on the RAW backing asset and judged on
    geometry derived from the transform chain — never on
    the composited still (the stills are only cross-checked
    for unregistered faces, with the F-1 corroboration rule:
    an unmatched still face must appear in >= 2 of the
    shot's probe stills to refuse). `probe_stills` maps a
    shot id to up to 3 (path, frame) probes — first,
    key/last, mid when present; a bare (path, frame) pair
    is accepted as a one-probe list. Returns the face_check
    record section, carrying its derived `status` in the
    shared runner vocabulary. Raises fo.FaceDataError on
    malformed input rows (a named validation error)."""
    probe_stills = {
        sid: ([v] if isinstance(v, tuple) else list(v))[:3]
        for sid, v in (probe_stills or {}).items()}
    width = env.get("width") or 1920
    height = env.get("height") or 1080
    man_by_shot = {s["shot_id"]: s
                   for s in manifest_doc.get("shots", [])}
    face_check = {
        "tool": fo.TOOL_ID,
        "detector": "yunet-2023mar",
        "model_sha256": (sha256_bytes(fo.MODEL_PATH.read_bytes())
                         if fo.MODEL_PATH.is_file() else None),
        "basis": {
            "floor_frac": fo.FACE_FLOOR_FRAC,
            "glance_frac": fo.GLANCE_FLOOR_FRAC,
            "coverage_limit": fo.COVERAGE_LIMIT,
            "score_threshold": fo.SCORE_THRESHOLD,
            "review_band": [fo.REVIEW_BAND_MIN,
                            fo.SCORE_THRESHOLD],
            "marginal_review_max": fo.MARGINAL_REVIEW_MAX,
            "eye_disk_radius_frac": fo.EYE_DISK_RADIUS_FRAC,
            "mouth_disk_radius_frac":
                fo.MOUTH_DISK_RADIUS_FRAC,
            "transform_error_bound_px":
                fo.TRANSFORM_ERROR_BOUND_PX,
        },
        "shots": [],
        "shots_checked": 0,
        "subject_faces": 0,
        "adjudicated": [],
        "violations": [],
        "review_faces": [],
        "glance_faces": [],
        "cross_check_review": [],
        "status": "PASS",
    }
    for shot in shotlist["shots"]:
        sid = shot["shot_id"]
        mshot = man_by_shot.get(sid) or {}
        els = mshot.get("elements", [])
        el_by_id = {el.get("id"): el for el in els}
        shot_asset = (shot.get("asset") or {}).get("file")
        # --- carriers + chains
        carriers, chains_by_elid, missing = [], {}, []
        for el in els:
            kind = el.get("kind")
            if kind not in CARRIER_KINDS:
                continue
            if kind == "backdrop":
                file = el.get("file") or (
                    el.get("asset") or {}).get("file")
            else:
                file = shot_asset
            path = Path(assets_dir) / file if file else None
            if path is None or not path.is_file():
                missing.append(file)
                continue
            from PIL import Image, ImageOps
            with Image.open(path) as im:
                iw, ih = ImageOps.exif_transpose(im).size
            if kind == "doc":
                chain = fo.doc_chain(iw, ih, el, width, height)
            elif kind == "backdrop":
                chain = fo.backdrop_chain(iw, ih, width, height)
            else:
                # Round 6 (re-attack A, N4): a MAP carrier
                # renders centre-crop — MapLayer applies
                # no objectPosition — so its chain is built
                # with NO focal, whatever a manifest claims;
                # focal is a photo concept (PhotoBg honours
                # it) and the gate judges only what renders.
                chain = fo.photo_chain(
                    iw, ih,
                    el.get("focal") if kind != "map" else None,
                    el.get("camera"),
                    width, height)
            chains_by_elid[el.get("id")] = chain
            carriers.append({"asset": str(path), "chain": chain,
                             "kind": kind, "bbox": el.get("bbox"),
                             "frames": el.get("frames") or {}})
        if missing:
            face_check["shots"].append({
                "shot_id": sid, "state": "INCOMPLETE",
                "faces": [], "violations": [],
                "adjudicated": [], "review_band": [],
                "glance": [], "cross_check_review": [],
                "incomplete_reasons": [
                    {"reason": "no_raw_backing",
                     "asset": missing[0]}]})
            continue
        if not carriers:
            if shot_asset:
                face_check["shots"].append({
                    "shot_id": sid, "state": "INCOMPLETE",
                    "faces": [], "violations": [],
                    "adjudicated": [], "review_band": [],
                    "glance": [], "cross_check_review": [],
                    "incomplete_reasons": [
                        {"reason": "asset_without_carrier",
                         "asset": shot_asset}]})
            else:
                face_check["shots"].append({
                    "shot_id": sid, "state": "NO_CARRIER",
                    "faces": [], "violations": [],
                    "adjudicated": [], "review_band": [],
                    "glance": [], "cross_check_review": [],
                    "incomplete_reasons": []})
            continue
        # --- occluders: the Batch 5 registration graph when
        # present, unioned with the element records (same
        # kind->role mapping), deduped by element id. A
        # carrier element never occludes itself.
        carrier_elids = {el.get("id") for el in els
                         if el.get("kind") in CARRIER_KINDS}
        occ_by_id = {}

        def add_occ(oid, bbox, frames, space, chain):
            if oid in carrier_elids:
                return
            occ_by_id[oid or f"occ-{len(occ_by_id)}"] = {
                "id": oid, "bbox": bbox, "frames": frames,
                "space": space, "chain": chain}

        doc_chain = next((c["chain"] for c in carriers
                          if c["kind"] == "doc"), None)
        for rec in mshot.get("registration") or []:
            if rec.get("role") in NON_OCCLUDER_ROLES:
                continue
            if not rec.get("bbox"):
                continue
            chain = None
            if rec.get("space") == "doc-camera":
                via = el_by_id.get(rec.get("via")) or {}
                chain = chains_by_elid.get(via.get("id")) \
                    or doc_chain
            add_occ(rec.get("id"), rec.get("bbox"),
                    rec.get("frames") or {},
                    rec.get("space", "frame"), chain)
        for el in els:
            kind = el.get("kind")
            if kind not in NON_OCCLUDER_KINDS \
                    and el.get("bbox"):
                space = "frame"
                chain = None
                if kind == "band":
                    space = "doc-camera"
                    chain = doc_chain
                add_occ(el.get("id"), el.get("bbox"),
                        el.get("frames") or {}, space, chain)
        frames_total = max(
            [int((c["frames"].get("to") or 0)) + 1
             for c in carriers]
            + [int(round((shot.get("duration_s") or 0) * fps))])
        manual = [{"carrier": 0, "face": r["face"], "row": r}
                  for r in adjudication_rows
                  if r.get("kind") == "manual_face"
                  and r.get("shot_id") == sid
                  and isinstance(r.get("face"), (list, tuple))
                  and len(r["face"]) == 4]
        # Require-face (E21 round 2): portrait/quote/name
        # shots fail closed when no protected face
        # registers — a QuoteCard or PhotoCard whose pool
        # record carries a face (the named-person backing).
        # Backdrop quotes (no asset), place cards and
        # quote-over-object backings (pool face_none, e.g.
        # the gold vault under Nixon's gold-window quote)
        # do not require: there is no face to register.
        _pool_asset = ((pool_doc or {}).get("assets") or {}
                       ).get(shot.get("asset_id") or "", {})
        _require_face = bool(
            episode is not None
            and episode >= fo.FACE_OCCLUSION_BLOCKING_FROM_EPISODE
            and shot_asset
            and shot.get("template") in ("QuoteCard",
                                         "PhotoCard")
            and _pool_asset.get("face"))
        # Depiction exemption only matte/diagram (tenth
        # audit): a shot with a photo asset is photo-backed
        # however its rows claim; diagram props on a
        # matte host are diagram; else matte.
        _backing = ("photo" if shot_asset else
                    "diagram" if (shot.get("props") or {})
                    .get("diagram") else "matte")
        spec = {"shot_id": sid, "frames": frames_total,
                "backing": _backing,
                "require_face": _require_face,
                "duration_s": shot.get("duration_s") or 0,
                "fps": fps,
                "env": {"width": width, "height": height},
                "carriers": carriers,
                "occluders": list(occ_by_id.values()),
                "manual_faces": manual,
                "adjudications": adjudication_rows,
                "probe_stills": probe_stills.get(sid) or []}
        try:
            out = fo.check_shot(spec)
        except fo.FaceCheckUnavailable as exc:
            out = {"shot_id": sid, "state": "INCOMPLETE",
                   "faces": [], "violations": [],
                   "adjudicated": [], "review_band": [],
                   "glance": [], "cross_check_review": [],
                   "incomplete_reasons": [
                       {"reason": "detector_unavailable",
                        "detail": str(exc)}]}
        face_check["shots"].append(out)
        face_check["shots_checked"] += 1
        face_check["subject_faces"] += sum(
            1 for f in out["faces"] if f.get("protected"))
        face_check["violations"].extend(out["violations"])
        face_check["adjudicated"].extend(out["adjudicated"])
        for f in out["faces"]:
            if f.get("review"):
                face_check["review_faces"].append(
                    {"shot_id": sid, "kind": "marginal",
                     "face": f["raw"]})
        for rb in out["review_band"]:
            face_check["review_faces"].append(
                {"shot_id": sid, "kind": "review_band",
                 "face": rb["raw"]})
        face_check["glance_faces"].extend(out["glance"])
        face_check["cross_check_review"].extend(
            out.get("cross_check_review") or [])
    if face_check["violations"]:
        face_check["status"] = "FAIL"
    elif any(s["state"] == "INCOMPLETE"
             for s in face_check["shots"]):
        face_check["status"] = "INCOMPLETE"
    # Canonical finding count (E21 round 2): THE one
    # number defects/triage/reporting consume — derived
    # here, at the producer, never hand-counted from the
    # findings list downstream (95 vs 98 divergence).
    face_check["finding_count"] = len(
        _face_advisory_findings(face_check))
    return face_check


def face_stage_disposition(faces):
    """A6 disposition for one backing's enumerated faces
    (pure — the detector's output is the only input). The
    chart plate's candidate zone at this stage is the frame's
    safe area over a full-frame backing: if the UNION of the
    recorded face boxes covers essentially the whole image,
    no plate position exists that does not cover a face, and
    the shot's disposition is NO_LEGAL_PLACEMENT — recorded
    here, before layout, instead of rediscovered as a
    preflight throw (fix-design v2 A6). Returns None when a
    legal placement is not excluded by the union test."""
    if not faces:
        return None
    # Union coverage on a 200x200 grid (image-relative boxes).
    grid = 200
    covered = [[False] * grid for _ in range(grid)]
    n = 0
    for f in faces:
        x0 = max(0, int(f["x0"] * grid)); x1 = min(grid, int(f["x1"] * grid + 0.999))
        y0 = max(0, int(f["y0"] * grid)); y1 = min(grid, int(f["y1"] * grid + 0.999))
        for gy in range(y0, y1):
            row = covered[gy]
            for gx in range(x0, x1):
                if not row[gx]:
                    row[gx] = True
                    n += 1
    frac = n / (grid * grid)
    if frac >= 0.98:
        return {"verdict": "NO_LEGAL_PLACEMENT",
                "union_coverage": round(frac, 4),
                "attempts": [{"zone": "safe-area plate",
                              "result": "blocked — face union "
                                        "covers the image"}],
                "routes": ["another pool asset",
                           "a non-chart template for the shot",
                           "a registered episode-scoped exception"]}
    return None


def run_face_stage(shotlist, pool_doc, assets_dir):
    """A6 — the PRE-LAYOUT face stage (fix-design v2): face
    enumeration moves BEFORE layout. (It used to run inside
    still_preflight's face layer, after layout — v1's
    build-time consumption had no producer.) For every
    distinct backing asset the shotlist uses, enumerate faces
    on the RAW asset with the face layer's own enumerator and
    emit a record bound to the asset's sha256 + the detector
    identity: a provenance mismatch later means NO
    measurement, and a chart-over-photo shot with no record
    fails closed. Returns (records, dispositions) where
    records maps file name -> record and dispositions is a
    list of NO_LEGAL_PLACEMENT verdicts for chart shots.
    Raises fo.FaceCheckUnavailable when the detector cannot
    run — the stage is then INCOMPLETE, never a pass."""
    pool_by_file = {}
    for entry in (pool_doc.get("assets") or {}).values():
        if isinstance(entry, dict) and entry.get("file"):
            pool_by_file[entry["file"]] = entry
    files = []
    chart_files = set()
    for shot in shotlist.get("shots", []):
        f = (shot.get("asset") or {}).get("file")
        if f and f not in files:
            files.append(f)
        if f and shot.get("template") in (
                "MoneyFlow", "BarChart", "LineChart", "DualLineChart",
                "WaterfallChart", "SlopeChart", "AreaCompare",
                "ShareDonut", "TimeBreakdown", "UnitGrid",
                "TimelineChart", "AnimatedLineChart",
                "MoneyFlow2", "DualLineChart2", "TimelineChart2",
                "ShareDonut2", "UnitGrid2", "SlopeChart2",
                "TimeBreakdown2", "WaterfallChart2"):
            chart_files.add(f)
    records = {}
    dispositions = []
    for f in files:
        path = Path(assets_dir) / f
        if not path.is_file():
            raise fo.FaceCheckUnavailable(
                f"face stage: backing asset {f} is not in the "
                f"assets dir — no face record can be produced "
                f"(fix-design v2 A6: no record = refusal)")
        raw = path.read_bytes()
        enum = fo.enumerate_backing(str(path))
        # enumerate_backing returns image-pixel boxes via its
        # classification records; normalize through the image
        # size the detector read.
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            iw, ih = ImageOps.exif_transpose(im).size
        faces = []
        for d in enum.get("faces", []):
            faces.append({
                "x0": round(d["x"] / iw, 5), "y0": round(d["y"] / ih, 5),
                "x1": round((d["x"] + d["w"]) / iw, 5),
                "y1": round((d["y"] + d["h"]) / ih, 5),
                "score": round(float(d.get("score", 0)), 4),
            })
        rec = {
            "file": f,
            "asset_sha256": sha256_bytes(raw),
            "detector": fo.TOOL_ID,
            "model_sha256": (sha256_bytes(fo.MODEL_PATH.read_bytes())
                             if fo.MODEL_PATH.is_file() else None),
            "faces": faces,
            "review_band": len(enum.get("review_band", [])),
            "pool_face_record": (
                "face" if (pool_by_file.get(f) or {}).get("face")
                else "face_none" if (pool_by_file.get(f) or {}).get("face_none")
                else None),
        }
        records[f] = rec
        if f in chart_files:
            disp = face_stage_disposition(faces)
            if disp:
                disp = dict(disp, file=f)
                dispositions.append(disp)
    return records, dispositions


def _box_iou(a, b):
    """Intersection-over-union of two {x, y, w, h} boxes
    (the adapter's own copy of the face layer's matching
    measure, so adjudicated-face exclusion below uses
    the same geometry the face layer adjudicates by)."""
    ax0, ay0 = float(a["x"]), float(a["y"])
    ax1, ay1 = ax0 + float(a["w"]), ay0 + float(a["h"])
    bx0, by0 = float(b["x"]), float(b["y"])
    bx1, by1 = bx0 + float(b["w"]), by0 + float(b["h"])
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    union = (ax1 - ax0) * (ay1 - ay0) \
        + (bx1 - bx0) * (by1 - by0) - inter
    return inter / union if union > 0 else 0.0


def _adjudicated_kind(rows, shot_id, face):
    """The kind of the adjudication row that marks this
    DETECTOR face as not-the-subject (supplement S6):
    a depiction (a face inside a depicted scene — a
    portrait in a painting, a face on a printed page)
    or a false_face (a face-like pattern the detector
    fired on), matched on shot + box IoU at the face
    layer's own adjudication threshold. Such faces are
    recorded by the zoom layer, never judged as the
    shot's subject. Returns None for a subject face.
    Expired rows are void (round-3 P6) and never mark a
    face."""
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if not fo.adjudication_row_live(row):
            continue
        if row.get("shot_id") != shot_id:
            continue
        kind = row.get("kind")
        if kind not in ("depiction", "false_face"):
            continue
        box = row.get("face")
        if not (isinstance(box, (list, tuple))
                and len(box) == 4):
            continue
        want = {"x": float(box[0]), "y": float(box[1]),
                "w": float(box[2]), "h": float(box[3])}
        if _box_iou(face, want) >= fo.ADJUDICATION_IOU:
            return kind
    return None


def run_zoom_layer(shotlist, manifest_doc, assets_dir,
                   adjudication_rows, env, fps,
                   recorded_faces=None,
                   recorded_boxes_by_file=None):
    """The zoom-framing layer (2026-12-04 root fix; gate
    repair 2026-12-04; tools/zoom_framing_check.py): for
    every carrier in scope, the camera's end target and
    the framing it lands in are judged against the faces
    enumerated on the RAW backing asset — prong (a) the
    end centre vs the eye band (and the face still
    substantially inside the frame horizontally),
    prong (b) the natural-framing band (no face fill at
    either state, no hidden body, no face-crop asset,
    and — prong (b4), third/fourth re-attacks — the face
    contained in the frame at both states: no part cut
    by a frame edge, never wholly off-screen, the eye
    point never off-frame, judged past the fill
    threshold for photo carriers).
    EVERY recorded subject face is judged (detector faces
    plus manual_face adjudication rows — a manual row may
    add scrutiny, never displace it); detector faces an
    adjudication row marks depiction / false_face are
    recorded, never judged (supplement S6) — UNLESS the
    marked face is the carrier's dominant judged face
    (round 4, seventh re-attack Z-F: an attestation may
    never erase the measured subject; such a face is
    judged and the row is recorded on its record as a
    contradicted claim). Scope:
    full-bleed photo/map carriers whose cover chain crops
    (moving cameras; a STATIC camera whose single framing
    crops is judged on that framing when a face engages —
    supplement S3), and DocPage carriers through their
    doc chain when a portrait on the page engages (S6).
    Faces are enumerated at the chain's own magnification
    (S5 — the face layer's tiled pass finds faces only
    visible at the on-screen scale). Out-of-scope
    carriers are recorded with their proven reason, never
    silently skipped; an in-scope photo/map carrier whose
    faces none engage, or on which the detector finds no
    face, is INCOMPLETE (fail closed — absence is never
    a pass) unless a no_face adjudication row attests the
    backing carries no face; a missing asset, an
    unusable recorded camera, or a detector that cannot
    run is likewise INCOMPLETE.

    Round-3 additions: adjudication rows are filtered to
    LIVE rows at entry (P6 — an expired row is void for
    every kind; a no_face attestation must additionally
    carry its receipt shape: decider, note, expiry);
    region-ness is decided by role + tolerance, never by
    a pixel-exact bbox (P1 — an element carrying the
    shot's camera record IS the backing carrier); a
    DocPage whose pool/face-stage record carries a
    portrait the doc enumeration does not find is
    INCOMPLETE, not OUT_OF_SCOPE (P6, the Z3 equivalent
    for the doc branch — `recorded_faces` maps asset
    file -> {"pool_face": bool, "stage_faces": int} as
    the face stage recorded them); and the aggregated
    PASS must satisfy zf.layer_pass_is_sound — PASS with
    zero engaged carriers over unproven scope skips is
    impossible here and at the record writer.
    """
    adjudication_rows = [
        r for r in (adjudication_rows or [])
        if fo.adjudication_row_live(r)]
    recorded_faces = recorded_faces or {}
    width = env.get("width") or 1920
    height = env.get("height") or 1080
    man_by_shot = {s["shot_id"]: s
                   for s in manifest_doc.get("shots", [])}
    layer = {"tool": "zoom_framing_check",
             "basis": {"tol_dy": zf.TOL_DY,
                       "end_face_max_frac": zf.END_FACE_MAX_FRAC,
                       "start_face_max_frac":
                           zf.END_FACE_MAX_FRAC,
                       "end_face_x_min_visible_frac":
                           zf.END_FACE_X_MIN_VISIBLE_FRAC,
                       "asset_face_max_share":
                           zf.ASSET_FACE_MAX_SHARE,
                       "engage_frac": zf.ENGAGE_FRAC,
                       "face_containment_tol_px":
                           zf.CONTAINMENT_TOL_PX,
                       "face_containment_min_frac":
                           zf.CONTAINMENT_MIN_FRAC,
                       "material_frac": zf.MATERIAL_FRAC,
                       "containment_scope":
                           "the face stage's recorded faces "
                           "for the asset plus the camera's "
                           "target (round 9)",
                       "eye_target_scope":
                           "the carrier's target face only "
                           "(round 9)",
                       "end_state": "last rendered frame"},
             "shots": [], "shots_engaged": 0,
             "violations": [], "status": "PASS"}
    enum_cache = {}

    def enumerate(path, magnification):
        key = (str(path), round(float(magnification), 4))
        if key not in enum_cache:
            enum_cache[key] = fo.enumerate_backing(
                str(path), max_magnification=magnification)
        return enum_cache[key]

    def assess_and_record(rec, iw, ih, detector_faces,
                          focal, camera, duration_s,
                          chain=None, recorded_boxes=None):
        """Split the detector faces into judged subjects
        and adjudicated non-subjects (S6), judge every
        subject (detector + manual rows, Z2), record
        every face on the carrier's record, aggregate
        violations into the layer. Returns the assessor
        output for the judged faces."""
        sid = rec["shot_id"]
        # Round 4 (seventh re-attack, Z-F): an
        # attestation may never erase the shot's
        # measured SUBJECT. A depiction / false_face row
        # excludes its face only when that face is not
        # the dominant judged face of the carrier — the
        # framing's subject (the only detector face, or
        # the largest at the end state) is judged
        # whatever the rows claim, and the claim is
        # recorded on its record as contradicted. A
        # secondary face beside a judged subject (the
        # S6X printed face) and a face that never
        # engages keep the exclusion path.
        #
        # ROUND 6 SUPERSESSION (re-attacks A/B on
        # ad282c6, 2026-12-05): dominance was the wrong
        # test. Report B's E14_01 run excluded the
        # detector's actual Cleveland face — judged
        # (end fill 1.11 on the recorded box), carrying
        # five violations unrowed — because a LARGER
        # spurious box outranked it; report A's N1/N1b
        # excluded faces BELOW the fill line (0.10-0.25)
        # whose containment the widened reach judges —
        # cut by the frame, FAILing unrowed — and the
        # empty faces list then read as NO_FACE, which a
        # receipt-shaped no_face row turned into a
        # proven OUT_OF_SCOPE and a clean seal. The test
        # is now ENGAGEMENT, in two tiers: a face the
        # fill prongs judge at either state (fill >=
        # ENGAGE_FRAC) is judged whatever the rows
        # claim, dominant or not; and a face below that
        # line is excluded only when its own provisional
        # assessment is CLEAN — the moment containment
        # (the reach's own judgement of that face)
        # records a violation, the geometry does not
        # confirm the attested absence and the face is
        # judged with the claim recorded as contradicted.
        # What the exclusion still covers is exactly a
        # face's own exemption: an unjudged face no
        # prong reaches (the S6X contained print, the
        # P13 tiny print). Round 8 precision (re-attack
        # 3, V1/V3/V5, verified by execution): the rows
        # change no GEOMETRY verdict — no engaged face
        # rides them, and a clean sub-engagement face
        # has no violation to hide — but they DO settle
        # the shot's scope: without a row the same face
        # leaves the shot INCOMPLETE (no dominant face
        # judged); with one it is OUT_OF_SCOPE. That
        # conversion is the designed exemption, recorded
        # in DECISIONS with its executed evidence.
        provisionals = [zf.assess_face(
            iw, ih, f, focal, camera, width, height,
            duration_s, chain=chain)
            for f in detector_faces]
        judged = []
        for f, prov in zip(detector_faces, provisionals):
            kind = _adjudicated_kind(adjudication_rows,
                                     sid, f)
            if kind is not None and not prov["judged"] \
                    and not prov["violations"]:
                rec["faces"].append({
                    "box": [f["x"], f["y"], f["w"],
                            f["h"]],
                    "source": f.get("source"),
                    "excluded": kind,
                    "dy": None, "end_h_frac": None,
                    "start_h_frac": None,
                    "asset_share": None, "start_shows": [],
                    "overflow_start_px": None,
                    "overflow_end_px": None,
                    "violations": []})
            elif kind is not None:
                claimed = dict(f)
                claimed["_adjudication_claim"] = kind
                judged.append(claimed)
            else:
                judged.append(dict(f))
        faces = judged + manual_by_shot.get(sid, [])
        out = zf.assess_shot(iw, ih, faces, focal, camera,
                             width, height, duration_s,
                             chain=chain,
                             recorded_boxes=recorded_boxes)
        # Round-3 P13: a PASS whose judged faces are ALL
        # manual_face rows rests on hand-written boxes
        # alone — a manual row may add scrutiny, never be
        # the sole basis of a pass. Detector corroboration
        # (at least one judged detector face) or a second
        # recorded source is required; without one the
        # carrier is INCOMPLETE.
        if out["state"] == "PASS" and not judged \
                and manual_by_shot.get(sid):
            out["state"] = "SOLE_MANUAL"
        out["detector_judged"] = bool(judged)
        for a_ in out["assessments"]:
            f_ = a_["face"]
            face_rec = {
                "box": [f_["x"], f_["y"], f_["w"],
                        f_["h"]],
                "source": a_["source"],
                "dy": a_["dy"],
                "end_h_frac": a_["end_h_frac"],
                "start_h_frac": a_["start_h_frac"],
                "asset_share": a_["asset_share"],
                "start_shows": a_["start_shows"],
                "overflow_start_px": a_["overflow_start_px"],
                "overflow_end_px": a_["overflow_end_px"],
                "violations": a_["violations"]}
            # Round 9: the calibration's own record —
            # which face was the camera's target, whether
            # the face is one of the shot's recorded
            # faces, the containment findings measured
            # but not bound, and the design verdict when
            # the target's geometry is unsatisfiable.
            face_rec["is_target"] = a_.get("is_target")
            face_rec["recorded"] = a_.get("recorded")
            face_rec["incidental_findings"] = \
                a_.get("incidental_findings") or []
            if a_.get("eye_target_unreachable"):
                face_rec["eye_target_unreachable"] = True
                face_rec["reachable_dy"] = \
                    a_.get("reachable_dy")
            if f_.get("_adjudication_claim"):
                # Z-F: the row claimed this measured
                # face away; the claim is on the record,
                # the face was judged anyway.
                face_rec["adjudication_claim"] = \
                    f_["_adjudication_claim"]
            rec["faces"].append(face_rec)
            for rule in a_["violations"]:
                layer["violations"].append(
                    {"shot_id": sid, "rule": rule,
                     "dy": a_["dy"],
                     "end_h_frac": a_["end_h_frac"],
                     "asset_share": a_["asset_share"],
                     "overflow_start_px":
                         a_["overflow_start_px"],
                     "overflow_end_px":
                         a_["overflow_end_px"]})
        return out

    manual_by_shot = {}
    for r in adjudication_rows:
        if r.get("kind") == "manual_face" \
                and isinstance(r.get("face"), (list, tuple)) \
                and len(r["face"]) == 4:
            manual_by_shot.setdefault(
                r.get("shot_id"), []).append(
                    {"x": float(r["face"][0]),
                     "y": float(r["face"][1]),
                     "w": float(r["face"][2]),
                     "h": float(r["face"][3]),
                     "landmarks": None, "source": "manual"})

    for shot in shotlist["shots"]:
        sid = shot["shot_id"]
        mshot = man_by_shot.get(sid) or {}
        shot_asset = (shot.get("asset") or {}).get("file")
        duration_s = shot.get("duration_s") or 0
        no_face_attested = any(
            fo.no_face_attestation_stands(r, sid)
            for r in adjudication_rows)
        for el in mshot.get("elements", []):
            kind = el.get("kind")
            if kind == "doc":
                # Supplement S6: a DocPage carrier — the
                # page is the subject, a portrait printed
                # on it is judged through the doc chain
                # when it engages; a page with no engaged
                # portrait is out of scope (documents are
                # not expected to carry faces, so detector
                # silence here is normal, not a Z3 case).
                rec = {"shot_id": sid, "state": None,
                       "asset": shot_asset, "faces": [],
                       "scope_reason": None,
                       "scope_proven": False}
                path = Path(assets_dir) / shot_asset \
                    if shot_asset else None
                if path is None or not path.is_file():
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = "no_raw_backing"
                    layer["shots"].append(rec)
                    continue
                from PIL import Image, ImageOps
                with Image.open(path) as im:
                    iw, ih = ImageOps.exif_transpose(im).size
                try:
                    chain = fo.doc_chain(iw, ih, el, width,
                                         height)
                    enum = enumerate(path,
                                     chain.max_scale())
                    out = assess_and_record(
                        rec, iw, ih,
                        enum.get("faces", []), None, None,
                        duration_s, chain=chain)
                except fo.FaceCheckUnavailable as exc:
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = \
                        f"detector unavailable: {exc}"
                    layer["shots"].append(rec)
                    continue
                except (fo.FaceDataError, ValueError,
                        ZeroDivisionError) as exc:
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = "recorded doc " \
                        f"camera unusable: {exc}"
                    layer["shots"].append(rec)
                    continue
                if out["state"] in ("PASS", "FAIL"):
                    rec["state"] = out["state"]
                elif out["state"] == "SOLE_MANUAL":
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = \
                        "the only judged faces are " \
                        "manual_face rows — a hand-written " \
                        "box may never be the sole basis " \
                        "of a pass (round-3 P13)"
                elif out["state"] == "NO_FACE":
                    # Round-3 P6 (the Z3 equivalent for
                    # the doc branch): a portrait RECORDED
                    # for this asset — in the pool's own
                    # face record or the face stage's
                    # pre-layout enumeration — that the
                    # doc enumeration does not find is a
                    # contradiction between two records,
                    # not an absence: INCOMPLETE, never a
                    # silent OUT_OF_SCOPE.
                    _recorded = recorded_faces.get(
                        shot_asset) or {}
                    if _recorded.get("pool_face") \
                            or (_recorded.get(
                                "stage_faces") or 0) > 0:
                        rec["state"] = "INCOMPLETE"
                        rec["scope_reason"] = \
                            "a portrait is recorded for " \
                            "this document asset (pool " \
                            "face record / face-stage " \
                            "enumeration) but the doc " \
                            "enumeration finds none — " \
                            "the records contradict, the " \
                            "page cannot be certified " \
                            "(round-3 P6)"
                    else:
                        rec["state"] = "OUT_OF_SCOPE"
                        rec["scope_proven"] = True
                        rec["scope_reason"] = "document page " \
                            "carries no recorded portrait"
                else:
                    rec["state"] = "OUT_OF_SCOPE"
                    rec["scope_proven"] = True
                    rec["scope_reason"] = "no engaged " \
                        "portrait on the document page"
                if rec["state"] in ("PASS", "FAIL"):
                    layer["shots_engaged"] += 1
                layer["shots"].append(rec)
                continue
            if kind not in ("photo", "map"):
                continue
            rec = {"shot_id": sid, "state": None,
                   "asset": shot_asset, "faces": [],
                   "scope_reason": None,
                   "scope_proven": False}
            # Gate repair Z1 + round-3 P1: a bbox marks a
            # REGION carrier only when it is smaller than
            # the frame beyond tolerance AND the element
            # carries no camera record. Layout gives every
            # full-bleed element a full-frame bbox (the old
            # presence test swallowed all of E14's carriers
            # unjudged), and layout emits a camera record
            # ONLY on the shot's backing photo/map element
            # — so an element carrying one IS the carrier,
            # whatever its bbox claims; the pixel-exact Z1
            # comparison alone exited through a 1px bbox
            # rewrite (1919x1080 read as "region" on all 70
            # carriers, engaged = 0, layer PASS).
            if el.get("bbox") and not el.get("camera") \
                    and zf.is_region_carrier(
                        el.get("bbox"), width, height):
                rec["state"] = "OUT_OF_SCOPE"
                rec["scope_reason"] = "region carrier (bbox) — " \
                    "judged by the face layer's region derivation"
                layer["shots"].append(rec)
                continue
            camera = el.get("camera")
            path = Path(assets_dir) / shot_asset \
                if shot_asset else None
            if path is None or not path.is_file():
                # Scope by the chain needs the asset's real
                # dimensions; a carrier whose camera is
                # static is out of scope whatever its asset,
                # but a moving carrier with no backing to
                # measure cannot be certified.
                if not zf.camera_moves(camera):
                    rec["state"] = "OUT_OF_SCOPE"
                    rec["scope_proven"] = True
                    rec["scope_reason"] = "static camera"
                    layer["shots"].append(rec)
                    continue
                rec["state"] = "INCOMPLETE"
                rec["scope_reason"] = "no_raw_backing"
                layer["shots"].append(rec)
                continue
            from PIL import Image, ImageOps
            with Image.open(path) as im:
                iw, ih = ImageOps.exif_transpose(im).size
            # Round 6 (re-attack A, N4): the map renderer
            # (MapLayer) applies NO focal — objectFit cover
            # at the default centre position — while layout
            # emitted props.focal onto the map element and
            # this gate judged that unrendered framing (a
            # focal y 0.0 PASSed here while the rendered
            # centre crop put the face fully off-screen).
            # Focal is a photo concept: PhotoBg honours it,
            # the validator's focal geometry already scopes
            # MapShot out (FOCAL_TEMPLATES), and layout no
            # longer emits it on map elements. A stale or
            # foreign manifest still carrying one is judged
            # as rendered — centre crop, focal None.
            eff_focal = el.get("focal") if kind != "map" \
                else None
            try:
                chain = fo.photo_chain(iw, ih,
                                       eff_focal,
                                       camera, width, height)
                # Gate repair Z5: scope is a property of
                # the whole cover chain (a landscape asset
                # a zoom still crops is judged); only the
                # proven-inert class — the whole asset
                # height visible at every instant — stays
                # out.
                in_scope, scope_reason = zf.carrier_scope(
                    iw, ih, camera, width, height)
                # Supplement S3: a static camera whose
                # single framing still crops the asset
                # height is judged on that framing when a
                # recorded face engages.
                static_candidate = (
                    not in_scope
                    and scope_reason == "static camera"
                    and ih * chain.max_scale()
                    > height + 1e-9)
                if not in_scope and not static_candidate:
                    rec["state"] = "OUT_OF_SCOPE"
                    rec["scope_proven"] = True
                    rec["scope_reason"] = scope_reason
                    layer["shots"].append(rec)
                    continue
                # Supplement S5: enumerate at the chain's
                # own magnification, as the face layer
                # does — faces only the on-screen-tiles
                # pass can find are the zoom layer's
                # subjects too.
                enum = enumerate(path, chain.max_scale())
                out = assess_and_record(
                    rec, iw, ih, enum.get("faces", []),
                    eff_focal, camera, duration_s,
                    recorded_boxes=(
                        recorded_boxes_by_file or {}).get(
                        shot_asset))
            except fo.FaceCheckUnavailable as exc:
                rec["state"] = "INCOMPLETE"
                rec["scope_reason"] = f"detector unavailable: {exc}"
                layer["shots"].append(rec)
                continue
            except (fo.FaceDataError, ValueError,
                    ZeroDivisionError) as exc:
                # Supplement S9: a malformed recorded
                # camera (missing keys, a zero scale) is
                # a named INCOMPLETE, never a traceback.
                rec["state"] = "INCOMPLETE"
                rec["scope_reason"] = "recorded camera " \
                    f"unusable: {exc}"
                layer["shots"].append(rec)
                continue
            # Round-3 P9: a static camera whose chain
            # crops is IN scope — the crop is a framing
            # decision — so once the assessment has run
            # (moving carrier, or static_candidate) ONE
            # state mapping serves both: only a static
            # camera showing the whole asset (never
            # assessed, carrier_scope's proven-inert
            # reason) stays out of scope. Before this
            # round the static branch's fallthrough sent
            # a cropping static framing OUT_OF_SCOPE
            # whenever no face engaged — including when
            # its only face was depiction-excluded (the
            # sixth report's E14_21-shaped escape).
            if out["state"] in ("PASS", "FAIL"):
                rec["state"] = out["state"]
            elif out["state"] == "SOLE_MANUAL":
                rec["state"] = "INCOMPLETE"
                rec["scope_reason"] = \
                    "the only judged faces are " \
                    "manual_face rows — a hand-written " \
                    "box may never be the sole basis " \
                    "of a pass (round-3 P13)"
            elif out["state"] == "NO_DOMINANT_FACE":
                # Gate repair Z3: faces are recorded on the
                # backing but none engaged — a face on
                # screen the gate did not judge is not a
                # pass. Round 9 corollary: the Z3 fear is a
                # MATERIAL face — a near-subject just under
                # the engagement line, or a face the focal
                # aims at. A carrier whose measured faces
                # are ALL immaterial (crowd and background
                # faces below MATERIAL_FRAC at both states,
                # none the focal's aim) carries no
                # zoom-framing claim: the framing neither
                # targets nor can lose a face, and the face
                # layer's plate rules still own those
                # faces. Proven out of scope on the
                # measured maximum, never on silence.
                if out.get("material_face_present"):
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = "faces recorded " \
                        "on the backing but none engaged " \
                        "— a face the gate did not judge " \
                        "(fail closed)"
                else:
                    _mx = 0.0
                    for _a in out["assessments"]:
                        _mx = max(
                            _mx,
                            _a["end_h_frac"] or 0.0,
                            _a["start_h_frac"] or 0.0)
                    rec["state"] = "OUT_OF_SCOPE"
                    rec["scope_proven"] = True
                    rec["scope_reason"] = (
                        "faces measured on the backing, "
                        "none material — the largest is "
                        f"{_mx:.3f} of the frame height "
                        "at either state and none is the "
                        "focal's aim; the framing neither "
                        "targets nor can lose a face "
                        "(round 9)")
            elif out["state"] == "NO_FACE":
                # Gate repair Z3: detector silence on an
                # in-scope carrier is not a pass either; a
                # recorded no_face adjudication is the only
                # standing attestation of absence.
                if no_face_attested:
                    rec["state"] = "OUT_OF_SCOPE"
                    rec["scope_proven"] = True
                    rec["scope_reason"] = "no face on the " \
                        "backing — attested by a no_face " \
                        "adjudication row"
                else:
                    rec["state"] = "INCOMPLETE"
                    rec["scope_reason"] = "detector found " \
                        "no face on an in-scope carrier — " \
                        "absence is not a pass (record a " \
                        "no_face adjudication if the backing " \
                        "carries none)"
            else:
                rec["state"] = out["state"]
            if rec["state"] in ("PASS", "FAIL"):
                layer["shots_engaged"] += 1
            layer["shots"].append(rec)
    states = [s["state"] for s in layer["shots"]]
    if "FAIL" in states:
        layer["status"] = "FAIL"
    elif "INCOMPLETE" in states:
        layer["status"] = "INCOMPLETE"
    if layer["status"] == "PASS":
        # Round-3 P1: PASS by emptiness is impossible —
        # a PASS with no engaged carrier stands only on
        # proven scope verdicts (zf.layer_pass_is_sound;
        # the record writer re-checks the same invariant).
        _sound, _why = zf.layer_pass_is_sound(layer)
        if not _sound:
            layer["status"] = "INCOMPLETE"
            layer["reason"] = _why
    return layer


def run_endcard_layer(shotlist, catalogue_path):
    """The EndCard layer (2026-12-04 root fix; gate repair
    2026-12-04; tools/endcard_check.py): every card in the
    shotlist — any template (gate repair E2) — is judged
    against docs/series-catalogue.json, a record the
    episode did not write. NEXT cards (EndCard template or
    a promise-marker carrier) are judged in full: (a) no
    field — kicker, title or subline (gate repair E1) —
    may name an already-published episode; (b) the title
    must equal the production queue head's card_title
    (the queue excluding the in-production episode);
    (b2) no field of any card may name a queued episode
    beyond the head; (c) no field may name the
    in-production episode's own topic (SELF_TEASE);
    (b4, round 7) the LAST card surface is a promise
    surface whatever its template — a bare title
    standing there must be the queue head, marker or
    no marker. (Round 8) A promise marker planted in
    the non-rendered band_none declaration is refused
    as DEAD_FIELD_PROMISE — the declaration is not a
    visual prop and the layout ignores it, so the
    loose scan no longer reads it as a surface (it was
    the decoy that hid rendered captions), and the
    marker standing there fails in its own right. The
    scan reads every rendered text surface — card
    fields, statement text, captions — whether or not
    the shot carries a card. The
    catalogue's SHA-256 is bound into the layer
    (catalogue_sha256) so the seal can verify the record
    read the canonical catalogue (gate repair E3). A card
    with no readable catalogue is INCOMPLETE (fail
    closed); an episode with no card records NO_CARD —
    except that a shotlist declaring its episode identity
    FAILs on an untitled EndCard shot (root-fix batch 2,
    item 5), and — round 4, fourth re-attack E-E — a
    shotlist declaring its episode identity with NO
    judged card at all is INCOMPLETE: no other machinery
    requires the closing card (validate_shotlist permits
    at most one EndCard, last, but never requires one),
    so this layer owns the obligation for declared
    episodes. The declared identity may be a string
    ('e15-bank-holiday') or an integer episode number —
    both declare a real episode."""
    cards, untitled = ec.find_cards(shotlist)
    layer = {"tool": "endcard_check", "state": None,
             "status": "PASS", "cards": [],
             "untitled_endcards": untitled,
             "catalogue": str(catalogue_path),
             "catalogue_sha256": None}
    cat_bytes = None
    if Path(catalogue_path).is_file():
        cat_bytes = Path(catalogue_path).read_bytes()
        layer["catalogue_sha256"] = sha256_bytes(cat_bytes)
        layer["catalogue_endcard_sha256"] = \
            __import__("endcard_catalogue").endcard_catalogue_sha256(cat_bytes)
    # Root-fix batch 2, item 5: a REAL episode packet — one
    # whose shotlist declares its episode identity, the same
    # scoping the E13+ BarChart ban uses — may not ship an
    # EndCard shot with an empty title: an untitled card is
    # an unjudged promise, and NO_CARD would let it sail
    # through the one gate that exists to judge it. Lab and
    # fixture shotlists (no episode field) keep NO_CARD.
    _ep = shotlist.get("episode")
    _declared = (isinstance(_ep, str) and bool(_ep.strip())) \
        or (isinstance(_ep, int)
            and not isinstance(_ep, bool) and _ep > 0)
    if untitled and _declared:
        layer["state"] = "FAIL"
        layer["status"] = "FAIL"
        layer["reason"] = (
            f"{untitled} EndCard shot(s) carry no title in a "
            f"shotlist declaring episode "
            f"{shotlist['episode']!r} — a real episode's "
            f"closing card must carry the title this layer "
            f"judges (root-fix batch 2, item 5)")
        return layer
    # Round 6 (re-attack A): the catalogue is loaded
    # BEFORE the no-card return so the weak comma-joined
    # tease scan (find_weak_next_cards — it needs the
    # catalogue's names) can add its cards to a shotlist
    # the strong scans found none in. A catalogue that
    # fails to load keeps today's verdicts exactly: no
    # cards at all still records NO_CARD below, and cards
    # with no readable catalogue still record INCOMPLETE.
    catalogue = None
    cat_error = None
    try:
        catalogue = ec.load_catalogue(catalogue_path)
    except ec.CatalogueError as exc:
        cat_error = exc
    if catalogue is not None:
        loose_shots = ec.loose_card_shot_ids(shotlist)
        for weak in ec.find_weak_next_cards(shotlist,
                                            catalogue):
            if weak["shot_id"] not in loose_shots:
                cards.append(weak)
        # Round 8 (re-attack 3, N-c): promises planted in
        # the non-rendered band_none declaration are
        # refused in their own right — the field is a
        # declaration the layout ignores (contracts.json),
        # so a marker standing there is a decoy, never a
        # surface. They are judged as their own cards and
        # forced to FAIL below, whatever the prongs make
        # of the promised title.
        cards.extend(ec.find_dead_field_promises(shotlist))
    if not cards:
        layer["state"] = "NO_CARD"
        if _declared:
            # Round 4, E-E: a declared episode with no
            # judged card has no closing promise for this
            # gate to certify — INCOMPLETE, never a pass.
            layer["status"] = "INCOMPLETE"
            layer["reason"] = (
                f"shotlist declaring episode {_ep!r} "
                f"carries no judged closing card — the "
                f"series format's EndCard promise is this "
                f"layer's obligation (no other machinery "
                f"requires the card), and an episode "
                f"without one cannot be certified "
                f"(fourth re-attack, E-E)")
        return layer
    if catalogue is None:
        layer["state"] = "INCOMPLETE"
        layer["status"] = "INCOMPLETE"
        layer["reason"] = str(cat_error)
        return layer
    for card in cards:
        out = ec.assess_card(card, catalogue)
        if card.get("dead_field"):
            # Round 8: the promise stands in a field that
            # never renders — refused by name, whatever
            # the prongs made of its title.
            if "DEAD_FIELD_PROMISE" not in out["violations"]:
                out["violations"].append(
                    "DEAD_FIELD_PROMISE")
            out["state"] = "FAIL"
            out["reason"] = (
                "a promise marker stands in props."
                + str(card["dead_field"]) + ", a "
                "declaration the layout ignores "
                "(src/contracts.json: 'a declaration, "
                "not a visual prop') — a promise no "
                "viewer can see is refused, not judged "
                "(gate fix round 8, re-attack 3, N-c)")
        layer["cards"].append(
            {"shot_id": card["shot_id"],
             "template": card["template"],
             "is_next": card["is_next"],
             "is_closing": card.get("is_closing", False),
             "dead_field": card.get("dead_field"),
             "kicker": card["kicker"],
             "title": card["title"],
             "subline": card["subline"],
             "state": out["state"],
             "violations": out["violations"],
             "matched_published": out["matched_published"],
             "matched_field": out["matched_field"],
             "matched_queue": out.get("matched_queue"),
             "expected_title": out["expected_title"],
             "reason": out["reason"]})
    states = [c["state"] for c in layer["cards"]]
    layer["state"] = "FAIL" if "FAIL" in states else \
        "INCOMPLETE" if "INCOMPLETE" in states else "PASS"
    layer["status"] = layer["state"]
    return layer


def main() -> int:
    """Wrapper (WS2): whatever _main_run returns — or however
    it dies — the run's yield-ledger record is appended first.
    A crash is recorded as a FAIL with crashed=true rather
    than vanishing like the pre-WS2 failures did."""
    holder = {}
    try:
        rc = _main_run(holder)
    except BaseException:
        rec = holder.get("recorder")
        if rec is not None:
            rec.finish(1, crashed=True)
        raise
    finally:
        # The pack reader lock (CR8 review) is held for
        # the whole run once taken; releasing it here
        # covers every return path in _main_run.
        bsp.release_pack_reader_lock(
            holder.get("pack_reader_fd"))
    rec = holder.get("recorder")
    if rec is not None and not rec.finish(rc) and rc == 0:
        print("preflight: refusing PASS — no yield-ledger "
              "run record was written (ledger "
              "incompleteness must surface, H)",
              file=sys.stderr)
        return 1
    return rc


def _main_run(holder) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist")
    ap.add_argument("--pool")
    ap.add_argument("--cues")
    ap.add_argument("--assets-dir")
    ap.add_argument("--stills-dir")
    ap.add_argument("--asr-words", default=None)
    ap.add_argument("--alignment", default=None,
                    help="the sealed narration-alignment.json; "
                         "the consumed ASR stream is bound to "
                         "its asr_sha256 before any layer runs "
                         "(v2.12 item 9): without it the "
                         "preflight is INCOMPLETE, and a stream "
                         "that does not chain to the sealed "
                         "master FAILs")
    ap.add_argument("--asr-log", default=None,
                    help="the corrected-ASR derivation log "
                         "(default: the '<asr-words stem>"
                         "-log.json' sibling of --asr-words); "
                         "required when the consumed stream is "
                         "a corrected derivative rather than "
                         "the sealed master itself (v2.12 "
                         "item 9)")
    ap.add_argument("--narration", default=None,
                    help="the locked narration text file; when "
                         "given, the validator binds every cue "
                         "to it (v2.9, item 4/20 wiring) and "
                         "its hash is bound into the record")
    ap.add_argument("--adjudications", default=None,
                    help="voice-stage adjudication record (JSON) for "
                         "the word-sync layer's spelling variants; "
                         "its SHA-256 is bound into the record")
    ap.add_argument("--series-catalogue", default=None,
                    help="series catalogue for the EndCard layer "
                         "(default: docs/series-catalogue.json "
                         "at the repo root)")
    ap.add_argument("--claims", default=None,
                    help="the episode's claim ledger "
                         "(claim-ledger.csv) for the validator's "
                         "claims-value binding (root-fix batch 2, "
                         "item 1); default: the claim-ledger.csv "
                         "beside the shotlist, when one exists")
    ap.add_argument("--claim-designations", default=None,
                    help="a designations sidecar (JSON "
                         "{claim_id: [written forms]}) for a "
                         "claim ledger that predates the "
                         "claim_value column — the validator "
                         "builds the designated value sets "
                         "from it, each form machine-checked "
                         "against its row's own standing "
                         "claim text (designated-mode value "
                         "sets; the E15 bridge); default: the "
                         "claim-designations.json beside the "
                         "shotlist, when one exists. Its "
                         "SHA-256 is bound into the record")
    ap.add_argument("--banned", default=None,
                    help="the episode's banned-claims file "
                         "(banned-claims.json) for the "
                         "validator's banned-claims scan "
                         "(root-fix batch 2, item 2); default: "
                         "the banned-claims.json beside the "
                         "shotlist, when one exists")
    ap.add_argument("--film", default=None,
                    help="final film file (post-render reseal): "
                         "forwarded to the stills pack so "
                         "inputs.film_sha256 binds its bytes")
    ap.add_argument("--audio-file", action="append",
                    default=None,
                    help="an audio asset (file or directory) "
                         "for the audio-denylist layer "
                         "(root-fix batch 2, item 6); "
                         "repeatable. The packet directory's "
                         "audio files are always scanned; "
                         "these add assets held elsewhere "
                         "(music bank, narration takes)")
    ap.add_argument("--tts-journal", default=None,
                    help="the episode's TTS journal "
                         "(tts-journal.jsonl) — the voice "
                         "stage's machine record whose "
                         "ACCEPTED take's OK hash is the "
                         "sealed narration master's identity "
                         "for the word-sync layer's acoustic-"
                         "onset binding (lib-2.16, master "
                         "locator fix); default: the "
                         "tts-journal.jsonl beside the "
                         "shotlist, when one exists")
    ap.add_argument("--face-adjudications", default=None,
                    help="episode face-adjudication record (JSON "
                         "rows) for the face-overlap layer's "
                         "depiction path (v2.10, item B); its "
                         "SHA-256 is bound into the record")
    ap.add_argument("--limits", default=str(DEFAULT_LIMITS))
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--out")
    ap.add_argument("--work-dir", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--data", default=None,
                    help="the project data.json the render "
                         "will consume; when given, its "
                         "SHA-256 is bound into the record "
                         "(data_sha256) and the render gate "
                         "refuses a project whose data.json "
                         "differs (v2.11 Batch 15, §H F1)")
    ap.add_argument("--verify-record", default=None)
    ap.add_argument("--source", choices=("production", "replay"),
                    required=False, default=None,
                    help="the run's source for the yield-ledger "
                         "run record (WS2): production runs are "
                         "the ledger's evidence; replay runs are "
                         "recorded separately and never counted "
                         "as exposures")
    ap.add_argument("--run-log", default=None,
                    help="append-only yield-ledger run log "
                         "(JSONL) for this run's record (WS2); "
                         "default: " + RUN_LOG_NAME + " beside "
                         "--out")
    a = ap.parse_args()

    if a.verify_record:
        record = json.loads(Path(a.verify_record).read_text())
        if verify_record(record):
            print(f"record self-hash OK: {a.verify_record} "
                  f"({record['record_sha256'][:12]}…)")
            return 0
        print(f"PREFLIGHT RECORD FAIL: {a.verify_record} carries "
              f"no valid record_sha256 self-hash — the record's "
              f"contents do not match its seal")
        return 1

    # --source labels a RUN for the yield ledger; a
    # --verify-record call above is not a run and needs
    # no source. An actual run without one refuses:
    # unlabelled evidence must never enter the ledger.
    if a.source is None:
        ap.error("missing required arguments: --source "
                 "(production|replay; required for a "
                 "preflight run, not for --verify-record)")
    missing = [n for n in ("shotlist", "pool", "cues", "assets_dir",
                           "stills_dir", "out")
               if getattr(a, n) is None]
    if missing:
        ap.error("missing required arguments: "
                 + ", ".join("--" + m.replace("_", "-")
                             for m in missing))

    # WS2: from here on, EVERY exit path is a recorded run —
    # the wrapper appends the record with the exit code this
    # body returns (see RunRecorder).
    recorder = RunRecorder(
        Path(a.run_log) if a.run_log
        else Path(a.out).parent / RUN_LOG_NAME,
        a.source, a)
    holder["recorder"] = recorder
    recorder.begin("input_gate")

    # Input type check (2026-12-05): the text/JSON inputs are
    # type-checked at the door, before any layer runs — a binary
    # handed to one of them is a cannot-run shape, PREFLIGHT
    # INCOMPLETE in the Class M1 vocabulary, never a deep
    # UnicodeDecodeError from inside a layer.
    for _flag, _path in (("narration", a.narration),
                         ("alignment", a.alignment),
                         ("asr-words", a.asr_words),
                         ("shotlist", a.shotlist),
                         ("pool", a.pool),
                         ("cues", a.cues),
                         ("data", a.data)):
        if _path is None:
            continue
        _err = input_type_error(_flag, _path)
        if _err is not None:
            recorder.check_verdict(
                "preflight.input_type", "INCOMPLETE")
            print(f"PREFLIGHT INCOMPLETE: {_err} — the run "
                  "cannot start on a wrong-type input")
            print("no preflight record written — the full render "
                  "must not start")
            return cr.EXIT_INCOMPLETE

    # v2.11 (Class M1, F-38/F-39): two cannot-run shapes are
    # named BEFORE any layer runs, in the runner's vocabulary
    # — a zero-shot packet gives every layer nothing to
    # measure, and without --narration the validator's
    # narration binding (and this record's narration hash)
    # cannot run at all. Both are PREFLIGHT INCOMPLETE,
    # exit 3, no record — never a PASS-shaped record over
    # empty input, and never a validator FAIL for a check
    # that was never the data's fault.
    if a.narration is None:
        recorder.check_verdict(
            "preflight.missing_narration", "INCOMPLETE")
        print("PREFLIGHT INCOMPLETE: --narration was not "
              "supplied, so the narration-binding check cannot "
              "run and no narration hash can be bound into "
              "the record (v2.11, Class M1, F-39)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    if a.alignment is None:
        recorder.check_verdict(
            "preflight.missing_alignment", "INCOMPLETE")
        print("PREFLIGHT INCOMPLETE: --alignment was not "
              "supplied, so the ASR stream the word-sync layer "
              "would audit cannot be bound to the sealed "
              "narration alignment — the layer would run on an "
              "unverified stream (v2.12 item 9)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    try:
        _early_shots = json.loads(
            Path(a.shotlist).read_bytes()).get("shots")
    except (OSError, ValueError):
        _early_shots = None  # the layers below fail closed
    if isinstance(_early_shots, list) and not _early_shots:
        recorder.check_verdict(
            "preflight.empty_shotlist", "INCOMPLETE")
        print("PREFLIGHT INCOMPLETE: the shotlist carries no "
              "shots — every layer would measure nothing "
              "(v2.11, Class M1, F-38)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE

    recorder.verdict("input_gate", "PASS")
    for _guard in ("preflight.missing_narration",
                   "preflight.missing_alignment",
                   "preflight.empty_shotlist"):
        recorder.check_verdict(_guard, "PASS")

    # --- ASR-stream binding (v2.12 item 9): the stream the
    # word-sync layer will audit is verified against the
    # sealed narration alignment BEFORE any layer consumes
    # it, and the SAME bytes are reused by the word-sync
    # layer below (one read: executed == stamped, INV-2).
    # A stream that does not chain to the sealed master
    # fails here — cheaply, before layout or geometry burn
    # any work on timings no seal covers. (When --asr-words
    # is absent the word-sync layer's own fail-closed check
    # below still fires; there is nothing to bind.)
    asr_raw = None
    asr_binding = None
    alignment_doc = None
    if a.asr_words:
        recorder.begin("asr_binding")
        asr_raw = Path(a.asr_words).read_bytes()
        try:
            alignment_doc = json.loads(
                Path(a.alignment).read_bytes())
        except (OSError, ValueError) as exc:
            print("PREFLIGHT FAIL at asr-binding: the sealed "
                  f"alignment cannot be read ({exc}) — no "
                  "binding can be verified (v2.12 item 9)")
            print("no preflight record written — the full "
                  "render must not start")
            return 1
        log_doc = None
        log_sha = None
        log_p = (Path(a.asr_log) if a.asr_log else
                 Path(a.asr_words).with_name(
                     Path(a.asr_words).stem + "-log.json"))
        if log_p.exists():
            try:
                log_raw = log_p.read_bytes()
                log_doc = json.loads(log_raw)
                log_sha = sha256_bytes(log_raw)
            except (OSError, ValueError):
                log_doc = {}  # an unreadable log binds nothing
        try:
            _mode, _master_sha, _deriv_sha = verify_asr_binding(
                asr_raw, alignment_doc, log_doc)
        except ValueError as exc:
            print(f"PREFLIGHT FAIL at asr-binding: {exc}")
            print("no preflight record written — the full "
                  "render must not start")
            return 1
        asr_binding = {
            "mode": _mode,
            "master_sha256": _master_sha,
            "derivative_sha256": _deriv_sha,
            "correction_log_sha256":
                log_sha if _mode == "derivative" else None,
        }
        print(f"preflight: asr-binding PASS ({_mode}: the "
              f"consumed stream chains to the sealed master "
              f"{_master_sha[:12]}…)")
        recorder.verdict("asr_binding", "PASS")

    shotlist_p = Path(a.shotlist)
    out_p = Path(a.out)
    work = Path(a.work_dir) if a.work_dir else out_p.parent / "preflight-work"
    work.mkdir(parents=True, exist_ok=True)

    def fail(layer, r):
        print(f"PREFLIGHT FAIL at {layer}:")
        print((r.stdout + r.stderr)[-2000:])
        print("no preflight record written — the full render "
              "must not start")
        return 1

    # Lean release contract (2026-12-06): the advisory
    # layers' real verdicts and findings accumulate here
    # and are stamped into the record at assembly; every
    # other layer keeps the stop-on-failure flow below.
    advisory_layers = {}
    validator_status = "PASS"
    validator_violations = []
    validator_findings = []
    validator_doc = None

    # --- face stage (fix-design v2 A6): face enumeration runs
    # BEFORE layout — the records the placement machinery and
    # the face gate consume are produced here, bound to each
    # asset's sha256 + the detector identity, and written to
    # face-records.json in the work dir. A detector that
    # cannot run makes the preflight INCOMPLETE (never a
    # pass); a NO_LEGAL_PLACEMENT disposition is a recorded
    # FAIL with its routes named — one of the three routes
    # must be recorded before the shot proceeds.
    try:
        _fs_shotlist = json.loads(shotlist_p.read_bytes())
        _fs_pool = json.loads(Path(a.pool).read_bytes())
    except (OSError, ValueError):
        _fs_shotlist, _fs_pool = None, None
    face_stage = None
    if _fs_shotlist is not None:
        recorder.begin("face_stage")
        try:
            _fs_records, _fs_dispositions = run_face_stage(
                _fs_shotlist, _fs_pool, a.assets_dir)
        except fo.FaceCheckUnavailable as exc:
            print(f"PREFLIGHT INCOMPLETE at face stage: {exc} "
                  f"— the detector cannot run, so no face "
                  f"record exists; a chart-over-photo shot "
                  f"with no record fails closed (fix-design "
                  f"v2 A6)")
            print("no preflight record written — the full "
                  "render must not start")
            return cr.EXIT_INCOMPLETE
        _fs_path = work / "face-records.json"
        _fs_raw = (json.dumps(
            {"records": _fs_records,
             "dispositions": _fs_dispositions},
            indent=1, sort_keys=True) + "\n").encode("utf-8")
        _fs_path.write_bytes(_fs_raw)
        face_stage = {
            "records_sha256": sha256_bytes(_fs_raw),
            "assets": sorted(_fs_records),
            "faces": {f: len(r["faces"])
                      for f, r in _fs_records.items()},
            "dispositions": _fs_dispositions,
        }
        if _fs_dispositions:
            print("PREFLIGHT FAIL at face stage: "
                  "NO_LEGAL_PLACEMENT recorded for:")
            for d in _fs_dispositions:
                print(f"  - {d['file']}: face union covers "
                      f"{d['union_coverage']:.2f} of the image "
                      f"— route to one of: "
                      f"{'; '.join(d['routes'])} "
                      f"(fix-design v2 A6)")
            print("no preflight record written — the full "
                  "render must not start")
            return 1
        print(f"preflight: face stage enumerated "
              f"{len(_fs_records)} backing asset(s) before "
              f"layout ({sum(len(r['faces']) for r in _fs_records.values())} "
              f"face(s) recorded)")
        recorder.verdict("face_stage", "PASS")

    _verdicts_p = work / "validator-verdicts.json"
    # Seventh verdict J: a stale verdict document from
    # an earlier run must never decide this one — it is
    # deleted before the validator runs, and the loaded
    # document's inputs_sha256 is checked below against
    # this run's actual inputs.
    try:
        _verdicts_p.unlink()
    except OSError:
        pass
    vcmd = [sys.executable, VALIDATOR, "--shotlist", shotlist_p,
            "--pool", a.pool, "--cues", a.cues,
            "--assets-dir", a.assets_dir,
            "--verdicts-out", str(_verdicts_p)]
    if a.narration:
        vcmd += ["--narration", a.narration]
    # Correction round 2: the validator's number/diagram/
    # chart sync gates cross-check against the sealed
    # alignment this preflight already requires.
    if a.alignment:
        vcmd += ["--alignment", a.alignment]
    # Root-fix batch 2, item 1: bind claim-carrying elements to
    # the episode's claim ledger. The packet carries the ledger
    # beside its shotlist; an explicit --claims wins. When the
    # packet has no ledger file the validator still fails
    # closed (INCOMPLETE) on any claim-bound element.
    _claims_p = a.claims or str(
        Path(shotlist_p).resolve().parent / "claim-ledger.csv")
    if Path(_claims_p).is_file():
        vcmd += ["--claims", _claims_p]
    # Designated-mode value sets: the designations sidecar
    # for a column-less ledger, same derivation — the
    # packet's claim-designations.json beside its shotlist,
    # an explicit --claim-designations wins.
    _desig_p = a.claim_designations or str(
        Path(shotlist_p).resolve().parent
        / "claim-designations.json")
    if Path(_desig_p).is_file():
        vcmd += ["--claim-designations", _desig_p]
    # Root-fix batch 2, item 2: the banned-claims scan, same
    # derivation — the packet's banned-claims.json beside its
    # shotlist, an explicit --banned wins.
    _banned_p = a.banned or str(
        Path(shotlist_p).resolve().parent / "banned-claims.json")
    if Path(_banned_p).is_file():
        vcmd += ["--banned", _banned_p]
    recorder.begin("validator")
    r = run(vcmd)
    # WS3: the structured verdict document is the record
    # of what the validator judged — merged into the run
    # record on every outcome. A missing/unparseable
    # document on a validator failure fails closed below;
    # on a PASS it still merges (or its absence reads
    # INCOMPLETE in check_not_run, never a silent pass).
    validator_doc = _load_validator_doc(_verdicts_p)
    if validator_doc is not None:
        _expected_inputs = sha256_bytes(
            Path(shotlist_p).read_bytes()
            + Path(a.pool).read_bytes()
            + Path(a.cues).read_bytes())
        if validator_doc.get("inputs_sha256") \
                != _expected_inputs:
            print("preflight: validator verdict document "
                  "does not bind this run's inputs — "
                  "stale document refused")
            validator_doc = None
    if validator_doc is not None:
        recorder.absorb_check_verdicts(
            validator_doc["verdicts"])
        validator_findings = list(validator_doc["findings"])
    if r.returncode != 0:
        # v2.11 (Class M1): a validator run that is INCOMPLETE
        # only (checks that could not run, no violations)
        # propagates as PREFLIGHT INCOMPLETE, exit 3 — the
        # data did not fail; the check did not run.
        if "VALIDATOR INCOMPLETE" in r.stdout \
                and "VALIDATOR FAIL" not in r.stdout:
            print("PREFLIGHT INCOMPLETE at validator:")
            print((r.stdout + r.stderr)[-2000:])
            print("no preflight record written — the full "
                  "render must not start")
            return cr.EXIT_INCOMPLETE
        # Lean release contract (2026-12-06) + WS3: a
        # validator FAIL whose findings are ALL
        # kind-eligible focal/face geometric judgements
        # is advisory — the real verdict and the
        # structured findings are recorded and the run
        # continues. Eligibility rides on the emitter-set
        # kind, never message text. Any other validator
        # FAIL (claim binding, licences, contracts, the
        # audit's own absence shapes, an unmapped finding,
        # a missing verdict document) stops the run.
        _vfindings = _validator_advisory_findings(
            validator_doc)
        if _vfindings is None:
            return fail("validator", r)
        validator_status = "FAIL"
        validator_violations = [f["text"]
                                for f in _vfindings]
        validator_findings = list(_vfindings)
        # Seventh verdict F: the seal record keeps FAIL
        # + advisory marking (the seal excuses it), but
        # the registry verdict preflight.validator is
        # emitted from BLOCKING findings only — advisory
        # findings carry their own focal_face ids. The
        # old FAIL made release refuse what seal/render
        # excuse, poisoning the E18 shadow agreement.
        recorder.verdict("validator", "PASS")
        advisory_layers["validator"] = {
            "findings": _vfindings}
        print("preflight: validator FAIL — ADVISORY under "
              "the lean release contract (2026-12-06); the "
              "findings are the focal/face audit's alone:")
        for _f in _vfindings:
            print(f"  - {_f['text']}")
        print("preflight: continuing — the advisory "
              "findings are recorded in the preflight "
              "record, not blocking")
    else:
        print("preflight: validator PASS")
        recorder.verdict("validator", "PASS")

    manifest_p = work / "manifest.json"
    recorder.begin("layout")
    r = run(["node", MANIFEST, shotlist_p, manifest_p])
    if r.returncode != 0:
        return fail("layout/manifest", r)
    print("preflight: layout PASS")
    recorder.verdict("layout", "PASS")

    # --- 540p layout pass (v2.10, lab F-CHART-2): layout
    # feasibility is resolution-dependent — label sizes floor
    # at 22px while the geometry scales — and the render
    # pipeline works at 540p for samples. The lab's S14
    # passed 1080p and threw at 540p, discovered by hand.
    # The manifest gate now runs at both resolutions and the
    # 540p manifest's hash is bound into the record.
    manifest540_p = work / "manifest-540p.json"
    recorder.begin("layout_540p")
    r = run(["node", MANIFEST, shotlist_p, manifest540_p,
             "960", "540"])
    if r.returncode != 0:
        return fail("layout/manifest-540p", r)
    print("preflight: layout PASS at 960x540 (v2.10, D3)")
    recorder.verdict("layout_540p", "PASS")

    recorder.begin("geometry")
    r = run(["node", GEOMETRY, shotlist_p,
             "--assets-dir", a.assets_dir])
    if r.returncode != 0:
        return fail("geometry", r)
    print("preflight: geometry PASS")
    recorder.verdict("geometry", "PASS")

    # --- word-sync layer (R7-F3): word reveals vs the ASR
    # spoken onsets, word_sync_audit.py's own logic and its
    # limits.json tolerances. A FAIL fails the preflight;
    # there is no bypass flag, and a missing --asr-words
    # fails closed — the layer cannot be skipped.
    recorder.begin("word_sync")
    if not a.asr_words:
        print("PREFLIGHT FAIL at word-sync: --asr-words is "
              "required (the episode's ASR word timings); the "
              "word-sync layer cannot be skipped")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    # v2.11 Batch 17 (B17-11e; red-team S-4): the limits and
    # spec bytes are read ONCE, here, from the paths this run
    # actually executes (--limits / --spec), and the receipt
    # below stamps the hashes of THESE bytes. Before this
    # fix the run executed whatever the flags named but
    # stamped the shipped files' hashes, so a custom-path
    # run sealed as if it had run the shipped config.
    # Executed == stamped, by construction (INV-2: the
    # seal's stale-config/stale-spec comparisons now judge
    # the bytes the run consumed; a custom-path run's receipt
    # no longer matches the shipped files and the seal
    # refuses it as stale, loudly).
    limits_raw = Path(a.limits).read_bytes()
    limits = json.loads(limits_raw)
    # v2.11 Batch 13 (W5): word-sync tolerances from the
    # ONE deliverable spec; hard reads, fail closed.
    sys.path.insert(0, str(Path(__file__).resolve()
                           .parent))
    import deliverable_spec
    # Batch 17 (INV-2): the executed spec and the
    # stamped spec_sha256 come from the ONE resolver —
    # a single read whose validated document and hash
    # are the same bytes (Segment A's executed ==
    # stamped fix, re-pointed to the shared authority).
    _spec_ws, spec_raw, _spec_sha = \
        deliverable_spec.resolve_spec(a.spec)
    gates_l = limits.get("gates") or {}
    # asr_raw was read ONCE by the asr-binding layer above
    # (v2.12 item 9) and is reused here — the bytes the
    # binding verified are the bytes this layer audits and
    # the record stamps (INV-2).
    asr_doc = json.loads(asr_raw)
    asr_words = asr_doc["words"] if isinstance(asr_doc, dict) \
        else asr_doc
    # Voice-stage adjudication record (v2.5): spelling variants pair
    # in the word-sync layer ONLY when this record names them; its
    # hash is bound into the preflight record below, next to the ASR
    # hash, so the record that was consumed cannot be swapped later.
    variants = frozenset()
    adjudications_sha = None
    if a.adjudications:
        try:
            variants, adjudications_sha = wsa.load_adjudications(
                a.adjudications)
        except (ValueError, KeyError, TypeError,
                json.JSONDecodeError) as e:
            print(f"PREFLIGHT FAIL at word-sync: adjudication record "
                  f"unusable: {e}")
            print("no preflight record written — the full render "
                  "must not start")
            return 1
        print(f"preflight: word-sync adjudications bound "
              f"({len(variants)} variant pair(s), sha256 "
              f"{adjudications_sha[:12]}…)")
    # Face-adjudication record (v2.11, Class B): the rows the
    # face layer's adjudication paths stand on; the file's
    # SHA-256 is bound into the preflight record below, next
    # to the word-sync hash, so the consumed rows cannot be
    # swapped later. Absent flag = no rows (the layer then
    # adjudicates nothing). Coordinator fix at Batch 8
    # acceptance (PM-B8-4): Batch 6 wired the layer's call
    # but never loaded this record, so main() named two
    # undefined variables (face_rows, face_adjudications_sha)
    # and every CLI run died at the face layer.
    face_rows = []
    face_adjudications_sha = None
    if a.face_adjudications:
        try:
            face_raw = Path(a.face_adjudications).read_bytes()
            face_rows = json.loads(face_raw)
            if not isinstance(face_rows, list):
                raise ValueError(
                    "face adjudications must be a JSON list "
                    "of rows")
        except (OSError, ValueError, TypeError,
                json.JSONDecodeError) as e:
            print(f"PREFLIGHT FAIL at face-overlap: face "
                  f"adjudication record unusable: {e}")
            print("no preflight record written — the full "
                  "render must not start")
            return 1
        face_adjudications_sha = sha256_bytes(face_raw)
        print(f"preflight: face adjudications bound "
              f"({len(face_rows)} row(s), sha256 "
              f"{face_adjudications_sha[:12]}…)")
    shotlist_doc = json.loads(shotlist_p.read_bytes())
    # Cue ends for the boundary exemption (v2.10, lab F-SYNC-3):
    # the cue sheet is a required preflight input, already
    # hash-bound into the record below; parse it here so the
    # word-sync layer measures its exemption from each shot's
    # last cue end rather than the frame-quantized shot end.
    # An unusable cue sheet fails closed at this layer.
    try:
        cue_ends = wsa.cue_end_map(
            json.loads(Path(a.cues).read_bytes()))
    except (OSError, ValueError, TypeError) as e:
        print(f"PREFLIGHT FAIL at word-sync: cue sheet unusable: "
              f"{e}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    if not cue_ends:
        print("PREFLIGHT FAIL at word-sync: cue sheet carries no "
              "usable spans; cue ends cannot be resolved")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    # --- lib-2.16: the acoustic-onset binding. The stamped
    # word-sync checks compare the shotlist against the ASR
    # stream itself; Whisper stamps post-pause words at the
    # pause's start (E14: up to 0.95 s before the word is
    # heard), so that audit certifies its own reference's
    # error. Here the narration master is located by the
    # sealed TTS journal's accepted-take hash among the
    # packet's audio files and any --audio-file assets, its
    # measured silences are computed once, and BOTH the
    # audit and the assembly layer below judge against
    # them. No matching WAV (or an unmeasurable one) makes
    # the layer INCOMPLETE — the binding fails closed,
    # never passes unmeasured. (The locator originally
    # keyed on the sealed alignment's narration_sha256 —
    # the locked TEXT's hash, which no WAV can match; the
    # first real packet to reach the layer, E15, proved it
    # unlocatable. The journal chain is the master WAV's
    # sealed identity: acoustic_onsets
    # .accepted_master_sha256.)
    silences = None
    acoustic_master = None
    # Applicability is derived from the data (the Class M1
    # rule): a packet with no text-carrying statement shots
    # has no reveals the binding could judge, and the layer
    # proceeds unmeasured exactly as before. When such shots
    # EXIST, the binding must engage — an unlocatable or
    # unmeasurable master is INCOMPLETE, never a quiet pass.
    # Potential total first (no ASR/silences yet): it
    # decides whether the master must be measured. The
    # coverage denominator is recomputed exactly once
    # silences exist, below — an unanchored headline group
    # the audit never judges must not inflate it.
    _bindable_reveals = _bindable_reveal_count(
        shotlist_doc,
        _spec_ws["word_sync"]["early_tolerance_s"])
    _has_text_shots = _bindable_reveals > 0
    _master_sha = None
    _journal_p = a.tts_journal or str(
        Path(a.shotlist).resolve().parent
        / "tts-journal.jsonl")
    if Path(_journal_p).is_file():
        try:
            _master_sha = ao.accepted_master_sha256(
                Path(_journal_p).read_bytes())
        except OSError:
            _master_sha = None
    if not _has_text_shots:
        print("preflight: acoustic onsets not applicable "
              "(no bindable reveals)")
    elif not _master_sha:
        print("PREFLIGHT INCOMPLETE at word-sync: the "
              "packet's TTS journal names no single "
              "accepted narration master — the master "
              "cannot be located from the sealed voice "
              "record, so acoustic onsets cannot be "
              "verified (lib-2.16, master locator fix)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    if _has_text_shots:
        _ac_targets = [Path(a.shotlist).resolve().parent]
        if a.audio_file:
            _ac_targets += [Path(x) for x in a.audio_file]
        # The locator itself (journal chain + hash search)
        # lives in acoustic_onsets.locate_master (WS6,
        # 2026-12-10) so it is testable on its own.
        try:
            _journal_bytes = Path(_journal_p).read_bytes()
        except OSError:
            _journal_bytes = b""
        acoustic_master = ao.locate_master(
            _journal_bytes, _ac_targets)
        if acoustic_master is None:
            print("PREFLIGHT INCOMPLETE at word-sync: no WAV "
                  "among the packet's audio files or "
                  "--audio-file assets matches the sealed "
                  "narration master (the TTS journal's "
                  f"accepted take, sha256 "
                  f"{_master_sha[:12]}…) — acoustic onsets "
                  "cannot be verified (lib-2.16)")
            print("no preflight record written — the full "
                  "render must not start")
            return cr.EXIT_INCOMPLETE
        try:
            silences = ao.silence_intervals_from_wav(
                acoustic_master,
                threshold_db=float(
                    _spec_ws["word_sync"]
                    ["acoustic_silence_threshold_db"]),
                min_silence_s=float(
                    _spec_ws["word_sync"]
                    ["acoustic_min_silence_s"]))
        except (OSError, ValueError, KeyError) as e:
            print(f"PREFLIGHT INCOMPLETE at word-sync: the "
                  f"narration master {acoustic_master.name} "
                  f"cannot be measured for silences: {e} "
                  f"(lib-2.16)")
            print("no preflight record written — the full "
                  "render must not start")
            return cr.EXIT_INCOMPLETE
        print(f"preflight: acoustic onsets bound (master "
              f"{acoustic_master.name}, {len(silences)} "
              f"measured silence(s))")
    # Exact denominator, through the audit's own anchor
    # rule with the measured silences: headline groups no
    # spoken word anchors AND whose content is not spoken
    # in the shot are excluded, exactly as the audit
    # excludes them from acoustic_checked; a spoken-but-
    # mistimed group stays counted, so the coverage rule
    # below refuses INCOMPLETE (CR 6426069946).
    _bindable_reveals = _bindable_reveal_count(
        shotlist_doc,
        _spec_ws["word_sync"]["early_tolerance_s"],
        asr_words=asr_words, silences=silences)
    violations, stats = wsa.audit(
        shotlist_doc, asr_words,
        _spec_ws["word_sync"]["early_tolerance_s"],
        _spec_ws["word_sync"]["late_tolerance_s"], variants,
        cue_ends=cue_ends, silences=silences,
        alignment=alignment_doc)
    if violations:
        print(f"PREFLIGHT FAIL at word-sync: {len(violations)} "
              f"violation(s) ({stats['words_mode_shots']} "
              f"words-mode shots, {stats['words_checked']} words "
              f"checked):")
        for v in violations[:20]:
            print(f"  - {v}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    if stats.get("incomplete"):
        # v2.11 (Class M1, F-36): pairings the audit could
        # not derive — the layer is INCOMPLETE, not a PASS.
        print(f"PREFLIGHT INCOMPLETE at word-sync: "
              f"{len(stats['incomplete'])} pairing(s) could "
              f"not be derived:")
        for v in stats["incomplete"][:20]:
            print(f"  - {v}")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    if _acoustic_unchecked(silences, _bindable_reveals,
                           stats["acoustic_checked"]):
        print(f"PREFLIGHT INCOMPLETE at word-sync: "
              f"{len(silences)} silence(s) measured and "
              f"{_bindable_reveals} bindable reveal(s) "
              f"present, but only {stats['acoustic_checked']} "
              f"verified against the master's acoustic "
              f"onsets — unchecked reveals are not a pass "
              f"(lib-2.16, CR10)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    print(f"preflight: word-sync PASS ({stats['words_checked']} "
          f"words in {stats['words_mode_shots']} words-mode shots, "
          f"{stats['acoustic_checked']} reveal(s) verified "
          f"against acoustic onsets)")
    recorder.verdict("word_sync", "PASS",
                     judged=stats["words_checked"])

    # --- assembly layer (v2.9, item 20; harvest-7 audit-4):
    # A1's narration-bound assembly had NO production consumer
    # — enforcement rested on the A3 audit alone, which checks
    # the shotlist against the same ASR it was built from.
    # Here every statement's words[]/groups[] are compared
    # against a FRESH assembly from the locked statement text
    # + the ASR timings: the text sequence must match exactly
    # (the E9 scramble was a text-order defect) and timings
    # must agree within a frame.
    recorder.begin("assembly")
    try:
        assembled = na.assemble_shotlist(shotlist_doc, asr_words,
                                         variants,
                                         cue_ends=cue_ends,
                                         silences=silences)
    except ValueError as e:
        print(f"PREFLIGHT FAIL at assembly: {e}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    asm_diffs = []
    for shot in shotlist_doc["shots"]:
        sid = shot["shot_id"]
        exp = assembled.get(sid)
        if exp is None:
            continue
        st = (shot.get("props") or {}).get("statement") or {}
        if isinstance(exp, dict):
            got = st.get("groups") or []
            want = exp["groups"]
            if len(got) != len(want):
                asm_diffs.append(
                    f"{sid}: {len(got)} group(s) recorded, "
                    f"assembly expects {len(want)}")
            for g_got, g_want in zip(got, want):
                if g_got.get("text") != g_want["text"]:
                    asm_diffs.append(
                        f"{sid}: group text {g_got.get('text')!r} "
                        f"!= assembled {g_want['text']!r}")
                elif abs(float(g_got.get("at", -9))
                         - g_want["at"]) > 0.011:
                    asm_diffs.append(
                        f"{sid}: group {g_want['text']!r} at "
                        f"{g_got.get('at')} != assembled "
                        f"{g_want['at']}")
        else:
            got = st.get("words") or []
            if len(got) != len(exp):
                asm_diffs.append(
                    f"{sid}: {len(got)} word(s) recorded, "
                    f"assembly expects {len(exp)}")
            for w_got, w_want in zip(got, exp):
                if w_got.get("text") != w_want["text"]:
                    asm_diffs.append(
                        f"{sid}: word {w_got.get('text')!r} != "
                        f"assembled {w_want['text']!r} "
                        f"(narration order governs)")
                elif abs(float(w_got.get("at", -9))
                         - w_want["at"]) > 0.011:
                    asm_diffs.append(
                        f"{sid}: word {w_want['text']!r} at "
                        f"{w_got.get('at')} != assembled "
                        f"{w_want['at']}")
    if asm_diffs:
        print(f"PREFLIGHT FAIL at assembly: "
              f"{len(asm_diffs)} difference(s) from the "
              f"narration-bound assembly:")
        for d in asm_diffs[:20]:
            print(f"  - {d}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    print(f"preflight: assembly PASS ({len(assembled)} "
          f"statement(s) re-assembled in narration order)")
    recorder.verdict("assembly", "PASS")

    # --- window-gates layer (R5-#15/#16, corrected plate
    # logic): the limits.json window gates over the manifest
    # the layout layer just built. Any failing gate fails
    # the preflight; the full section lands in the record.
    manifest_doc = json.loads(manifest_p.read_bytes())
    recorder.begin("window_gates")
    wg = window_gates.compute(shotlist_doc, manifest_doc, limits,
                              spec=_spec_ws)
    # v2.11 (Class M1, F-42): an INCOMPLETE gate (it measured
    # nothing) is not a gate FAIL — the preflight is
    # INCOMPLETE, exit 3, distinct from bad data.
    wg_incomplete = [n for n, g in wg["window_gates"].items()
                     if g["status"] == "incomplete"]
    if wg_incomplete and not any(
            g["status"] == "fail"
            for g in wg["window_gates"].values()):
        print(f"PREFLIGHT INCOMPLETE at window-gates: "
              f"{', '.join(wg_incomplete)} measured nothing "
              f"(v2.11, Class M1, F-42)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    wg_fails = [n for n, g in wg["window_gates"].items()
                if g["status"] not in ("pass", "incomplete",
                                       "not_applicable")]
    if wg_fails:
        print(f"PREFLIGHT FAIL at window-gates: "
              f"{', '.join(wg_fails)}:")
        for n in wg_fails:
            for v in wg["window_gates"][n]["violations"]:
                print(f"  - {v.get('shot_id')}: {v.get('detail')}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    print("preflight: window-gates PASS ("
          + ", ".join(f"{n}={g['status']}"
                      for n, g in wg["window_gates"].items()) + ")")
    recorder.verdict(
        "window_gates", "PASS",
        judged=sum(1 for g in wg["window_gates"].values()
                   if g["status"] == "pass"))

    # --- chart-plate-margin layer (lib-2.16): every chart
    # label/callout box on an enforced kind (DualLineChart2 —
    # the kind whose layout carries the label reserve) is
    # measured against its own shot's chart plate; a label
    # inside the reserve margin fails the preflight. The
    # E14_35 defect (first axis label 5.77 px OUTSIDE the
    # plate's left edge, the first callouts flush at 36 px)
    # is this layer's red case, proven on E14's sealed
    # manifest.
    recorder.begin("chart_plate_margin")
    _cpm_margin = (limits.get("mech") or {}).get(
        "chart_label_plate_margin_px_at_1080")
    if _cpm_margin is None:
        print("PREFLIGHT INCOMPLETE at chart-plate-margin: "
              "limits.json carries no "
              "mech.chart_label_plate_margin_px_at_1080 — "
              "the reserve cannot be measured (lib-2.16)")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    cpm_errors, cpm_checked, cpm_other = cpm.check_with_stats(
        manifest_doc, _cpm_margin)
    if cpm_errors:
        print(f"PREFLIGHT FAIL at chart-plate-margin: "
              f"{len(cpm_errors)} label(s) inside the "
              f"{_cpm_margin}px reserve:")
        for _e in cpm_errors[:20]:
            print(f"  - {_e}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    chart_plate_margin_rec = {
        "margin_px_at_1080": _cpm_margin,
        "labels_checked": cpm_checked,
        "labels_other_kinds": cpm_other,
    }
    print(f"preflight: chart-plate-margin PASS ({cpm_checked} "
          f"enforced label(s) measured, margin "
          f"{_cpm_margin}px at 1080)")
    recorder.verdict("chart_plate_margin", "PASS",
                     judged=cpm_checked)

    # --- spec-parity layer (programme item (h)): every
    # display field the shot data carries must appear in
    # the manifest the layout just built, and every text
    # element the layout emitted must trace to a carried
    # field. The E14 defect class: six NumberCards carried
    # a props.kicker the layout never drew — the packet
    # said the shots contained text the film never showed,
    # and no gate compared the two lists. Refusals bind
    # from episode 15 (the episode-number era keying);
    # earlier packets are named as findings in the record
    # and never re-judged.
    recorder.begin("spec_parity")
    sp_divergences, sp_checked = spc.check(shotlist_doc,
                                           manifest_doc)
    sp_ep = spc.episode_number(shotlist_doc)
    sp_enforced = (sp_ep is not None
                   and sp_ep >= spc.PARITY_FROM_EPISODE)
    spec_parity_rec = {
        "episode": sp_ep,
        "parity_from_episode": spc.PARITY_FROM_EPISODE,
        "fields_checked": sp_checked,
        "divergences": sp_divergences,
        "status": ("PASS" if not sp_divergences else
                   "FAIL" if sp_enforced else "FINDINGS"),
    }
    recorder.verdict("spec_parity", spec_parity_rec["status"])
    if sp_divergences and sp_enforced:
        print(f"PREFLIGHT FAIL at spec-parity: "
              f"{len(sp_divergences)} divergence(s) "
              f"(episode {sp_ep} >= "
              f"{spc.PARITY_FROM_EPISODE}):")
        for _d in sp_divergences[:20]:
            print(f"  - {_d}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    if sp_divergences:
        print(f"preflight: spec-parity FINDINGS "
              f"({len(sp_divergences)} divergence(s) on a "
              f"pre-{spc.PARITY_FROM_EPISODE} packet — "
              f"recorded, not a refusal):")
        for _d in sp_divergences[:20]:
            print(f"  - {_d}")
    else:
        print(f"preflight: spec-parity PASS ({sp_checked} "
              f"field(s)/element(s) judged, no divergence)")

    # --- asset-mix measurement (W2): the shotlist + pool mix,
    # embedded in the record as a sibling section. A pure
    # measurement — this tool never fails on it; the 40%
    # flat-backing cap is the episode-state gate's (D15).
    pool_doc = json.loads(Path(a.pool).read_bytes())
    mix = asset_mix.compute_mix(shotlist_doc, pool_doc)["asset_mix"]
    print(f"preflight: asset-mix measured (text-page flat "
          f"backing {mix['text_flat_pct']:.1f}% of runtime, "
          f"subject {mix['text_subject_pct']:.1f}%)")

    pack_dir = work / "stills-pack"
    recorder.begin("stills_pack")
    packer_cmd = [sys.executable, PACKER, "--manifest", manifest_p,
                  "--shotlist", shotlist_p, "--cues", a.cues,
                  "--stills-dir", a.stills_dir, "--out", pack_dir]
    if getattr(a, "film", None):
        packer_cmd += ["--film", a.film]
    r = run(packer_cmd)
    if r.returncode == cr.EXIT_INCOMPLETE:
        # v2.11 (Class M1, F-45): the pack builder's INCOMPLETE
        # (a still it could not open) propagates as INCOMPLETE,
        # not as a data FAIL.
        print("PREFLIGHT INCOMPLETE at stills pack:")
        print((r.stdout + r.stderr)[-2000:])
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    if r.returncode != 0:
        return fail("stills pack", r)
    print("preflight: stills pack PASS")

    # Reader lock (CR8 review): taken before pack.json is
    # read and held for the rest of the run (released by
    # main()'s finally), so no later publish can prune
    # this generation's sheets/questions/film frames
    # while the band/face layers judge them — publishers
    # wait on the exclusive lock instead.
    try:
        holder["pack_reader_fd"] = \
            bsp.acquire_pack_reader_lock(pack_dir)
    except OSError as exc:
        print(f"PREFLIGHT FAIL: cannot lock the stills "
              f"pack for reading: {exc}")
        return 1
    shotlist_raw = shotlist_p.read_bytes()
    manifest_raw = manifest_p.read_bytes()
    pack_raw = (pack_dir / "pack.json").read_bytes()
    pack = json.loads(pack_raw)
    # The pack read under the lock must be the generation
    # the packer just published (its stdout binds the
    # pack_sha256): a generation swapped in between the
    # packer exiting and the lock being taken is another
    # run's pack, however well its inputs might match.
    _pack_sha = re.search(r"pack_sha256 ([0-9a-f]{64})",
                          r.stdout or "")
    if _pack_sha is None or _pack_sha.group(1) != \
            sha256_bytes(pack_raw):
        print("PREFLIGHT FAIL: the pack on disk is not "
              "the generation the packer published "
              "(concurrent publish?) — refusing to judge "
              "another run's stills")
        return 1
    # Chain integrity: the pack must describe THESE inputs.
    if pack["inputs"]["shotlist_sha256"] != sha256_bytes(shotlist_raw) \
            or pack["inputs"]["manifest_sha256"] != sha256_bytes(manifest_raw):
        print("PREFLIGHT FAIL: the pack's input hashes do not "
              "match the shotlist/manifest this run produced")
        return 1
    recorder.verdict("stills_pack", "PASS")

    shotlist = json.loads(shotlist_raw)
    ids = [s["shot_id"] for s in shotlist["shots"]]
    # The stills every layer below judges (probes, band
    # fit, face probes) must be the stills the pack shows
    # (CR8 + review): in film mode those are the film
    # frames the pack references — the frames shown in
    # the produced film — never the --stills-dir rescan,
    # whose pre-render stills can differ from the film.
    # Only in non-film mode is --stills-dir the source.
    _film_mode = (pack.get("inputs") or {}).get(
        "film_sha256") is not None
    if _film_mode:
        try:
            by_shot = bsp.film_stills_by_shot(pack, pack_dir)
        except ValueError as exc:
            print(f"PREFLIGHT FAIL: {exc}")
            print("no preflight record written — the full "
                  "render must not start")
            return 1
    else:
        by_shot = bsp.shot_stills(Path(a.stills_dir), ids)
    # Verify the judged files against the pack's recorded
    # stills_sha256 before any layer runs: a still swapped
    # after the pack was built would otherwise be judged
    # new while the pack (and the review bound to it)
    # shows old, with no mismatch recorded. A referenced
    # film frame missing on disk is absent here and
    # reported missing by pack_stills_problems.
    _actual_stills = {
        probe.path.name: sha256_bytes(
            probe.path.read_bytes())
        for entries in by_shot.values()
        for probe in entries if probe.path.is_file()}
    _still_problems = bsp.pack_stills_problems(
        pack, _actual_stills)
    if _still_problems:
        print("PREFLIGHT FAIL: judged stills do not match "
              "the pack's recorded stills:")
        for _prob in _still_problems:
            print(f"  - {_prob}")
        print("no preflight record written — the full "
              "render must not start")
        return 1
    _missing_shots = [sid for sid in ids
                      if not by_shot.get(sid)]
    _extra_shots = [sid for sid in by_shot
                    if sid not in ids]
    if _missing_shots or _extra_shots:
        _src = (str(pack_dir / "film-stills") if _film_mode
                else str(a.stills_dir))
        print("PREFLIGHT FAIL: shots without stills in "
              + _src + ": " + ", ".join(_missing_shots)
              + ("; pack shots not in the shotlist: "
                 + ", ".join(_extra_shots)
                 if _extra_shots else ""))
        return 1
    probes = []
    for shot in shotlist["shots"]:
        sid = shot["shot_id"]
        key_entry = bsp.key_still_entry(by_shot[sid])
        key = key_entry.path
        dur = shot.get("duration_s")
        if dur is None:
            dur = float(shot["end"]) - float(shot["start"])
        frames = int(round(dur * a.fps))
        # Film mode: the key still is the extracted final
        # probe (13 frames before the shot end, or the
        # clamped frame of a short shot), so the record
        # binds its ACTUAL frame coordinate — a consumer
        # comparing/projecting at frames-1 would judge a
        # different instant than the image shows (CR, PR
        # #8 review 6425046859). Pre-render stills carry
        # no coordinate; the held-final convention
        # (frames-1) stands there.
        if key_entry.frame_in_shot is not None:
            if not 0 <= key_entry.frame_in_shot < frames:
                print(f"PREFLIGHT FAIL: {sid} key still "
                      f"frame {key_entry.frame_in_shot} "
                      f"outside the shot's {frames} "
                      f"frame(s) at {a.fps} fps — the "
                      f"pack coordinate does not describe "
                      f"this shot")
                print("no preflight record written — the "
                      "full render must not start")
                return 1
            _key_frame = key_entry.frame_in_shot
        else:
            _key_frame = frames - 1
        _probe = {
            "shot_id": sid,
            "key_still": key.name,
            "key_still_sha256": sha256_bytes(key.read_bytes()),
            "frame_in_shot": _key_frame,
            "fps": a.fps,
        }
        if key_entry.timestamp_s is not None:
            _probe["key_still_timestamp_s"] = \
                key_entry.timestamp_s
        probes.append(_probe)

    # --- band-fit layer (v2.7 D4; v2.11 Class I: factored
    # into run_band_layer — banded keyed on props.passage,
    # boundary contact sheets in the pack) ---
    env = manifest_doc.get("env") or {}
    recorder.begin("band_fit")
    band_fit, band_fail = run_band_layer(
        shotlist, manifest_doc, pack_dir, by_shot, env)
    if band_fail is not None:
        print(f"PREFLIGHT FAIL at band-fit: {band_fail}")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    recorder.verdict("band_fit", "PASS")
    if band_fit:
        print(f"preflight: band-fit crops verified "
              f"({len(band_fit)} banded shot(s), edge strips "
              f"content-checked in the pack)")

    # --- face-overlap layer (v2.11, Class B): faces are
    # enumerated on the RAW backing assets and judged on
    # geometry derived from the transform chain (tools/
    # face_overlap.py, run_face_layer above). The composited
    # stills are only cross-checked for faces no registered
    # asset carries, under the F-1 corroboration rule: the
    # cross-check probes up to 3 of the shot's stills —
    # first, mid when a third still exists, and the key
    # still — each at its ACTUAL frame coordinate in film
    # mode (the start probe clamped into a short shot, the
    # midpoint frame extracted, the final probe 13 frames
    # before the end), so the face layer projects the
    # camera transform at the instant the image shows.
    # Pre-render stills keep the extractor conventions
    # (first +0.4 s in, mid half the shot, key the held
    # final). A detector that cannot run
    # makes the layer INCOMPLETE (exit 3, the M1
    # vocabulary) — a gate that cannot run never reports
    # a pass.
    _dur_by_sid = {}
    for _shot in shotlist["shots"]:
        _dur = _shot.get("duration_s")
        if _dur is None:
            _dur = float(_shot["end"]) \
                - float(_shot["start"])
        _dur_by_sid[_shot["shot_id"]] = int(
            round(_dur * a.fps))
    probe_stills = {}
    for p_ in probes:
        sid_ = p_["shot_id"]
        stills = by_shot[sid_]
        # The shot's frame total comes from its duration,
        # never from the key frame: in film mode the key
        # probe sits before the last frame.
        frames_total = _dur_by_sid[sid_]
        chosen = {}
        if stills:
            _first = stills[0]
            chosen[_first.path] = (
                _first.frame_in_shot
                if _first.frame_in_shot is not None
                else min(int(round(0.4 * a.fps)),
                         frames_total - 1))
        chosen[bsp.key_still(stills)] = p_["frame_in_shot"]
        if len(stills) >= 3:
            _mid = stills[len(stills) // 2]
            if _mid.path not in chosen:
                chosen[_mid.path] = (
                    _mid.frame_in_shot
                    if _mid.frame_in_shot is not None
                    else frames_total // 2)
        probe_stills[sid_] = sorted(
            chosen.items(), key=lambda kv: kv[1])
    recorder.begin("face_overlap")
    try:
        face_check = run_face_layer(
            shotlist, manifest_doc, Path(a.assets_dir),
            probe_stills, face_rows, env, a.fps,
            episode=_engaged_episode(shotlist),
            pool_doc=pool_doc)
    except fo.FaceDataError as exc:
        print(f"PREFLIGHT FAIL at face-overlap: {exc} — a "
              f"named validation error in the face layer's "
              f"input data (v2.11, Class B)")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    # Face occlusion BLOCKS from Episode 21 (E21 round 2,
    # owner 2026-12-15): landmark-eye/mouth, area,
    # unregistered and no-face-registered findings refuse
    # the preflight — no record, no render. Episodes < 21
    # keep the lean-contract advisory marking they were
    # sealed under. The canonical count is
    # face_check["finding_count"], printed here and the
    # only number downstream reporting may quote.
    recorder.verdict("face_overlap", face_check["status"])
    _ep_face = _engaged_episode(shotlist)
    _face_blocking = (
        _ep_face is not None
        and _ep_face >= fo.FACE_OCCLUSION_BLOCKING_FROM_EPISODE)
    if face_check["status"] in ("FAIL", "INCOMPLETE"):
        _findings = _face_advisory_findings(face_check)
        assert face_check["finding_count"] == len(_findings)
        if _face_blocking:
            print(f"PREFLIGHT {face_check['status']} at "
                  f"face-overlap: {face_check['finding_count']} "
                  f"finding(s) — face occlusion BLOCKS from "
                  f"Episode 21 (landmark-eye/mouth, area, "
                  f"unregistered, no-face-registered):")
            for line in _findings:
                print(f"  - {line}")
            print("no preflight record written — the full "
                  "render must not start")
            return (1 if face_check["status"] == "FAIL"
                    else cr.EXIT_INCOMPLETE)
        print(f"preflight: face-overlap "
              f"{face_check['status']} — ADVISORY under the "
              f"lean release contract (pre-E21 record; "
              f"{face_check['finding_count']} finding(s)):")
        for line in _findings:
            print(f"  - {line}")
        advisory_layers["face_overlap"] = {
            "findings": _findings,
            "count": face_check["finding_count"]}
        print("preflight: continuing — the face findings "
              "are recorded in the preflight record as "
              "advisory, not blocking")
    else:
        print(f"preflight: face-overlap PASS "
          f"({face_check['shots_checked']} backed shot(s), "
          f"{face_check['subject_faces']} protected face(s), "
          f"{len(face_check['adjudicated'])} adjudicated, "
          f"{len(face_check['review_faces'])} review "
          f"record(s), {len(face_check['glance_faces'])} "
          f"glance record(s))")

    # --- zoom-framing layer (2026-12-04 root fix): the
    # camera's end target vs the recorded eye band, plus the
    # natural-framing band — judged on the raw backings
    # through the same chains the face layer derives from
    # (tools/zoom_framing_check.py). FAIL and INCOMPLETE
    # are ADVISORY under the lean release contract
    # (2026-12-06): recorded with their findings, the run
    # continues (see the verdict blocks below).
    # Round-3 P6: the face stage's records are the zoom
    # layer's cross-check for the DocPage branch — a
    # portrait recorded there (the pool's face record or
    # the stage's own enumeration) that the doc
    # enumeration cannot find is a contradiction, not an
    # absence.
    _recorded_faces = {}
    _recorded_boxes = {}
    if face_stage is not None:
        for _f, _r in _fs_records.items():
            _recorded_faces[_f] = {
                "pool_face":
                    _r.get("pool_face_record") == "face",
                "stage_faces": len(_r.get("faces") or [])}
        # Round 9: the face stage's recorded boxes per
        # asset, in raw pixels — the zoom layer's
        # containment scope (the faces the shot's records
        # are about).
        from PIL import Image as _Im, ImageOps as _IO
        for _f, _r in _fs_records.items():
            _faces = _r.get("faces") or []
            if not _faces:
                continue
            _p = Path(a.assets_dir) / _f
            if not _p.is_file():
                continue
            with _Im.open(_p) as _im:
                _iw, _ih = _IO.exif_transpose(_im).size
            _recorded_boxes[_f] = [
                [_b["x0"] * _iw, _b["y0"] * _ih,
                 (_b["x1"] - _b["x0"]) * _iw,
                 (_b["y1"] - _b["y0"]) * _ih]
                for _b in _faces]
    recorder.begin("zoom_framing")
    zoom_check = run_zoom_layer(shotlist, manifest_doc,
                                Path(a.assets_dir), face_rows,
                                env, a.fps,
                                recorded_faces=_recorded_faces,
                                recorded_boxes_by_file=
                                _recorded_boxes)
    # Lean release contract (2026-12-06): the
    # zoom-framing layer is advisory, like face-overlap —
    # its FAIL and INCOMPLETE verdicts are recorded with
    # their findings and the run continues. The writer
    # soundness check below still guards a PASS verdict.
    if zoom_check["status"] == "FAIL":
        recorder.verdict("zoom_framing", "FAIL")
        print("preflight: zoom-framing FAIL — ADVISORY "
              "under the lean release contract (2026-12-06):")
        for v in zoom_check["violations"]:
            print(f"  - {v['shot_id']}: rule {v['rule']} "
                  f"(dy={v['dy']}, end_h_frac="
                  f"{v['end_h_frac']}, asset_share="
                  f"{v['asset_share']}) (2026-12-04 root fix)")
        _zf = _zoom_advisory_findings(zoom_check)
        advisory_layers["zoom_framing"] = {
            "findings": _zf, "count": len(_zf)}
        print("preflight: continuing — the zoom findings "
              "are recorded in the preflight record as "
              "advisory, not blocking")
    elif zoom_check["status"] == "INCOMPLETE":
        recorder.verdict("zoom_framing", "INCOMPLETE")
        print("preflight: zoom-framing INCOMPLETE — "
              "ADVISORY under the lean release contract "
              "(2026-12-06):")
        if zoom_check.get("reason"):
            print(f"  - {zoom_check['reason']}")
        for s in zoom_check["shots"]:
            if s["state"] == "INCOMPLETE":
                print(f"  - {s['shot_id']}: "
                      f"{s['scope_reason']} — the zoom state "
                      f"cannot be certified; recorded as an "
                      f"advisory finding, never a pass")
        _zf = _zoom_advisory_findings(zoom_check)
        advisory_layers["zoom_framing"] = {
            "findings": _zf, "count": len(_zf)}
        print("preflight: continuing — the zoom findings "
              "are recorded in the preflight record as "
              "advisory, not blocking")
    else:
        # Round-3 P1, writer level: the record this
        # function is about to write stamps
        # layers.zoom_framing from this verdict —
        # re-derive its soundness HERE, at the writer, so
        # a layer that somehow returns an unsound PASS
        # (carriers present, none engaged, scope skips
        # unproven) can never be stamped into a record.
        _sound, _why = zf.layer_pass_is_sound(zoom_check)
        if not _sound:
            print("PREFLIGHT INCOMPLETE at zoom-framing "
                  "(writer check):")
            print(f"  - {_why}")
            print("no preflight record written — the full "
                  "render must not start")
            return cr.EXIT_INCOMPLETE
        print(f"preflight: zoom-framing PASS "
              f"({zoom_check['shots_engaged']} engaged "
              f"shot(s), {len(zoom_check['shots'])} photo "
              f"carrier(s) recorded)")
        recorder.verdict("zoom_framing", "PASS")

    # --- EndCard layer (2026-12-04 root fix): the closing
    # NEXT card vs the series catalogue + production queue
    # (tools/endcard_check.py) — two sources the episode did
    # not write. A titled card with no readable catalogue is
    # INCOMPLETE, never a pass.
    catalogue_path = Path(a.series_catalogue) \
        if a.series_catalogue else \
        HERE.parents[2] / "docs" / "series-catalogue.json"
    recorder.begin("endcard")
    endcard = run_endcard_layer(shotlist, catalogue_path)
    if endcard["status"] == "FAIL":
        print("PREFLIGHT FAIL at endcard:")
        for c in endcard["cards"]:
            for rule in c["violations"]:
                print(f"  - {c['shot_id']}: card "
                      f"{c['title']!r} — rule {rule} "
                      f"(expected {c['expected_title']!r}, "
                      f"matched published episode "
                      f"{c['matched_published']}) "
                      f"(2026-12-04 root fix)")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    if endcard["status"] == "INCOMPLETE":
        print("PREFLIGHT INCOMPLETE at endcard:")
        for c in endcard["cards"]:
            if c["state"] == "INCOMPLETE":
                print(f"  - {c['shot_id']}: {c['reason']}")
        if endcard.get("reason"):
            print(f"  - {endcard['reason']}")
        print("no preflight record written — the full render "
              "must not start")
        return cr.EXIT_INCOMPLETE
    print(f"preflight: endcard PASS "
          f"(state {endcard['state']}, "
          f"{len(endcard['cards'])} titled card(s))")
    recorder.verdict("endcard", "PASS")

    # --- Audio-denylist layer (root-fix batch 2, item 6):
    # the banned horn sting, refused by content hash over
    # the episode's audio assets — the packet directory's
    # audio files plus any --audio-file assets. A rename
    # does not evade a content hash.
    _audio_targets = [Path(a.shotlist).resolve().parent]
    if a.audio_file:
        _audio_targets += [Path(x) for x in a.audio_file]
    recorder.begin("audio_denylist")
    audio_deny = ad.scan_paths(_audio_targets)
    audio_deny["tool"] = "audio_denylist"
    if audio_deny["state"] == "FAIL":
        print("PREFLIGHT FAIL at audio-denylist:")
        for h in audio_deny["hits"]:
            print(f"  - {h['file']}: SHA-256 {h['sha256'][:12]}"
                  f"… is {h['banned']} (root-fix batch 2, "
                  f"item 6)")
        for r in audio_deny.get("refused") or []:
            print(f"  - {r}: symlinked audio directory "
                  f"refused — the scan does not follow "
                  f"directory symlinks (verification "
                  f"round 2, item 10)")
        print("no preflight record written — the full render "
              "must not start")
        return 1
    recorder.verdict("audio_denylist", audio_deny["state"])
    print(f"preflight: audio-denylist "
          f"{audio_deny['state']} "
          f"({len(audio_deny['scanned'])} audio file(s) "
          f"hashed, 0 banned)")

    # H3 receipt (v2.7, شورا trust-model decision 2026-11-25):
    # bind what actually ran — the executed gate files' hashes,
    # the resolved gate config (limits.json), the git state of
    # the tree the code ran from. The seal verifies all three;
    # a dirty tree or a changed gate file makes the receipt
    # stale and the seal refuses it. The receipt proves
    # execution, never correctness — the cheap gates are
    # re-derived at seal time instead (episode_state D6).
    receipt_tools = {}
    for name in ("still_preflight.py", "window_gates.py",
                 "validate_shotlist.py", "word_sync_audit.py",
                 "build_stills_pack.py", "measure_text_block.py",
                 "asset_mix.py", "narration_assembly.py",
                 "face_overlap.py",
                 # Batch 16 (H9): the spec loader joins the
                 # receipt — the seal compares it ONLY when
                 # the receipt carries it, so pre-H9
                 # receipts are not blocked for lacking it.
                 "deliverable_spec.py",
                 # 2026-12-04 root fix (H9 pattern): the two
                 # new gate modules join the receipt — the
                 # seal compares them ONLY when the receipt
                 # carries them, so pre-fix receipts are not
                 # blocked for lacking them.
                 "zoom_framing_check.py",
                 "endcard_check.py",
                 # Root-fix batch 2, item 6 (H9 pattern): the
                 # audio-denylist module joins the receipt
                 # the same way — compared only when carried.
                 "audio_denylist.py",
                 # lib-2.16 (H9 pattern): the acoustic-onset
                 # and chart-plate-margin modules join the
                 # receipt the same way.
                 "acoustic_onsets.py",
                 # Programme item (h) (H9 pattern): the
                 # spec-parity module joins the receipt the
                 # same way.
                 "spec_parity_check.py",
                 "chart_plate_margin.py"):
        p = HERE / name
        receipt_tools[name] = (sha256_bytes(p.read_bytes())
                               if p.is_file() else None)
    for name in ("build_manifest.mjs", "layout.mjs"):
        p = HERE.parent / "tools" / name if name == "build_manifest.mjs" \
            else HERE.parent / "src" / name
        receipt_tools[name] = (sha256_bytes(p.read_bytes())
                               if p.is_file() else None)
    git_commit, git_dirty = None, None
    try:
        git_commit = subprocess.run(
            ["git", "-C", str(HERE), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip() or None
        porcelain = subprocess.run(
            ["git", "-C", str(HERE), "status", "--porcelain"],
            capture_output=True, text=True, timeout=30).stdout
        git_dirty = bool(porcelain.strip())
    except (OSError, subprocess.SubprocessError):
        git_commit, git_dirty = None, None
    receipt = {
        "run_id": hashlib.sha256(
            (record_created := datetime.now(timezone.utc).isoformat())
            .encode() + shotlist_raw).hexdigest()[:16],
        "tools": receipt_tools,
        # v2.11 Batch 17 (B17-11e; S-4): these hashes are of
        # the bytes this run EXECUTED (read once at the
        # word-sync layer from --limits / --spec), not of the
        # shipped files — executed == stamped by construction.
        "config_sha256": sha256_bytes(limits_raw),
        # Batch 16 (H9): the deliverable spec's hash joins
        # the receipt — the same binding the chunk
        # evidence carries at join, so every gate in the
        # chain names ONE spec. The seal compares it only
        # when present (pre-H9 receipts carry no field).
        "spec_sha256": sha256_bytes(spec_raw),
        "git": {"commit": git_commit, "dirty": git_dirty},
        "exit_status": "complete",
    }

    record = {
        "tool": "still_preflight.py",
        # v2.11 (Class A1): no `version` self-stamp. The seal
        # derives the record's era from its CONTENT (receipt,
        # narration field, layer set, face bindings); a stamp
        # the record writes about itself was a verdict input
        # that restamping could move without touching any
        # guarded verdict, so the field is deleted.
        "created": datetime.now(timezone.utc).isoformat(),
        # Programme item (k): the episode number of the
        # shotlist this record was produced from (the
        # _engaged_episode derivation — the shot ids' own
        # E## prefix wins), recorded so the render driver's
        # era gates key to the episode like the seal's do.
        # It is an input-derived fact about the bound
        # shotlist (whose hash this record binds), not a
        # free self-stamp: records written before this
        # field existed carry none and keep the date key.
        "episode": _engaged_episode(shotlist),
        "shotlist_sha256": sha256_bytes(shotlist_raw),
        "data_sha256": (sha256_bytes(
            Path(a.data).read_bytes()) if a.data else None),
        "pool_sha256": sha256_bytes(Path(a.pool).read_bytes()),
        "cues_sha256": sha256_bytes(Path(a.cues).read_bytes()),
        "manifest_sha256": sha256_bytes(manifest_raw),
        "manifest_540p_sha256": sha256_bytes(
            manifest540_p.read_bytes()),
        "pack_sha256": sha256_bytes(pack_raw),
        "pack_dir": str(pack_dir.resolve()),
        "stills_dir": str(Path(a.stills_dir).resolve()),
        "fps": a.fps,
        # Lean release contract (2026-12-06): the three
        # advisory-capable layers carry their REAL
        # verdicts — validator_status / the face and zoom
        # checks' own statuses — never a stamped PASS the
        # run did not produce. Every other layer is
        # reachable only on its pass, so its literal stands.
        "layers": {"validator": validator_status,
                   "layout": "PASS",
                   "geometry": "PASS", "word_sync": "PASS",
                   "assembly": "PASS",
                   "window_gates": "PASS", "stills_pack": "PASS",
                   "band_fit": "PASS",
                   "face_overlap": face_check["status"],
                   "face_stage": "PASS",
                   "zoom_framing": zoom_check["status"],
                   "endcard": "PASS",
                   "chart_plate_margin": "PASS",
                   "spec_parity": spec_parity_rec["status"],
                   "audio_denylist": audio_deny["state"]},
        "zoom_framing": zoom_check,
        # The record's own validator section (WS6/B2,
        # 2026-12-10): the violations behind an advisory
        # validator FAIL, so the consumer can cross-check
        # the marking's findings against the record itself
        # (lean_contract.validator_advisory_covers) the
        # way it already does for face_check/zoom_framing.
        # Empty on a validator PASS.
        "validator": {"status": validator_status,
                      "violations": validator_violations,
                      # WS3: structured findings (check_id
                      # + emitter-set kind) and the
                      # per-check verdicts, so the seal
                      # decides eligibility on kind and
                      # count equality, never text.
                      "findings": validator_findings,
                      "verdicts": (validator_doc or {})
                      .get("verdicts", {})},
        "endcard": endcard,
        "chart_plate_margin": chart_plate_margin_rec,
        "spec_parity": spec_parity_rec,
        "acoustic_onsets": (
            {"master_file": acoustic_master.name,
             "master_sha256": _master_sha,
             "silences_measured": len(silences),
             "reveals_checked": stats["acoustic_checked"]}
            if acoustic_master is not None else
            {"master_file": None, "master_sha256": None,
             "silences_measured": 0,
             "reveals_checked": 0}),
        "audio_denylist": audio_deny,
        "face_stage": face_stage,
        "probes": probes,
        "band_fit": band_fit,
        "face_check": face_check,
        "face_adjudications_sha256": face_adjudications_sha,
        "window_gates": wg["window_gates"],
        "asset_mix": mix,
        "asr_words_sha256": sha256_bytes(asr_raw),
        "asr_master_sha256": asr_binding["master_sha256"],
        "asr_binding": asr_binding["mode"],
        "asr_correction_log_sha256":
            asr_binding["correction_log_sha256"],
        "narration_sha256": (sha256_bytes(
            Path(a.narration).read_bytes()) if a.narration
            else None),
        "adjudications_sha256": adjudications_sha,
        "stills": stills_provenance(Path(a.stills_dir)),
        "receipt": receipt,
    }
    # Round-3 (amendment 2): for post-era packets (engaged
    # episode >= 15) the record also binds the claim
    # ledger and the banned-claims file the validator
    # actually consumed, so the Gate-4 chain carries their
    # hashes and a post-binding edit is visible at seal
    # time. Era-keyed on the engaged episode: pre-era
    # records (E14's included) keep their exact shape.
    _engaged_ep = _engaged_episode(shotlist)
    if _engaged_ep is not None and _engaged_ep >= 15:
        record["claims_sha256"] = (
            sha256_bytes(Path(_claims_p).read_bytes())
            if Path(_claims_p).is_file() else None)
        record["banned_sha256"] = (
            sha256_bytes(Path(_banned_p).read_bytes())
            if Path(_banned_p).is_file() else None)
        # The designations sidecar joins the same binding
        # (designated-mode value sets): the validator
        # consumed it to build the designated sets, so
        # its hash is part of the Gate-4 record and a
        # post-binding edit is visible at seal time.
        record["claim_designations_sha256"] = (
            sha256_bytes(Path(_desig_p).read_bytes())
            if Path(_desig_p).is_file() else None)
    # Lean release contract (2026-12-06): the advisory
    # section joins the record only when an advisory layer
    # actually reported — a run with no advisory findings
    # keeps the record's exact pre-contract shape. The
    # section is inside the self-hash (it is set before
    # seal_record), so it cannot be appended afterwards.
    if advisory_layers:
        record["advisory"] = {
            "contract": LEAN_RELEASE_CONTRACT,
            "layers": advisory_layers}
    # WS2: the run record's checks mirror this record's own
    # layers — absorb fills any layer the boundary notes
    # missed, so a successful run's log line carries the same
    # verdicts the seal record carries.
    recorder.absorb(record["layers"])
    # WS3: one verdict per owned registry id in the seal
    # record itself (this tool's + the validator's).
    # Red-team landed 1: structured-shape marker (legacy
    # stamp path is closed-episode history only) + the
    # packet binding release_check requires of every
    # verdict document (episode above, inputs hash over
    # the bound input hashes, tool commit from receipt).
    record["record_shape"] = lc.RECORD_SHAPE_STRUCTURED
    # Same definition as validate_shotlist's verdict
    # document: sha256(shotlist || pool || cues bytes).
    record["inputs_sha256"] = sha256_bytes(
        shotlist_raw
        + Path(a.pool).read_bytes()
        + Path(a.cues).read_bytes())
    record["tool_commit"] = git_commit
    record["check_verdicts"] = \
        recorder.owned_check_verdicts()
    record["check_not_run"] = recorder.check_not_run()
    seal_record(record)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    # K2a (W-01): the record is hash-bound (record_sha256 over
    # its canonical encoding) — write the exact bytes, never
    # a text stream that could translate them.
    out_p.write_bytes(
        (json.dumps(record, indent=1) + "\n").encode("utf-8"))
    print(f"preflight record -> {out_p} "
          f"({len(probes)} probes bound; shotlist "
          f"{record['shotlist_sha256'][:12]}…)")
    if advisory_layers:
        print("preflight: ADVISORY layers recorded under "
              "the lean release contract (2026-12-06): "
              + ", ".join(
                  f"{name}="
                  f"{record['layers'][name]} "
                  f"({len(m['findings'])} finding(s))"
                  for name, m in sorted(
                      advisory_layers.items()))
              + " — reported, not blocking")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
