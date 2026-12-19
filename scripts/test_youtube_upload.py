import base64
import hashlib
import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "youtube_upload",
    Path(__file__).resolve().parents[1] / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python" / "youtube_upload.py",
)
up = importlib.util.module_from_spec(spec)
spec.loader.exec_module(up)
try:
    from scripts.test_episode_state import typed_line_checklist
except ImportError:  # direct-file invocation
    from test_episode_state import typed_line_checklist

PACKAGE = """# Episode — Publication Package

## 1. Title options

1. **★ Recommended — "The Only Time America Paid Off Its Entire National Debt"**
   Angle: the impossible zero.
2. **"America Had a $17.9 Million Surplus. Then the Banks Broke."**
   Angle: the surplus.
3. **"When the Government Demanded Gold — and Paper Money Collapsed"**
   Angle: gold.

---

## 2. Thumbnail concepts

### Thumbnail 1
- **On-image text:** `DEBT: ZERO`

---

## 3. Video description (ready to paste)

In January 1835 the United States paid off its interest-bearing national debt.

**Chapters**
0:00 The day America paid off its debt
1:01 What "paid off" really meant

**Sources**
- Treasury: https://example.org/source

**Suggested tags:** Panic of 1837 · national debt · Andrew Jackson

**Suggested pinned comment:** Which explanation convinces you?

---

## 4. Package notes
"""


class PackageTests(unittest.TestCase):
    def test_recommended_title_is_default(self):
        meta = up.parse_publication_package(PACKAGE)
        self.assertEqual(meta["title"], "The Only Time America Paid Off Its Entire National Debt")

    def test_title_override(self):
        meta = up.parse_publication_package(PACKAGE, title_number=3)
        self.assertEqual(meta["title"], "When the Government Demanded Gold — and Paper Money Collapsed")

    def test_unknown_title_number_rejected(self):
        with self.assertRaisesRegex(up.UploadError, "title number"):
            up.parse_publication_package(PACKAGE, title_number=9)

    def test_description_excludes_tags_and_notes(self):
        meta = up.parse_publication_package(PACKAGE)
        self.assertIn("Chapters", meta["description"])
        self.assertIn("0:00 The day America paid off its debt", meta["description"])
        self.assertNotIn("Suggested tags", meta["description"])
        self.assertNotIn("Package notes", meta["description"])

    def test_tags_parsed(self):
        meta = up.parse_publication_package(PACKAGE)
        self.assertEqual(meta["tags"], ["Panic of 1837", "national debt", "Andrew Jackson"])

    def test_missing_titles_rejected(self):
        with self.assertRaisesRegex(up.UploadError, "no title"):
            up.parse_publication_package("## 3. Video description\n\ntext\n")


class PrivacyGuardTests(unittest.TestCase):
    def setUp(self):
        self.meta = up.parse_publication_package(PACKAGE)

    def test_body_is_always_private(self):
        body = up.build_video_body(self.meta)
        self.assertEqual(body["status"]["privacyStatus"], "private")
        self.assertEqual(body["snippet"]["categoryId"], "27")

    def test_body_sets_english_language_defaults(self):
        body = up.build_video_body(self.meta)
        self.assertEqual(body["snippet"]["defaultLanguage"], "en")
        self.assertEqual(body["snippet"]["defaultAudioLanguage"], "en")

    def test_tampered_body_refused(self):
        body = up.build_video_body(self.meta)
        body["status"]["privacyStatus"] = "public"
        with self.assertRaisesRegex(up.UploadError, "refusing"):
            up.assert_private(body)

    def test_upload_refuses_tampered_body_before_any_request(self):
        body = up.build_video_body(self.meta)
        body["status"]["privacyStatus"] = "unlisted"

        def forbidden(*a, **k):  # pragma: no cover - must never run
            raise AssertionError("http called despite the privacy guard")

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"x" * 10)
            with self.assertRaisesRegex(up.UploadError, "refusing"):
                up.resumable_upload("token", body, video, http=forbidden)


class PublishAtTests(unittest.TestCase):
    """Scheduling after the v2.11 Batch 10 split (CE-B10-1): publishAt is
    a visibility change, so it never rides the insert body — there is no
    parameter for it there. It is validated and carried only by the
    visibility-change call (videos.update), where the body still says
    private and YouTube does the flipping (owner rule, 2026-11-19)."""

    def setUp(self):
        self.meta = up.parse_publication_package(PACKAGE)

    def test_no_publish_at_by_default(self):
        body = up.build_video_body(self.meta)
        self.assertNotIn("publishAt", body["status"])

    def test_insert_body_has_no_publish_at_parameter(self):
        with self.assertRaises(TypeError):
            up.build_video_body(self.meta, publish_at="2026-11-19T21:00:00Z")

    def test_malformed_publish_at_refused(self):
        def forbidden(*a, **k):  # pragma: no cover - must never run
            raise AssertionError("http called despite the refusal")

        for bad in ("2026-11-19 21:00:00", "19/11/2026", "2026-13-40T99:99:99Z",
                    "2026-11-19T21:00:00+01:00", ""):
            with self.assertRaisesRegex(up.UploadError, "publishAt"):
                up._update_video_status_call("token", "VID9", publish_at=bad,
                                       http=forbidden)

    def test_publish_at_reaches_update_body(self):
        sent = {}

        def fake_http(method, url, headers=None, body=None):
            sent["method"] = method
            sent["url"] = url
            sent.update(json.loads(body))
            return 200, {}, json.dumps({"id": "VID9"}).encode()

        up._update_video_status_call("token", "VID9",
                               publish_at="2026-11-19T21:00:00Z",
                               http=fake_http)
        self.assertEqual(sent["method"], "PUT")
        self.assertIn("/videos?part=status", sent["url"])
        self.assertEqual(sent["id"], "VID9")
        self.assertEqual(sent["status"]["publishAt"], "2026-11-19T21:00:00Z")
        self.assertEqual(sent["status"]["privacyStatus"], "private")


class OAuthHelperTests(unittest.TestCase):
    def test_extract_code_from_url(self):
        url = "http://127.0.0.1:8765/?code=4/0AbCdEf&scope=https://www.googleapis.com/auth/youtube.upload"
        self.assertEqual(up.extract_code(url), "4/0AbCdEf")

    def test_extract_bare_code(self):
        self.assertEqual(up.extract_code(" 4/0AbCdEf "), "4/0AbCdEf")

    def test_auth_url_requests_offline_consent_and_both_scopes(self):
        url = up.build_auth_url({"client_id": "cid", "client_secret": "sec"})
        self.assertIn("access_type=offline", url)
        self.assertIn("prompt=consent+select_account", url)
        self.assertIn("youtube.upload", url)
        self.assertIn("youtube.force-ssl", url)


class ResumableTests(unittest.TestCase):
    def test_range_offset(self):
        self.assertEqual(up.parse_range_offset("bytes=0-99"), 100)
        self.assertEqual(up.parse_range_offset(None), 0)
        with self.assertRaisesRegex(up.UploadError, "Range"):
            up.parse_range_offset("items=0-9")

    def test_direct_calls_without_gate_proof_refuse(self):
        # WS4: the upload-driver bypass is closed — the
        # public upload/visibility calls refuse without the
        # gated compositions' proof, before any request.
        def forbidden(*a, **k):
            raise AssertionError("http called despite the gate")

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"0123456789")
            body = up.build_video_body(
                up.parse_publication_package(PACKAGE))
            with self.assertRaisesRegex(
                    up.UploadError, "gated route"):
                up.resumable_upload("token", body, video,
                                    http=forbidden)
            with self.assertRaisesRegex(
                    up.UploadError, "gated route"):
                up.update_video_status(
                    "token", "VID9", privacy_status="public",
                    http=forbidden)
            # A constructed proof is a forgery and
            # refuses at construction (seventh verdict I).
            with self.assertRaisesRegex(
                    up.UploadError, "forgery"):
                up._GateProof("upload", "0" * 64)
            with self.assertRaisesRegex(
                    up.UploadError, "forgery"):
                up._GateProof("visibility", "OTHER")

    def test_full_flow_with_resume(self):
        calls = []
        state = {"received": 0}

        def fake_http(method, url, headers=None, body=None):
            calls.append((method, url, headers or {}, body))
            if url.endswith("part=snippet,status"):
                return 200, {"location": "https://upload.example/session"}, b""
            content_range = (headers or {}).get("Content-Range", "")
            if content_range.startswith("bytes 0-"):
                # server kept only the first 4 bytes of the chunk
                state["received"] = 4
                return 308, {"range": "bytes=0-3"}, b""
            return 200, {}, json.dumps({"id": "VID123"}).encode()

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"0123456789")
            body = up.build_video_body(up.parse_publication_package(PACKAGE))
            video_id = up._resumable_upload_stream("token", body, video, http=fake_http)
        self.assertEqual(video_id, "VID123")
        sent = json.loads(calls[0][3])
        self.assertEqual(sent["status"]["privacyStatus"], "private")
        ranges = [c[2].get("Content-Range", "") for c in calls]
        self.assertIn("bytes 4-9/10", ranges)
        # the standard flow never sends a zero-length request (no status query)
        self.assertTrue(all(c[3] for c in calls))

    def test_mid_chunk_transport_failure_resyncs(self):
        ranges = []
        state = {"failed_once": False}

        def fake_http(method, url, headers=None, body=None):
            if url.endswith("part=snippet,status"):
                return 200, {"location": "https://upload.example/session"}, b""
            content_range = (headers or {}).get("Content-Range", "")
            ranges.append(content_range)
            if content_range == "bytes 0-9/10" and not state["failed_once"]:
                state["failed_once"] = True
                raise ConnectionResetError("connection dropped mid-chunk")
            if content_range == "bytes 0-9/10":
                # the re-sent range answers with what the server actually kept
                return 308, {"range": "bytes=0-3"}, b""
            return 200, {}, json.dumps({"id": "VID7"}).encode()

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"0123456789")
            body = up.build_video_body(up.parse_publication_package(PACKAGE))
            video_id = up._resumable_upload_stream("token", body, video, http=fake_http)
        self.assertEqual(video_id, "VID7")
        self.assertEqual(ranges, ["bytes 0-9/10", "bytes 0-9/10", "bytes 4-9/10"])

    def test_transport_failures_are_bounded(self):
        attempts = {"put": 0}

        def fake_http(method, url, headers=None, body=None):
            if url.endswith("part=snippet,status"):
                return 200, {"location": "https://upload.example/session"}, b""
            attempts["put"] += 1
            raise ConnectionResetError("endpoint down")

        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"0123456789")
            body = up.build_video_body(up.parse_publication_package(PACKAGE))
            with self.assertRaisesRegex(up.UploadError, "failed"):
                up._resumable_upload_stream("token", body, video, http=fake_http)
        self.assertEqual(attempts["put"], up.MAX_CHUNK_TRANSPORT_FAILURES + 1)


class _FakeResponse:
    status = 200

    def read(self):
        return b"{}"

    def getheaders(self):
        return []


class ProxyTests(unittest.TestCase):
    """http_request must honor the standard *_proxy environment via CONNECT
    tunneling (the sandbox egress proxy), exactly like urllib already does
    for the GitHub/token paths."""

    URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable"

    def _run(self, env):
        created = {}

        class FakeConnection:
            def __init__(self, host, port=None, timeout=None):
                created["connect"] = (host, port)
                created["tunnel"] = None
                created["request"] = None

            def set_tunnel(self, host, port=None, headers=None):
                created["tunnel"] = (host, port, headers or {})

            def request(self, method, target, body=None, headers=None):
                created["request"] = (method, target)

            def getresponse(self):
                return _FakeResponse()

            def close(self):
                pass

        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(up.http.client, "HTTPSConnection", FakeConnection):
            status, _, _ = up.http_request("POST", self.URL, {}, b"{}")
        self.assertEqual(status, 200)
        return created

    def test_direct_connection_without_proxy_env(self):
        created = self._run({})
        self.assertEqual(created["connect"], ("www.googleapis.com", 443))
        self.assertIsNone(created["tunnel"])

    def test_connect_tunnel_with_proxy_auth(self):
        created = self._run({"https_proxy": "http://user:pass@proxy.example:3128"})
        self.assertEqual(created["connect"], ("proxy.example", 3128))
        host, port, headers = created["tunnel"]
        self.assertEqual((host, port), ("www.googleapis.com", 443))
        expected = "Basic " + base64.b64encode(b"user:pass").decode()
        self.assertEqual(headers.get("Proxy-Authorization"), expected)
        # credentials travel only on the CONNECT, never in the origin request
        self.assertNotIn("pass", created["request"][1])

    def test_no_proxy_bypasses_proxy(self):
        created = self._run({"https_proxy": "http://proxy.example:3128",
                             "no_proxy": "www.googleapis.com"})
        self.assertEqual(created["connect"], ("www.googleapis.com", 443))
        self.assertIsNone(created["tunnel"])

    def test_all_proxy_fallback_without_auth(self):
        created = self._run({"all_proxy": "http://proxy.example:3128"})
        self.assertEqual(created["connect"], ("proxy.example", 3128))
        self.assertEqual(created["tunnel"][2], {})

    def test_schemeless_proxy_value(self):
        parts = up.urllib.parse.urlsplit(self.URL)
        with mock.patch.dict(os.environ, {"https_proxy": "proxy.example:3128"}, clear=True):
            self.assertEqual(up._proxy_for(parts), ("proxy.example", 3128, None))

    def test_https_scheme_proxy_refused(self):
        with self.assertRaisesRegex(up.UploadError, "unsupported proxy scheme"):
            self._run({"https_proxy": "https://proxy.example:3128"})


class CaptionTests(unittest.TestCase):
    def test_multipart_contains_metadata_and_srt(self):
        boundary, body = up.build_caption_multipart("VID123", b"1\n00:00:00,000 --> 00:00:01,000\nHi\n")
        self.assertIn(b'"videoId": "VID123"', body)
        self.assertIn(b'"isDraft": false', body)
        self.assertIn(b"Hi", body)
        self.assertTrue(body.endswith(f"--{boundary}--\r\n".encode()))

    def test_alignment_spoken_stream_header_and_headings(self):
        # E18 (2026-12-11): narration.md carries header
        # notes + markdown headings; alignment token spans
        # overlap. The reader must return exactly the
        # spoken stream with one time per spoken word.
        na_spec = importlib.util.spec_from_file_location(
            "narration_alignment",
            Path(__file__).resolve().parents[1]
            / "TOOLCHAIN" / "FROZEN_FORMAT_V1" / "tools"
            / "narration_alignment.py")
        na = importlib.util.module_from_spec(na_spec)
        na_spec.loader.exec_module(na)
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            narration = ("# Episode 99 — Fixture\n\n"
                         "Header notes nobody speaks.\n\n"
                         "## Exhibit\n\n"
                         "Congress's changed terms hurt holders.\n")
            (d / "narration.md").write_text(narration)
            spoken = "Congress's changed terms hurt holders."
            atoms = [{"word": w, "start": i * 0.5,
                      "end": i * 0.5 + 0.5}
                     for i, w in enumerate(spoken.split())]
            artifact = na.seal(na.build_alignment(
                narration.encode(),
                json.dumps({"words": atoms}).encode()))
            align = d / "alignment.json"
            align.write_text(json.dumps(artifact))
            sys.path.insert(0, str(
                Path(__file__).resolve().parents[1]
                / "TOOLCHAIN" / "SYSTEM" / "scripts"
                / "python"))
            import episode_state as E
            state = {"schema": E.SCHEMA,
                     "episode": "e99-fixture",
                     "stages": {
                "text_lock": {"artifact": "narration.md"},
                "voice": {"checks": {
                    "narration_alignment": {
                        "sha256": hashlib.sha256(
                            align.read_bytes()
                        ).hexdigest()}}}}}
            state["state_sha256"] = E._seal(state)
            (d / "episode-state.json").write_text(
                json.dumps(state))
            text, word_times, _ = up._load_alignment(
                align, d / "episode-state.json")
            self.assertEqual(text, spoken)
            self.assertEqual(len(word_times),
                             len(spoken.split()))


def _srt_bytes(cues):
    out = []
    for i, text in enumerate(cues, 1):
        out.append(f"{i}\n00:00:{i:02d},000 --> 00:00:{i:02d},500\n{text}\n")
    return ("\n".join(out)).encode()


class BoundaryTests(unittest.TestCase):
    """Upload-boundary verification (audit 2026-11-22, finding 1 +
    items I/J): channel binding, the daily slot, the state record,
    rights status, repair visibility, caption read-back."""

    def setUp(self):
        # v2.12 item 2: the seal is the module clock (C2,
        # Batch 15), so this fixture pins that clock to a
        # fixed governed instant — 2026-11-25T12:00Z, after
        # every cutoff — and build_record declares that same
        # date. The Batch 15 W-BF backfill apparatus is gone:
        # the declared dates are no longer compared against
        # the wall clock, so the records are never backfills
        # and no register row is consulted. (The wall-clock
        # comparison is what kept these tests red from
        # 2026-11-28: each day widened the declared-vs-seal
        # gap the backfill rule measures.)
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                               / "TOOLCHAIN/SYSTEM/scripts/python"))
        import episode_state as E
        self._old_sentinel = os.environ.get(E.TEST_SENTINEL_ENV)
        os.environ[E.TEST_SENTINEL_ENV] = "1"
        # Hermetic catalogue (audit fix 2026-12-10): fixtures
        # must not inherit the real E18 production marking.
        self._cat_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._cat_tmp.cleanup)
        cat = Path(self._cat_tmp.name) / "series-catalogue.json"
        cat.write_text(json.dumps({"published": [], "queue": [
            {"topic": "Fixture Topic",
             "card_title": "FIXTURE"}]}), encoding="utf-8")
        self._old_catalogue = os.environ.get(E.CATALOGUE_ENV)
        os.environ[E.CATALOGUE_ENV] = str(cat)
        self._prev_clock = E._set_clock_for_tests(
            lambda: datetime(2026, 11, 25, 12, 0,
                             tzinfo=timezone.utc))
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        import episode_state as E
        E._set_clock_for_tests(self._prev_clock)
        if self._old_sentinel is None:
            os.environ.pop(E.TEST_SENTINEL_ENV, None)
        else:
            os.environ[E.TEST_SENTINEL_ENV] = self._old_sentinel
        if self._old_catalogue is None:
            os.environ.pop(E.CATALOGUE_ENV, None)
        else:
            os.environ[E.CATALOGUE_ENV] = self._old_catalogue

    def fake_api(self, channel_id=None, publish_ats=(), track_kind="standard",
                 served_cues=("One.", "Two.")):
        channel_id = up.EXPECTED_CHANNEL_ID if channel_id is None else channel_id

        def http(method, url, headers=None, body=None):
            if "/channels?part=id" in url:
                payload = {"items": [{"id": channel_id}]}
            elif "/channels?part=contentDetails" in url:
                payload = {"items": [{"contentDetails": {
                    "relatedPlaylists": {"uploads": "PL1"}}}]}
            elif "/playlistItems" in url:
                payload = {"items": [{"contentDetails": {"videoId": "V1"}}]}
            elif "/videos?part=status" in url:
                payload = {"items": [{"status": {"publishAt": p}}
                                     for p in publish_ats]}
            elif "/captions?part=snippet" in url:
                payload = {"items": [{"id": "T1", "snippet": {
                    "language": "en", "trackKind": track_kind}}]}
            elif "/captions/T1" in url:
                return 200, {}, _srt_bytes(served_cues)
            else:  # pragma: no cover - unexpected call
                raise AssertionError("unexpected URL: " + url)
            return 200, {}, json.dumps(payload).encode()

        return http

    def test_channel_binding_ok(self):
        self.assertEqual(up.verify_channel("t", http=self.fake_api()),
                         up.EXPECTED_CHANNEL_ID)

    def test_wrong_channel_refused(self):
        with self.assertRaisesRegex(up.UploadError, "not Time And Ledger"):
            up.verify_channel("t", http=self.fake_api(
                channel_id="UCxLUSU0MscxJirp2z3-7a_w"))

    def test_slot_free_at_1600_et_passes(self):
        up.validate_publish_slot("2026-11-24T21:00:00Z", [])

    def test_slot_wrong_local_time_refused(self):
        with self.assertRaisesRegex(up.UploadError, "not 16:00"):
            up.validate_publish_slot("2026-11-24T20:00:00Z", [])

    def test_slot_taken_refused(self):
        with self.assertRaisesRegex(up.UploadError, "already held"):
            up.validate_publish_slot(
                "2026-11-24T21:00:00Z", ["2026-11-24T21:00:00Z"])

    def test_scheduled_publish_ats_collected(self):
        found = up._scheduled_publish_ats(
            "t", self.fake_api(publish_ats=["2026-11-24T21:00:00Z"]))
        self.assertEqual(found, ["2026-11-24T21:00:00Z"])

    # -- state record -------------------------------------------------

    def build_record(self, tmp, repairs=3, package=None):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                               / "TOOLCHAIN/SYSTEM/scripts/python"))
        import episode_state as E

        def attest(stage):
            # Era deletion: zero attestation rules block.
            return []

        base = Path(tmp) / 'e19-fixture'
        base.mkdir(exist_ok=True)
        files = {"topic": "plan.md", "comparison": "comparison.md",
                 "text_lock": "lock.json", "voice": "voice.md",
                 "scene_sample": "scene-sample-record.json",
                 "full_render": "full-render-record.json",
                 "final_package": "package.json"}
        for name in files.values():
            (base / name).write_bytes((name + "-bytes").encode())
        # The deliverable film itself, and the render-record
        # document the sealed full_render entry binds:
        # B17-3 (INV-2) — the entry binds the document, never
        # the MP4; the MP4's hash lives inside it as
        # deliverable.sha256 (the shape E3–E5/E7/E8's sealed
        # records carry).
        (base / "full.mp4").write_bytes(b"full.mp4-bytes")
        (base / "full-render-record.json").write_text(json.dumps({
            "deliverable": {"file": "full.mp4",
                            "sha256": self.VIDEO_SHA256}}))
        if package is not None:
            (base / "package.json").write_text(json.dumps(package))
        # v2.11 Batch 15 migration (CE-B15-B1): the records
        # below are GOVERNED (module-clock seal), so the
        # builder carries the governed chain's kit — the
        # same one test_v211_batch10's build_state uses:
        # clean-prose lock artifact, role-checked text_lock
        # evidence, a real TTS journal + sealed narration
        # alignment for voice, cold/stills/preflight
        # records for the render stages. The declared date
        # is the pinned fixture date (2026-11-25, setUp), so
        # the seal and the declaration agree.
        def _sha(p):
            return hashlib.sha256(Path(p).read_bytes()).hexdigest()

        (base / "lock.json").write_bytes(
            b"The bank organized the silver pool. "
            b"The window stayed shut.\n")
        (base / "claim-ledger.csv").write_text(
            "id,claim\nC1,The bank organized the silver pool.\n")
        (base / "review.md").write_text(
            "Independent review\n\n"
            "C1 — PASS: matches the ledger.\nOVERALL: PASS\n")
        (base / "quotes-plan.json").write_text("[]\n")
        evidence = {"claim_ledger": "claim-ledger.csv",
                    "independent_review": "review.md",
                    "quotes_plan": "quotes-plan.json",
                    "reviewer": "test"}
        # Era deletion family 3: one planned main take
        # (single-take always); each repair stands on a
        # DEFECTIVE-DISCARDED adjudication of the take it
        # replaces, the final repair ACCEPTED.
        takes = [(1, "main")] + [
            (1, f"r{i + 1}") for i in range(repairs)]
        rows = [{"part": 1, "take": "main",
                 "status": "DISPATCH",
                 "model": "gemini-3.8-flash-tts",
                 "voice": "Charon",
                 "style": "Investigative, conversational"}]
        rows += [{"seq": i, "status": "OK", "part": part,
                 "take": take, "text_sha256": "x"}
                for i, (part, take) in enumerate(takes, start=1)]
        replaced = ["main"] + [f"r{i + 1}"
                               for i in range(repairs - 1)]
        rows += [{"part": 1, "status": "DEFECTIVE-DISCARDED",
                   "take": t}
                 for t in replaced] if repairs else []
        if repairs:
            rows.append({"part": 1, "status": "ACCEPTED",
                         "take": f"r{repairs}"})
        (base / "tts-journal.jsonl").write_text("".join(
            json.dumps(row) + "\n" for row in rows))
        (base / "voice.md").write_text("".join(
            f"## Repair {i + 1}\n\n**Defect proof.** "
            f"Take defective.\n\n**Post-repair "
            f"verification.** Verified.\n\n"
            for i in range(repairs)) or "voice-bytes\n")
        na_spec = importlib.util.spec_from_file_location(
            "narration_alignment",
            Path(__file__).resolve().parents[1] / "TOOLCHAIN"
            / "FROZEN_FORMAT_V1" / "tools"
            / "narration_alignment.py")
        na = importlib.util.module_from_spec(na_spec)
        na_spec.loader.exec_module(na)
        lock_bytes = (base / "lock.json").read_bytes()
        words = lock_bytes.decode().replace(".", " ").split()
        asr = json.dumps({"words": [
            {"word": w, "start": i * 0.4, "end": i * 0.4 + 0.35}
            for i, w in enumerate(words)]}).encode()
        (base / "alignment.json").write_text(json.dumps(na.seal(
            na.build_alignment(lock_bytes, asr))))
        voice_checks = {
            "synthesis_requests": 1, "repair_requests": repairs,
            "repair_log": {"artifact": "voice.md",
                           "sha256": _sha(base / "voice.md")},
            "tts_journal": {"artifact": "tts-journal.jsonl",
                            "sha256": _sha(base
                                           / "tts-journal.jsonl")},
            "narration_alignment": {
                "artifact": "alignment.json",
                "sha256": _sha(base / "alignment.json")}}
        # Era deletion family 3: D12 measured for every
        # open scene_sample — bind real 960x540/30fps/60s
        # samples + completion manifest (cues hash matches
        # the fixture preflight below).
        global _D12_SAMPLES_BYTES
        try:
            raw = _D12_SAMPLES_BYTES
        except NameError:
            import subprocess
            with tempfile.TemporaryDirectory() as _tmp:
                _out = Path(_tmp) / "samples.mp4"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-f",
                     "lavfi", "-i",
                     "color=c=black:s=960x540:r=30:d=60",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-crf", "51", "-pix_fmt", "yuv420p",
                     str(_out)], check=True)
                raw = _out.read_bytes()
            _D12_SAMPLES_BYTES = raw
        (base / "samples.mp4").write_bytes(raw)
        _ssha = hashlib.sha256(raw).hexdigest()
        _windows = [{"label": "beginning", "start_s": 0.0,
                     "end_s": 20.0},
                    {"label": "middle", "start_s": 288.81,
                     "end_s": 308.81},
                    {"label": "end", "start_s": 577.62,
                     "end_s": 597.62}]
        _manifest = {
            "schema": "timeledger.samples-completion-"
                      "manifest.v1",
            "episode_duration_s": 597.62,
            "inputs": {"cues": {
                "sha256": "0" * 64,
                "spans": [
                    {"span_start": 0.0, "span_end": 100.0},
                    {"span_start": 100.0,
                     "span_end": 288.81},
                    {"span_start": 288.81,
                     "span_end": 308.81},
                    {"span_start": 308.81,
                     "span_end": 597.62}]}},
            "windows": _windows,
            "outputs": {"samples": {"sha256": _ssha}}}
        _mraw = json.dumps(_manifest).encode()
        (base / "samples-manifest.json").write_bytes(_mraw)
        (base / "scene-sample-record.json").write_text(
            json.dumps({"deliverable": {
                "file": "samples.mp4", "sha256": _ssha,
                "resolution": "960x540", "fps": 30,
                "frames": 1800, "duration_s": 60.0,
                "episode_duration_s": 597.62,
                "excerpts": [{"start_s": w["start_s"],
                              "end_s": w["end_s"]}
                             for w in _windows],
                "completion_manifest": {
                    "file": "samples-manifest.json",
                    "sha256": hashlib.sha256(
                        _mraw).hexdigest()}}}),
            encoding="utf-8")
        # Era deletion family 4: catalogue marking +
        # current-writer preflight (receipt/face/rootfix/
        # audio), factual pass, final-gates run record.
        catalogue = base / "series-catalogue.json"
        _cat_doc = {"published": [], "queue": [
            {"topic": "Fixture Topic",
             "card_title": "FIXTURE"}]}
        _marked = E._catalogue_check().start_production(
            json.loads(json.dumps(_cat_doc)), "Fixture Topic")
        catalogue.write_text(
            json.dumps(_marked, indent=1, ensure_ascii=False)
            + "\n")
        os.environ[E.TEST_SENTINEL_ENV] = "1"
        os.environ[E.CATALOGUE_ENV] = str(catalogue)
        shotlist = {"fps": 30, "shots": [{
            "shot_id": "T_01", "template": "KineticStatement",
            "start_s": 0.0, "end_s": 8.0,
            "start": 0.0, "end": 8.0,
            "props": {"mode": "words", "cues": ["c1"]},
            "words": [{"text": "Gold", "at": 0.5},
                      {"text": "held", "at": 1.0},
                      {"text": "fast", "at": 1.5}]}]}
        manifest = {"shots": [{
            "shot_id": "T_01", "template": "KineticStatement",
            "frames": {"from": 0, "to": 240},
            "elements": [{
                "kind": "text", "role": "statement",
                "id": "t1", "text": "Gold held fast",
                "wordTimes": [{"w": "Gold", "at": 0.5},
                              {"w": "held", "at": 1.0},
                              {"w": "fast", "at": 1.5}],
                "frames": {"from": 15, "to": 240},
                "revealStart": 15, "revealEnd": 45,
                "holdTo": 240, "wordCount": 3,
                "geometry": {"x": 100, "y": 100, "w": 800,
                             "h": 60, "fontSize": 40},
                "window": {"reveal": [0.5, 1.5],
                           "out": 8.0}}]}]}
        (base / "shotlist.json").write_text(json.dumps(shotlist))
        (base / "manifest.json").write_text(json.dumps(manifest))
        (base / "pool.json").write_text(json.dumps(
            {"assets": {"doc1": {
                "license": "PD",
                "license_provenance":
                    "https://www.loc.gov/item/456/"}},
             "arkivism_searched": "Y"}))
        sys.path.insert(0, str(E._frozen_tools_dir()))
        import window_gates as _wg
        _limits = json.loads(
            (E._frozen_src_dir() / "limits.json").read_text())
        _gates = _wg.compute(shotlist, manifest,
                             _limits)["window_gates"]
        preflight = {
            "tool": "still_preflight.py",
            "created": "2026-11-25T12:00:00+00:00", "fps": 30,
            "pack_dir": "stills-pack", "stills_dir": "stills",
            "shotlist_sha256": _sha(base / "shotlist.json"),
            "manifest_sha256": _sha(base / "manifest.json"),
            "pool_sha256": _sha(base / "pool.json"),
            "adjudications_sha256": "0" * 64,
            "asr_words_sha256": "0" * 64,
            "cues_sha256": "0" * 64,
            "pack_sha256": "0" * 64,
            "probes": [], "stills": {},
            "layers": {name: "PASS" for name in (
                "geometry", "layout", "stills_pack",
                "validator", "window_gates", "word_sync",
                "assembly", "band_fit", "zoom_framing",
                "endcard", "audio_denylist", "face_overlap")},
            "face_check": {"status": "PASS", "shots": []},
            "manifest_540p_sha256": _sha(base / "manifest.json"),
            "narration_sha256": _sha(base / "lock.json"),
            "zoom_framing": {"status": "PASS",
                             "shots": [{"state": "PASS"}]},
            "endcard": {"status": "PASS",
                        "cards": [{"state": "PASS"}],
                        "catalogue_sha256": _sha(catalogue)},
            "receipt": {
                "exit_status": "complete",
                "git": {"dirty": False},
                "config_sha256": hashlib.sha256(
                    (E._frozen_src_dir() / "limits.json")
                    .read_bytes()).hexdigest(),
                "tools": {
                    name: hashlib.sha256(
                        E._resolve_receipt_tool(
                            E._frozen_tools_dir(),
                            E._frozen_src_dir(), name)
                        .read_bytes()).hexdigest()
                    for name in
                    E.D6_GATE_MANIFEST["receipt_tools"]
                    + ("face_overlap.py",)
                    + tuple(t for _, t in
                            E.ROOTFIX_LAYER_TOOLS)}},
            "window_gates": _gates,
            "asset_mix": {"text_flat_pct": 0.0}}
        preflight["record_sha256"] = hashlib.sha256(
            (json.dumps(preflight, sort_keys=True, indent=2)
             + "\n").encode()).hexdigest()
        (base / "preflight-record.json").write_text(
            json.dumps(preflight, indent=2) + "\n")
        # Final-gates run record, signed by the real
        # recorder with a throwaway key.
        _key = base / "throwaway-seal-key.txt"
        _key.write_text("youtube-fixture-key\n")
        os.environ["TAL_SEAL_HMAC_KEY_FILE"] = str(_key)
        _tools = E._frozen_tools_dir()
        _rc_spec = importlib.util.spec_from_file_location(
            "render_chunks", _tools / "render_chunks.py")
        _rc = importlib.util.module_from_spec(_rc_spec)
        _rc_spec.loader.exec_module(_rc)
        _checker_sha = hashlib.sha256(
            (_tools / "check_render.py").read_bytes()).hexdigest()
        _rc.record_gate_outcomes(base / "run-record.json", [{
            "gate": "final_gates",
            "check_id": "final_gates:final", "section": "",
            "outcome": "PASS",
            "file_sha256": self.VIDEO_SHA256,
            "spec_sha256": E._in_force_spec_sha256()}, {
            "gate": "check_render",
            "check_id": "check_render:checker", "section": "",
            "outcome": "PASS", "checker_sha256": _checker_sha,
            "film_sha256": self.VIDEO_SHA256,
            "detail": "checker identity bound (fixture)"}])
        (base / "full-render-record.json").write_text(
            json.dumps({
                "deliverable": {"file": "full.mp4",
                                "sha256": self.VIDEO_SHA256},
                "gate_outcomes": [{
                    "gate": "determinism_check",
                    "check_id": "spot-check",
                    "outcome": "PASS", "probes_compared": 3}],
                "run_record": {
                    "artifact": "run-record.json",
                    "sha256": _sha(base / "run-record.json")}}))
        (base / "triage.md").write_text(
            "Triage\n\n- Finding one — ACCEPTED: fixed in "
            "the stills.\n")
        # Era deletion family 5: structured F7 triage
        # binds every open entry; comparison evidence
        # (typed transcript + comments) binds every
        # open comparison seal.
        _triage = {"schema": 1,
                   "film_sha256": self.VIDEO_SHA256,
                   "findings": [{"id": "F1",
                                 "disposition": "REJECTED",
                                 "evidence": "frame evidence"}]}
        (base / "cold-review-triage.json").write_text(
            json.dumps(_triage) + "\n")
        (base / "transcripts").mkdir(exist_ok=True)
        (base / "transcripts" / "competitor1.txt").write_text(
            "transcript of competitor1\n")
        (base / "transcripts" / "manifest.json").write_text(
            json.dumps({"items": [{
                "type": "transcript",
                "file": "competitor1.txt",
                "origin": "agent_fetched",
                "method": "yt-dlp captions",
                "date": "2026-11-25",
                "sha256": _sha(base / "transcripts"
                               / "competitor1.txt")}]}))
        (base / "comments.json").write_text(json.dumps(
            {"comments": [{"text": "why?"}]}))
        (base / "stills-pack.json").write_text("{}\n")

        def review(artifact_name):
            return {"file_sha256": _sha(base / artifact_name),
                    "routes": ["independent-route"],
                    "triage_ref": "cold-review-triage.json",
                    "triage_sha256": _sha(
                        base / "cold-review-triage.json")}

        def stills():
            return {"pack_ref": "stills-pack.json",
                    "pack_sha256": _sha(base / "stills-pack.json"),
                    "routes": ["gemini-web"],
                    "triage_ref": "triage.md",
                    "triage_sha256": _sha(base / "triage.md"),
                    "muted_probe": {"questions": 2, "results": [
                        {"qid": "Q-G5", "verdict": "match"},
                        {"qid": "Q-G4", "verdict": "mismatch",
                         "note": "triage note"}]}}
        state = base / "episode-state.json"
        for stage in E.STAGES:
            kw = {"attestations": attest(stage)}
            stub = {"artifact": files[stage],
                    "sha256": _sha(base / files[stage]),
                    "date": "2026-11-25"}
            ticks = typed_line_checklist(
                base, stage, stub, day="2026-11-25")
            def bind(name):
                return {"status": "done", "evidence": {
                    "artifact": name,
                    "sha256": _sha(base / name)}}
            if stage == "topic":
                kw["demand_evidence"] = stub[
                    "demand_evidence"]
            if stage == "comparison":
                kw["comparison_evidence"] = stub[
                    "comparison_evidence"]
            if stage == "text_lock":
                kw["claim_verification"] = stub[
                    "claim_verification"]
                ticks["quotes_verified"] = bind(
                    "quotes-plan.json")
            if stage == "voice":
                ticks["narration_two_part"] = bind(
                    "tts-journal.jsonl")
                ticks["alignment_checked"] = bind(
                    "alignment.json")
            if stage == "scene_sample":
                ticks["images_licences"] = bind("pool.json")
                ticks["scenes_built"] = bind(
                    "preflight-record.json")
                ticks["sample_built"] = bind(
                    "samples-manifest.json")
                ticks["factual_pass"] = bind("triage.md")
            if stage == "full_render":
                ticks["render_complete"] = bind(
                    "full-render-record.json")
                ticks["final_checks"] = bind(
                    "run-record.json")
                ticks["cold_review"] = bind(
                    "cold-review-triage.json")
            kw["line_checklist"] = ticks
            if stage == "topic":
                catalogue.write_text(json.dumps(_cat_doc))
                kw["catalogue_topic"] = "Fixture Topic"
                kw["catalogue_path"] = str(catalogue)
            if stage == "text_lock":
                kw["evidence"] = evidence
            if stage == "voice":
                kw["checks"] = voice_checks
            if stage == "scene_sample":
                kw["factual_review"] = {
                    "file_sha256": _ssha,
                    "routes": ["fresh-eyes-agent"],
                    "triage_ref": "triage.md",
                    "triage_sha256": _sha(base / "triage.md")}
                kw["preflight"] = "preflight-record.json"
            if stage == "full_render":
                kw["cold_review"] = review("full.mp4")
                kw["stills_review"] = stills()
                kw["preflight"] = "preflight-record.json"
            if stage == "final_package":
                kw["cold_review"] = review("full.mp4")
            E.record_stage(state, stage, files[stage], "test",
                           "2026-11-25", **kw)
        return state, base / "full.mp4"

    # The fixture video built by build_record is b"full.mp4-bytes".
    VIDEO_SHA256 = hashlib.sha256(b"full.mp4-bytes").hexdigest()

    def valid_package(self, **overrides):
        """A final-package record: deliverable hash bound
        to the fixture video (qc_status / QC block are
        legacy history, no longer demanded)."""
        package = {
            "qc_status": "QC complete on the delivered bytes (fixture).",
            "gemini_qc_video_pass": {
                "attempts": ["Full-render attempt 1: HTTP 503, "
                             "0 requests consumed"],
                "budget_accounting": "Plan 4 generate requests; used 3; "
                                     "the video-pass attempts consumed 0.",
                "note": "Fixture accounting block.",
            },
            "deliverable": {"sha256": self.VIDEO_SHA256},
        }
        package.update(overrides)
        return package

    def test_state_record_happy_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package())
            report = up.verify_state_record(state, video)
            self.assertEqual(report["repair_requests"], 3)

    def test_package_without_qc_block_passes(self):
        # Verification round-2 Batch 1: the Gemini QC
        # accounting requirement is deleted, legacy
        # route included — no block, no qc_status.
        with tempfile.TemporaryDirectory() as tmp:
            package = self.valid_package()
            del package["gemini_qc_video_pass"]
            del package["qc_status"]
            state, video = self.build_record(tmp, package=package)
            report = up.verify_state_record(state, video)
            self.assertIn("advisory", report["qc_status"])

    def test_e19_shaped_package_without_qc_block_passes_verifier(self):
        # Era deletion family 5: the package-content
        # verifier is deleted; package shape is inert
        # at the upload boundary, identity is hash-only.
        self.assertFalse(hasattr(up, "_verify_package_contents"))
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package={"assets": [{"name": "x",
                                          "rights_status": "PD"}]})
            report = up.verify_state_record(state, video)
            self.assertEqual(report["approval_route"],
                             "production_line_all_stages")

    def test_stale_qc_block_is_inert_history(self):
        # A leftover block in an old package is not read:
        # garbage shape / FAIL verdict / missing
        # accounting refuse nothing any more.
        for block in ({"attempts": 4}, {},
                      {"verdict": "FAIL", "status": "ALL GOOD"}):
            with tempfile.TemporaryDirectory() as tmp:
                package = self.valid_package()
                package["gemini_qc_video_pass"] = block
                state, video = self.build_record(
                    tmp, package=package)
                up.verify_state_record(state, video)

    def test_e1_real_record_shape_passes(self):
        # Fixture built on E1's REAL final-package record: its actual
        # qc_status prose and its actual block shape
        # {attempts, budget_accounting, note}, with deliverable.sha256
        # bound to the fixture video.
        real = json.loads((Path(__file__).resolve().parents[1]
                           / "scripts/fixtures/closed-packets"
                           / "e1-final-package-record.json"
                           ).read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            package = {
                "qc_status": real["qc_status"],
                "gemini_qc_video_pass": real["gemini_qc_video_pass"],
                "deliverable": {"sha256": self.VIDEO_SHA256},
            }
            state, video = self.build_record(tmp, package=package)
            up.verify_state_record(state, video)

    def test_package_deliverable_field_is_inert(self):
        # Family 5: identity resolves from the sealed
        # full_render deliverable, never package fields.
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package(
                    deliverable={"sha256": "0" * 64}))
            report = up.verify_state_record(state, video)
            self.assertEqual(report["video_sha256"],
                             self.VIDEO_SHA256)

    def test_package_deliverable_absent_is_inert(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = self.valid_package()
            del package["deliverable"]
            state, video = self.build_record(tmp, package=package)
            up.verify_state_record(state, video)

    def test_uploaded_artifact_generation_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = self.valid_package()
            del package["deliverable"]
            package["uploaded_artifact"] = {"sha256": self.VIDEO_SHA256}
            state, video = self.build_record(tmp, package=package)
            up.verify_state_record(state, video)

    def test_video_file_sha256_generation_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = self.valid_package()
            del package["deliverable"]
            package["video"] = {"file_sha256": self.VIDEO_SHA256}
            state, video = self.build_record(tmp, package=package)
            up.verify_state_record(state, video)

    def test_video_hash_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package())
            other = Path(tmp) / "other.mp4"
            other.write_bytes(b"different bytes")
            with self.assertRaisesRegex(up.UploadError, "does not match"):
                up.verify_state_record(state, other)

    def test_missing_package_binding_is_inert(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(tmp, package={"title": "x"})
            up.verify_state_record(state, video)

    def test_rights_fields_inert_at_upload_boundary(self):
        # Rights are decided by pool/licence checks,
        # not package fields (family 5).
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package(assets=[
                    {"name": "photo.jpg",
                     "rights_status": "case_review_required"}]))
            up.verify_state_record(state, video)

    def test_asset_without_rights_status_inert_here(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package(assets=[
                    {"name": "photo.jpg"}]))
            up.verify_state_record(state, video)

    def test_asset_with_ok_rights_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, package=self.valid_package(assets=[
                    {"name": "photo.jpg", "rights_status": "PD"}]))
            up.verify_state_record(state, video)

    def test_high_repair_count_is_reported_not_gated(self):
        # Family 5: repair proof lives in the voice
        # seal / production line; the count is reported.
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self.build_record(
                tmp, repairs=12, package=self.valid_package())
            report = up.verify_state_record(state, video)
            self.assertEqual(report["repair_requests"], 12)

    # -- caption read-back ---------------------------------------------

    def test_caption_readback_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = Path(tmp) / "captions.srt"
            srt.write_bytes(_srt_bytes(["One.", "Two."]))
            count = up.verify_captions("t", "V1", srt,
                                       http=self.fake_api())
            self.assertEqual(count, 2)

    def test_caption_readback_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = Path(tmp) / "captions.srt"
            srt.write_bytes(_srt_bytes(["One.", "Changed."]))
            with self.assertRaisesRegex(up.UploadError, "mismatch"):
                up.verify_captions("t", "V1", srt, http=self.fake_api())

    def test_caption_readback_asr_only_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = Path(tmp) / "captions.srt"
            srt.write_bytes(_srt_bytes(["One.", "Two."]))
            with self.assertRaisesRegex(up.UploadError, "no non-ASR"):
                up.verify_captions("t", "V1", srt,
                                   http=self.fake_api(track_kind="asr"))


class UploadOrderingTests(unittest.TestCase):
    """cmd_upload's composition after the v2.11 Batch 10 split
    (CE-B10-2): the viewing upload is channel binding, then the
    resumable upload — there is NO approval verification on this
    path (verify_state_record gates only the visibility change).
    Since WS4 --state is required and the upload carries the
    identity binding (the snapshot must hash to the sealed
    full_render deliverable — UploadBindingTests); the
    identity leg is doubled here. The args namespace
    carries exactly the current fields, so a read of a removed
    field (approved / publish_at) errors instead of passing
    silently. A channel failure must mean the upload callable
    was never invoked."""

    def run_upload(self, fail_at=None):
        """Drive cmd_upload with recording doubles; returns
        (calls, error) where error is None on success."""
        import contextlib
        import io
        import types
        calls = []

        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name)
                if fail_at == name:
                    raise up.UploadError("refused at " + name)
                return result
            return _fn

        error = None
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "package.md"
            package.write_text(PACKAGE, encoding="utf-8")
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"x" * 10)
            args = types.SimpleNamespace(
                package=str(package), video=str(video),
                captions=None, thumbnail=None, title=None,
                state="state.json", alignment=None,
                category_id=up.DEFAULT_CATEGORY_ID,
                client="client.json", token="token.json",
                record_out=None)
            with mock.patch.object(up, "load_client", return_value={}), \
                    mock.patch.object(up, "access_token",
                                      return_value="tok"), \
                    mock.patch.object(
                        up, "checked_deliverable_sha256",
                        return_value=up._sha256_file(video)), \
                    mock.patch.object(up, "verify_channel",
                                      side_effect=recorder("verify_channel")), \
                    mock.patch.object(
                        up, "verify_state_record",
                        side_effect=recorder("verify_state_record")), \
                    mock.patch.object(
                        up, "resumable_upload",
                        side_effect=recorder("resumable_upload", "VID")):
                with contextlib.redirect_stdout(io.StringIO()):
                    try:
                        up.cmd_upload(args)
                    except up.UploadError as exc:
                        error = exc
        return calls, error

    def test_channel_failure_stops_before_upload(self):
        calls, error = self.run_upload(fail_at="verify_channel")
        self.assertIsNotNone(error)
        self.assertEqual(calls, ["verify_channel"])

    def test_happy_path_order_is_channel_then_upload(self):
        calls, error = self.run_upload()
        self.assertIsNone(error)
        self.assertEqual(calls, ["verify_channel", "resumable_upload"])
        self.assertNotIn("verify_state_record", calls)


class VisibilityOrderingTests(unittest.TestCase):
    """cmd_set_visibility must finish every verification before the
    update call itself (the verification-before-mutation property).
    ORDER (v2.11 Batch 17, B17-3; tests rewritten to it in v2.12
    item 2 — the pre-B17 channel-first order is gone): the sealed
    state record verifies FIRST, before any token or channel
    call; then the upload record's identity (video_id + video
    hash against the sealed deliverable); then the channel
    binding; then — and only then — videos.update. A failure at
    any step must mean every later callable was never invoked."""

    def run_visibility(self, fail_at=None, up_rec_video_id="VID",
                       up_rec_sha="a" * 64, up_rec_checked="a" * 64,
                       catalogue_text=None,
                       caption_final_package="b" * 64,
                       reseal_on_check=None):
        import contextlib
        import io
        import types
        calls = []
        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name)
                if fail_at == name:
                    raise up.UploadError("refused at " + name)
                return result
            return _fn
        error = None
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"; video.write_bytes(b"x" * 10)
            up_rec_doc = {"kind": "youtube_upload_record",
                          "video_id": up_rec_video_id,
                          "video_sha256": up_rec_sha,
                          "captions_sha256": "c" * 64}
            if up_rec_checked is not None:
                up_rec_doc["checked_sha256"] = up_rec_checked
            up_rec = Path(tmp) / "upload-record.json"
            up_rec.write_text(json.dumps(up_rec_doc))
            catalogue = str(Path(tmp) / "catalogue.json")
            Path(catalogue).write_text(
                catalogue_text if catalogue_text is not None else
                json.dumps({"published": [], "queue": [
                    {"topic": "Some Topic", "card_title": "X"}],
                    "in_production": None}))
            args = types.SimpleNamespace(
                video_id="VID", video=str(video), state="state.json",
                upload_record=str(up_rec),
                captions="captions.srt", alignment="alignment.json",
                publish=False, publish_at="2027-01-05T21:00:00Z",
                thumbnail=None, ruling=None,
                catalogue=catalogue, catalogue_topic="Some Topic",
                client="client.json", token="token.json")
            report = {"repair_requests": 3, "video_sha256": "a" * 64,
                      "checked_sha256": "a" * 64,
                      "episode": "e14-panic-1893",
                      "approval_route": "production_line_all_stages",
                      "ruling_sha256": None, "qc_status": "advisory",
                      "final_package_date": "2026-12-10",
                      "final_package_sha256": "b" * 64}
            seal_checks = []
            def seal_check(state_path, report):
                seal_checks.append(state_path)
                if reseal_on_check == len(seal_checks):
                    raise up.UploadError(
                        "refusing: the final_package seal "
                        "changed during set-visibility")
            with mock.patch.object(up, "load_client", return_value={}), \
                    mock.patch.object(up, "access_token", return_value="tok"), \
                    mock.patch.object(up, "_approval_doc", return_value={"captions": {"file_sha256": "c" * 64}}), \
                    mock.patch.object(up, "_release_recompute_step", return_value={"film_sha256": "a" * 64, "commit": "abc", "categories": {}, "cold_pass_by": "fixture"}), \
                    mock.patch.object(up, "_assert_final_package_unchanged", side_effect=seal_check), \
                    mock.patch.object(up, "verify_caption_binding", return_value={"captions_sha256": "c" * 64, "srt_bytes": b"srt", "final_package_sha256": caption_final_package}), \
                    mock.patch.object(up, "verify_captions", return_value=1), \
                    mock.patch.object(up, "_catalogue_step", return_value={"ok": True, "topic": "Some Topic"}), \
                    mock.patch.object(up, "_scheduled_publish_ats", return_value=[]), \
                    mock.patch.object(up, "validate_publish_slot", return_value=None), \
                    mock.patch.object(up, "verify_channel", side_effect=recorder("verify_channel")), \
                    mock.patch.object(up, "verify_state_record", side_effect=recorder("verify_state_record", report)), \
                    mock.patch.object(up, "update_video_status", side_effect=recorder("update_video_status", {"id": "VID", "status": {"privacyStatus": "private", "publishAt": "2027-01-05T21:00:00Z", "selfDeclaredMadeForKids": False}})):
                with contextlib.redirect_stdout(io.StringIO()):
                    try:
                        up.cmd_set_visibility(args)
                    except up.UploadError as exc:
                        error = exc
        return calls, error

    def test_state_verification_failure_means_no_update(self):
        calls, error = self.run_visibility(fail_at="verify_state_record")
        self.assertIsNotNone(error)
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("verify_channel", calls)
        self.assertNotIn("update_video_status", calls)

    def test_upload_record_mismatch_means_no_update(self):
        # The upload record names a different video than the one
        # being published: refused after the seal verifies,
        # before any channel call (B17-3).
        calls, error = self.run_visibility(up_rec_video_id="OTHER")
        self.assertIsNotNone(error)
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("update_video_status", calls)

    def test_upload_record_hash_mismatch_means_no_update(self):
        calls, error = self.run_visibility(up_rec_sha="c" * 64)
        self.assertIsNotNone(error)
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("update_video_status", calls)

    def test_upload_record_without_checked_hash_means_no_update(self):
        # Migration step 5: an upload record that was never
        # bound to a checked file (no checked_sha256) cannot
        # be scheduled — absence is a refusal, not a pass.
        calls, error = self.run_visibility(up_rec_checked=None)
        self.assertIsNotNone(error)
        self.assertIn("checked_sha256", str(error))
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("update_video_status", calls)

    def test_upload_record_bound_to_other_file_means_no_update(self):
        # The upload record's video hash matches the seal,
        # but the checked file it was bound to at upload
        # time is a different file: refused before any
        # channel call (migration step 5).
        calls, error = self.run_visibility(
            up_rec_checked="d" * 64)
        self.assertIsNotNone(error)
        self.assertIn("checked-file", str(error))
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("update_video_status", calls)

    def test_channel_failure_stops_before_update(self):
        calls, error = self.run_visibility(fail_at="verify_channel")
        self.assertIsNotNone(error)
        self.assertEqual(calls, ["verify_state_record",
                                 "verify_channel"])
        self.assertNotIn("update_video_status", calls)

    def test_happy_path_order_is_state_channel_update(self):
        calls, error = self.run_visibility()
        self.assertIsNone(error)
        self.assertEqual(calls, ["verify_state_record",
                                 "verify_channel",
                                 "update_video_status"])

    def test_caption_binding_on_replacement_seal_refused(self):
        # CodeRabbit PR #6 review 3: a reseal after the
        # recompute captured its digest must not let the
        # caption check judge the replacement seal while
        # the record binds the captured one.
        calls, error = self.run_visibility(
            caption_final_package="d" * 64)
        self.assertIsNotNone(error)
        self.assertIn("re-recorded during set-visibility",
                      str(error))
        self.assertEqual(calls, ["verify_state_record"])
        self.assertNotIn("verify_channel", calls)
        self.assertNotIn("update_video_status", calls)

    def test_late_reseal_refused_before_update(self):
        # Checks: after captions (1), before catalogue
        # (2), immediately before videos.update (3).
        # A reseal surfacing only at the last check
        # still refuses before scheduling.
        calls, error = self.run_visibility(reseal_on_check=3)
        self.assertIsNotNone(error)
        self.assertIn("seal changed", str(error))
        self.assertIn("verify_channel", calls)
        self.assertNotIn("update_video_status", calls)

    def test_final_package_hold_reads_current_seal(self):
        report = {"final_package_sha256": "b" * 64}
        with mock.patch.object(
                up, "_load_state_record",
                return_value=(None, {"stages": {
                    "final_package": {"sha256": "b" * 64}}})):
            up._assert_final_package_unchanged(
                "state.json", report)
        with mock.patch.object(
                up, "_load_state_record",
                return_value=(None, {"stages": {
                    "final_package": {"sha256": "d" * 64}}})):
            with self.assertRaisesRegex(
                    up.UploadError, "seal changed"):
                up._assert_final_package_unchanged(
                    "state.json", report)

    def test_malformed_catalogue_refused_before_any_call(self):
        # Round-3 P14: a misshapen catalogue (here a JSON
        # list, the traced crash shape) must refuse at the
        # door — before the seal verification, the channel
        # call and above all the videos.update mutation.
        # Pre-fix, the catalogue was first read inside the
        # post-publication catalogue step, where its
        # failure could only crash over a completed
        # publication.
        calls, error = self.run_visibility(
            catalogue_text='["not", "a", "catalogue"]')
        self.assertIsNotNone(error)
        self.assertIn("catalogue", str(error))
        self.assertEqual(calls, [])
        self.assertNotIn("update_video_status", calls)

    def test_catalogue_with_non_list_published_refused(self):
        calls, error = self.run_visibility(
            catalogue_text='{"published": {}, "queue": []}')
        self.assertIsNotNone(error)
        self.assertIn("catalogue", str(error))
        self.assertEqual(calls, [])

    def run_visibility_with_thumbnail(self, fail_at=None,
                                      swap_thumbnail=False):
        import contextlib
        import io
        import types
        calls = []
        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name)
                if fail_at == name:
                    raise up.UploadError("refused at " + name)
                return result
            return _fn
        error = None; out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"; video.write_bytes(b"x" * 10)
            thumb = Path(tmp) / "thumb.jpg"; thumb.write_bytes(b"thumbnail-bytes")
            up_rec = Path(tmp) / "upload-record.json"
            up_rec.write_text(json.dumps({
                "kind": "youtube_upload_record", "video_id": "VID",
                "video_sha256": "a" * 64, "checked_sha256": "a" * 64,
                "captions_sha256": "c" * 64}))
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps({"published": [], "queue": [
                {"topic": "Some Topic", "card_title": "X"}],
                "in_production": None}))
            args = types.SimpleNamespace(
                video_id="VID", video=str(video), state="state.json",
                upload_record=str(up_rec), captions="captions.srt",
                alignment="alignment.json", ruling=None, publish=False,
                publish_at="2027-01-05T21:00:00Z", thumbnail=str(thumb),
                catalogue=str(catalogue), catalogue_topic="Some Topic",
                client="client.json", token="token.json")
            report = {"repair_requests": 0, "video_sha256": "a" * 64,
                      "checked_sha256": "a" * 64,
                      "episode": "e14-panic-1893",
                      "approval_route": "production_line_all_stages",
                      "ruling_sha256": None, "qc_status": "advisory",
                      "final_package_date": "2026-12-10",
                      "final_package_sha256": "b" * 64}
            self._thumb_sent = []
            def fake_set_thumbnail(token, video_id, image):
                calls.append("set_thumbnail")
                self._thumb_sent.append(image)
                if swap_thumbnail:
                    # Deliberate swap: the file changes
                    # during/after the set — neither the
                    # bytes sent nor the recorded hash may
                    # follow it (bytes-first binding).
                    thumb.write_bytes(b"swapped-thumbnail")
                if fail_at == "set_thumbnail":
                    raise up.UploadError("refused at set_thumbnail")
            with mock.patch.object(up, "load_client", return_value={}), \
                    mock.patch.object(up, "access_token", return_value="tok"), \
                    mock.patch.object(up, "_approval_doc", return_value={"captions": {"file_sha256": "c" * 64}}), \
                    mock.patch.object(up, "_release_recompute_step", return_value={"film_sha256": "a" * 64, "commit": "abc", "categories": {}, "cold_pass_by": "fixture", "advisory_findings": ["final_gates.loudness"], "advisory_incomplete": [], "non_category": {}, "final_gates": {"final_gates.loudness": "FAIL"}, "tier1_members": []}), \
                    mock.patch.object(up, "_assert_final_package_unchanged", return_value=None), \
                    mock.patch.object(up, "verify_caption_binding", return_value={"captions_sha256": "c" * 64, "srt_bytes": b"srt", "final_package_sha256": "b" * 64}), \
                    mock.patch.object(up, "verify_captions", return_value=1), \
                    mock.patch.object(up, "_catalogue_step", return_value={"ok": True, "topic": "Some Topic"}), \
                    mock.patch.object(up, "verify_state_record", side_effect=recorder("verify_state_record", report)), \
                    mock.patch.object(up, "verify_channel", side_effect=recorder("verify_channel")), \
                    mock.patch.object(up, "_scheduled_publish_ats", return_value=[]), \
                    mock.patch.object(up, "validate_publish_slot", side_effect=recorder("validate_publish_slot", "2027-01-05T21:00:00Z")), \
                    mock.patch.object(up, "set_thumbnail", side_effect=fake_set_thumbnail), \
                    mock.patch.object(up, "update_video_status", side_effect=recorder("update_video_status", {"id": "VID", "status": {"privacyStatus": "private", "publishAt": "2027-01-05T21:00:00Z", "selfDeclaredMadeForKids": False}})):
                with contextlib.redirect_stdout(out):
                    try:
                        up.cmd_set_visibility(args)
                    except up.UploadError as exc:
                        error = exc
        return calls, error, out.getvalue()

    def test_thumbnail_set_before_publish_at_update(self):
        calls, error, out = self.run_visibility_with_thumbnail()
        self.assertIsNone(error)
        self.assertLess(calls.index("set_thumbnail"),
                        calls.index("update_video_status"))
        record_line = [line for line in out.splitlines()
                       if line.startswith("VISIBILITY_RECORD ")]
        self.assertEqual(len(record_line), 1)
        record = json.loads(record_line[0][len(
            "VISIBILITY_RECORD "):])
        import hashlib as _hl
        self.assertEqual(
            record["thumbnail_sha256"],
            _hl.sha256(b"thumbnail-bytes").hexdigest())
        # Tiering: advisory findings ride in the
        # visibility record, never omitted.
        self.assertEqual(
            record["release_recompute"]
            ["advisory_findings"],
            ["final_gates.loudness"])

    def test_thumbnail_failure_means_no_update(self):
        calls, error, _out = self.run_visibility_with_thumbnail(
            fail_at="set_thumbnail")
        self.assertIsNotNone(error)
        self.assertNotIn("update_video_status", calls)

    def test_thumbnail_swap_after_read_never_sent_or_recorded(self):
        # Deliberate swap (thumbnail TOCTOU): the file
        # is replaced during the set. The bytes sent
        # and the hash recorded must be the bytes read
        # once at the door, never the swapped file.
        calls, error, out = self.run_visibility_with_thumbnail(
            swap_thumbnail=True)
        self.assertIsNone(error)
        self.assertEqual(self._thumb_sent, [b"thumbnail-bytes"])
        record = json.loads([line for line in out.splitlines()
                             if line.startswith(
                                 "VISIBILITY_RECORD ")][0][len(
                                     "VISIBILITY_RECORD "):])
        self.assertEqual(
            record["thumbnail_sha256"],
            hashlib.sha256(b"thumbnail-bytes").hexdigest())
        self.assertNotEqual(
            record["thumbnail_sha256"],
            hashlib.sha256(b"swapped-thumbnail").hexdigest())


def _bmp_bytes(invert=False, width=320, height=180):
    """A deterministic 24-bit BMP thumbnail fixture:
    horizontal gradient with a contrasting block and
    a dark band (text-like structure for aHash)."""
    import struct
    rows = []
    for y in range(height):
        row = bytearray()
        for x in range(width):
            v = x * 255 // width
            if 40 < x < 130 and 30 < y < 95:
                v = 255 - v
            if 120 < y < 145:
                v = 30 if (x // 16) % 2 else 220
            if invert:
                v = 255 - v
            row += bytes((v, v, v))
        row += b"\x00" * (-len(row) % 4)
        rows.append(bytes(row))
    data = b"".join(reversed(rows))
    header = b"BM" + struct.pack(
        "<IHHI", 54 + len(data), 0, 0, 54) + struct.pack(
            "<IiiHHIIiiII", 40, width, height, 1, 24, 0,
            len(data), 2835, 2835, 0, 0)
    return header + data


def _jpeg_bytes(image_bytes, width=160, height=90):
    """Recompress/resize like YouTube serves: ffmpeg
    JPEG at half size, quality 5."""
    import subprocess
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "pipe:0",
         "-vf", f"scale={width}:{height}", "-q:v", "5",
         "-f", "image2pipe", "-vcodec", "mjpeg",
         "pipe:1"], input=image_bytes,
        capture_output=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


class StateLockTests(unittest.TestCase):
    """CodeRabbit PR #6 review 4: the authorized
    final_package seal is held stable through
    scheduling by serializing record_stage with
    cmd_set_visibility on one state-record lock —
    a re-record cannot complete after the last
    digest re-read while the YouTube update is
    pending, and the guard cannot refuse over a
    concurrent reseal after the catalogue append."""

    def _episode_state(self):
        sys.path.insert(0, str(
            Path(__file__).resolve().parents[1]
            / "TOOLCHAIN" / "SYSTEM" / "scripts"
            / "python"))
        import episode_state as E
        return E

    def test_record_stage_blocks_while_lock_held(self):
        import threading
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            outcome = []
            def rerecord():
                try:
                    E.record_stage(
                        state, "no-such-stage", "x.md",
                        "test")
                except ValueError as exc:
                    outcome.append(str(exc))
            with E.state_lock(state):
                worker = threading.Thread(
                    target=rerecord, daemon=True)
                worker.start()
                worker.join(timeout=0.5)
                self.assertTrue(
                    worker.is_alive(),
                    "record_stage completed while "
                    "the state lock was held")
                self.assertEqual(outcome, [])
            worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
            self.assertIn("Unknown episode stage",
                          outcome[0])

    def test_set_visibility_holds_lock_through_update(self):
        import threading
        import types
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            held = []
            def locked_body(args):
                # A stage writer contending during the
                # operation must wait: the lock is held
                # for the whole body.
                acquired = []
                def contender():
                    with E.state_lock(state):
                        acquired.append(True)
                worker = threading.Thread(
                    target=contender, daemon=True)
                worker.start()
                worker.join(timeout=0.5)
                held.append(worker.is_alive()
                            and not acquired)
                return worker
            args = types.SimpleNamespace(state=state)
            with mock.patch.object(
                    up, "_cmd_set_visibility_locked",
                    side_effect=locked_body):
                worker = up.cmd_set_visibility(args)
            self.assertEqual(held, [True])
            worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
            # Released afterwards: a re-record's lock
            # is free again.
            with E.state_lock(state):
                pass

    def test_one_lock_namespace_regardless_of_adjacent_access(self):
        # Reviews 5-6: one caller cannot write beside
        # the record, the other can — both must still
        # take the SAME lock, so the stage writer
        # waits until the release path finishes.
        import builtins
        import threading
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            real_open = builtins.open
            denied_thread = threading.get_ident()
            def denying_open(file, *a, **kw):
                # Denial applies to ONE caller only
                # (review 8): the stage writer thread
                # keeps normal adjacent access, so an
                # implementation that picks an adjacent
                # lock when permitted and a common
                # fallback otherwise still fails here —
                # the two callers would take different
                # locks and the writer would not wait.
                if (threading.get_ident()
                        == denied_thread
                        and str(file).startswith(tmp)):
                    raise PermissionError(
                        "read-only state directory")
                return real_open(file, *a, **kw)
            acquired = []
            def stage_writer():
                # Normal access beside the record, and
                # a different caller environment
                # (review 7): the namespace must not
                # move with XDG_CACHE_HOME or home.
                with mock.patch.dict(
                        os.environ,
                        {"XDG_CACHE_HOME": "/nonexistent",
                         "HOME": "/nonexistent"}):
                    with E.state_lock(state):
                        acquired.append(True)
            with mock.patch.object(
                    builtins, "open", denying_open):
                with E.state_lock(state):
                    worker = threading.Thread(
                        target=stage_writer, daemon=True)
                    worker.start()
                    worker.join(timeout=0.5)
                    self.assertTrue(
                        worker.is_alive(),
                        "callers took different locks "
                        "for the same record")
                    self.assertEqual(acquired, [])
            worker.join(timeout=5)
            self.assertEqual(acquired, [True])


    def test_symlinked_lock_file_refuses(self):
        # Review 9 major: a lock entry redirected by
        # another local identity must never be followed
        # or have its target's permissions widened.
        import hashlib
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            key = hashlib.sha256(
                str(Path(state).resolve()).encode(
                    "utf-8")).hexdigest()
            lock_dir = Path("/tmp/episode-state-locks")
            lock_dir.mkdir(parents=True, exist_ok=True)
            lock_path = lock_dir / f"{key}.lock"
            target = Path(tmp) / "victim.txt"
            target.write_text("keep", encoding="utf-8")
            target.chmod(0o600)
            if lock_path.is_symlink() or lock_path.exists():
                lock_path.unlink()
            lock_path.symlink_to(target)
            try:
                with self.assertRaises(OSError):
                    with E.state_lock(state):
                        pass
                self.assertEqual(
                    target.stat().st_mode & 0o777, 0o600)
            finally:
                lock_path.unlink()

    def test_lock_namespace_restricted_to_roles(self):
        # Review 13 major + architecture minor: the
        # pre-review-13 world-writable namespace
        # (directory 0o1777, lock 0o666) let any local
        # identity hold LOCK_EX on the lock inode or
        # pre-create an unused episode's entry. The
        # namespace is owner-only by default, and a
        # world-accessible directory/lock owned by the
        # caller is narrowed before flock.
        E = self._episode_state()
        lock_dir = Path("/tmp/episode-state-locks")
        lock_dir.mkdir(parents=True, exist_ok=True)
        if lock_dir.stat().st_uid != os.geteuid():
            self.skipTest(
                "lock directory owned by another "
                "identity on this host")
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            key = hashlib.sha256(
                str(Path(state).resolve()).encode(
                    "utf-8")).hexdigest()
            lock_path = lock_dir / f"{key}.lock"
            with E.state_lock(state):
                pass  # lock file now exists, ours
            for wide_dir, wide_file in (
                    (0o1777, 0o666), (0o755, 0o644)):
                lock_dir.chmod(wide_dir)
                lock_path.chmod(wide_file)
                with E.state_lock(state):
                    self.assertEqual(
                        lock_dir.stat().st_mode & 0o7777,
                        0o700)
                    self.assertEqual(
                        lock_path.stat().st_mode & 0o7777,
                        0o600)

    def test_lock_namespace_shared_group(self):
        # Review 13: two roles under different
        # identities share the namespace only through
        # the operator-named group both belong to —
        # setgid directory 0o2770, lock 0o660, never
        # world access.
        E = self._episode_state()
        lock_dir = Path("/tmp/episode-state-locks")
        lock_dir.mkdir(parents=True, exist_ok=True)
        if lock_dir.stat().st_uid != os.geteuid():
            self.skipTest(
                "lock directory owned by another "
                "identity on this host")
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            key = hashlib.sha256(
                str(Path(state).resolve()).encode(
                    "utf-8")).hexdigest()
            lock_path = lock_dir / f"{key}.lock"
            with mock.patch.dict(os.environ, {
                    "EPISODE_STATE_LOCK_GROUP":
                        str(os.getgid())}):
                with E.state_lock(state):
                    self.assertEqual(
                        lock_dir.stat().st_mode & 0o7777,
                        0o2770)
                    self.assertEqual(
                        lock_dir.stat().st_gid,
                        os.getgid())
                    self.assertEqual(
                        lock_path.stat().st_mode & 0o7777,
                        0o660)
                    self.assertEqual(
                        lock_path.stat().st_gid,
                        os.getgid())
            # Back to the default: the owner narrows
            # the namespace again on the next lock.
            with E.state_lock(state):
                self.assertEqual(
                    lock_dir.stat().st_mode & 0o7777,
                    0o700)
                self.assertEqual(
                    lock_path.stat().st_mode & 0o7777,
                    0o600)

    def test_existing_lock_reopened_without_creat(self):
        # Review 10 additional minor: with Linux
        # fs.protected_regular, an O_CREAT open of
        # another identity's existing lock is refused;
        # existing locks must be reopened without
        # O_CREAT.
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            with E.state_lock(state):
                pass  # lock file now exists
            real_open = os.open
            lock_opens = []
            def recording_open(path, flags, *a, **kw):
                if str(path).endswith(".lock"):
                    lock_opens.append(flags)
                return real_open(path, flags, *a, **kw)
            with mock.patch.object(
                    E.os, "open", recording_open):
                with E.state_lock(state):
                    pass
            self.assertTrue(lock_opens)
            for flags in lock_opens:
                self.assertFalse(
                    flags & os.O_CREAT,
                    "existing lock reopened with "
                    "O_CREAT")


    def test_foreign_owned_lock_dir_refuses(self):
        # Review 11 minor: a directory owned by an
        # untrusted identity is refused — its owner
        # can replace lock entries. Simulated by
        # reporting a foreign owner for the directory
        # descriptor.
        import types
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            real_fstat = os.fstat
            def foreign_dir_fstat(fd):
                st = real_fstat(fd)
                if stat.S_ISDIR(st.st_mode):
                    return types.SimpleNamespace(
                        st_mode=0o040000 | 0o700,
                        st_uid=os.geteuid() + 4242,
                        st_gid=st.st_gid,
                        st_nlink=st.st_nlink,
                        st_dev=st.st_dev, st_ino=st.st_ino)
                return st
            with mock.patch.object(
                    E.os, "fstat", foreign_dir_fstat):
                with self.assertRaises(OSError):
                    with E.state_lock(state):
                        pass

    def test_foreign_owned_lock_file_refuses(self):
        # Review 11 major: a pre-created lock file
        # owned by an untrusted identity is refused
        # before its mode is touched — its owner could
        # unlink/recreate it and split the lock.
        import types
        E = self._episode_state()
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "episode-state.json")
            with E.state_lock(state):
                pass  # lock file now exists, ours
            real_fstat = os.fstat
            def foreign_file_fstat(fd):
                st = real_fstat(fd)
                if stat.S_ISREG(st.st_mode):
                    return types.SimpleNamespace(
                        st_mode=st.st_mode,
                        st_uid=os.geteuid() + 4242,
                        st_gid=st.st_gid,
                        st_nlink=1,
                        st_dev=st.st_dev, st_ino=st.st_ino)
                return st
            with mock.patch.object(
                    E.os, "fstat", foreign_file_fstat):
                with self.assertRaises(OSError):
                    with E.state_lock(state):
                        pass


class ThumbnailBindingTests(unittest.TestCase):
    """Thumbnail/caption/duration binding
    (2026-12-16): the viewing upload reads the
    thumbnail bytes once, sets from those bytes and
    records thumbnail_sha256 + captions_cue_count;
    studio_readback refuses a null duration, hashes
    the served thumbnail, and perceptually binds it
    to the bound thumbnail (recompressed same passes,
    a deliberate swap fails)."""

    def test_viewing_upload_records_thumbnail_hash_and_cue_count(self):
        import contextlib
        import io
        import types
        sent = {}
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "package.md"
            package.write_text(PACKAGE, encoding="utf-8")
            video = Path(tmp) / "v.mp4"
            video.write_bytes(b"x" * 10)
            thumb = Path(tmp) / "thumb.jpg"
            thumb.write_bytes(b"viewing-thumbnail-bytes")
            record_out = Path(tmp) / "upload-record.json"
            args = types.SimpleNamespace(
                package=str(package), video=str(video),
                captions="captions.srt",
                thumbnail=str(thumb), title=None,
                state="state.json",
                alignment="alignment.json",
                category_id=up.DEFAULT_CATEGORY_ID,
                client="client.json", token="token.json",
                record_out=str(record_out))

            def fake_upload(token, body, snapshot, _gate=None):
                # Deliberate swap mid-upload: the file
                # changes after the bytes were captured.
                thumb.write_bytes(b"swapped-thumbnail")
                return "VID"

            def fake_set_thumbnail(token, video_id, image):
                sent["image"] = image

            with mock.patch.object(up, "load_client", return_value={}), \
                    mock.patch.object(up, "access_token",
                                      return_value="tok"), \
                    mock.patch.object(
                        up, "checked_deliverable_sha256",
                        return_value=up._sha256_file(video)), \
                    mock.patch.object(up, "verify_channel"), \
                    mock.patch.object(
                        up, "verify_caption_binding",
                        return_value={
                            "captions_sha256": "c" * 64,
                            "alignment_sha256": "d" * 64,
                            "final_package_sha256": "b" * 64,
                            "srt_bytes": b"srt"}), \
                    mock.patch.object(up, "insert_captions"), \
                    mock.patch.object(up, "verify_captions",
                                      return_value=103), \
                    mock.patch.object(
                        up, "set_thumbnail",
                        side_effect=fake_set_thumbnail), \
                    mock.patch.object(
                        up, "resumable_upload",
                        side_effect=fake_upload):
                with contextlib.redirect_stdout(io.StringIO()):
                    up.cmd_upload(args)
            record = json.loads(record_out.read_text())
        # Set from the captured bytes, not the swapped
        # file; the record binds that hash + cue count.
        self.assertEqual(sent["image"],
                         b"viewing-thumbnail-bytes")
        self.assertEqual(
            record["thumbnail_sha256"],
            hashlib.sha256(
                b"viewing-thumbnail-bytes").hexdigest())
        self.assertEqual(record["captions_cue_count"], 103)

    def _readback_http(self, served_jpeg, duration="PT10M5S"):
        def http(method, url, headers=None, body=None):
            if "/videos?" in url:
                return 200, {}, json.dumps({"items": [{
                    "id": "VID",
                    "snippet": {
                        "title": "What Were Greenbacks?",
                        "channelId":
                            up.EXPECTED_CHANNEL_ID,
                        "thumbnails": {
                            "default": {
                                "url": "https://i.ytimg.com"
                                       "/vi/VID/default.jpg",
                                "width": 120, "height": 90},
                            "maxres": {
                                "url": "https://i.ytimg.com"
                                       "/vi/VID/maxres.jpg",
                                "width": 1280,
                                "height": 720}}},
                    "status": {"privacyStatus": "private",
                               "publishAt": None},
                    "recordingDetails": {
                        "recordingDate": None},
                    "contentDetails": {
                        "duration": duration}}]}).encode()
            if "i.ytimg.com" in url:
                # Largest served size is the one fetched.
                assert url.endswith("maxres.jpg"), url
                assert not headers, headers
                return 200, {}, served_jpeg
            return 200, {}, json.dumps({"items": [{
                "id": "cap1",
                "snippet": {"language": "en",
                            "trackKind": "standard",
                            "isDraft": False}}]}).encode()
        return http

    def test_readback_recompressed_same_thumbnail_passes(self):
        bound = _bmp_bytes()
        served = _jpeg_bytes(bound)  # resized + recompressed
        record = up.studio_readback(
            "tok", "VID", http=self._readback_http(served),
            bound_thumbnail=bound)
        self.assertEqual(record["duration_seconds"], 605)
        self.assertEqual(
            record["served_thumbnail_sha256"],
            hashlib.sha256(served).hexdigest())
        self.assertEqual(
            record["bound_thumbnail_sha256"],
            hashlib.sha256(bound).hexdigest())
        identity = record["thumbnail_identity"]
        self.assertEqual(identity["verdict"], "pass")
        self.assertGreaterEqual(
            identity["psnr_db"], up.THUMBNAIL_PSNR_MIN_DB)
        self.assertLessEqual(
            identity["ahash_hamming"],
            up.THUMBNAIL_AHASH_MAX_HAMMING)
        self.assertEqual(record["problems"], [])

    def test_readback_swapped_thumbnail_fails(self):
        # Deliberate swap: YouTube serves a different
        # (inverted) thumbnail than the bound one.
        bound = _bmp_bytes()
        served = _jpeg_bytes(_bmp_bytes(invert=True))
        with self.assertRaisesRegex(
                up.UploadError, "not the bound thumbnail"):
            up.studio_readback(
                "tok", "VID",
                http=self._readback_http(served),
                bound_thumbnail=bound)

    def test_readback_duration_null_refuses(self):
        served = _jpeg_bytes(_bmp_bytes())
        for duration in (None, "", "not-a-duration"):
            with self.assertRaisesRegex(
                    up.UploadError, "duration is"):
                up.studio_readback(
                    "tok", "VID",
                    http=self._readback_http(
                        served, duration=duration),
                    bound_thumbnail=_bmp_bytes())


class CatalogueBlockingTests(unittest.TestCase):
    """Round 4, W3 (settles V2): the catalogue-vs-channel
    comparison is a BLOCKING step in the publication
    route, sequenced append -> compare -> visibility.
    The fifth re-attack's simulation — one extra
    publication on the channel that the catalogue does
    not claim — was detected by catalogue_check yet
    publication completed, because the step ran after
    the visibility change as a warning. Now a non-ok
    verdict refuses BEFORE update_video_status runs,
    and the verdict is bound into the visibility
    record. The control (the channel exactly as the
    catalogue expects) publishes clean."""

    CATALOGUE = {
        "published": [{"n": 1, "topic": "Crash of 1929",
                       "aliases": [], "video_id": "OLD1"}],
        "queue": [{"topic": "Some Topic",
                   "card_title": "THE SOME TOPIC"}],
        "in_production": None}

    def run_visibility(self, uploaded_ids):
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            return self.run_visibility_on(catalogue,
                                          uploaded_ids)

    def run_visibility_on(self, catalogue, uploaded_ids,
                          episode="e17-panic-1837", with_catalogue=True,
                          with_release=True):
        import contextlib
        import io
        import types
        calls = []
        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name); return result
            return _fn
        error = None; out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "v.mp4"; video.write_bytes(b"x" * 10)
            up_rec = Path(tmp) / "upload-record.json"
            up_rec.write_text(json.dumps({
                "kind": "youtube_upload_record", "video_id": "VID",
                "video_sha256": "a" * 64, "checked_sha256": "a" * 64,
                "captions_sha256": "c" * 64}))
            args = types.SimpleNamespace(
                video_id="VID", video=str(video), state="state.json",
                upload_record=str(up_rec), captions="captions.srt",
                alignment="alignment.json", ruling=None, publish=False,
                publish_at="2027-01-05T21:00:00Z", thumbnail=None,
                catalogue=str(catalogue) if with_catalogue else None,
                catalogue_topic="Some Topic" if with_catalogue else None,
                client="client.json", token="token.json")
            real_step = up._catalogue_step
            def step(a, t):
                calls.append("catalogue_step"); return real_step(a, t)
            report = {"repair_requests": 0, "episode": episode,
                      "video_sha256": "a" * 64,
                      "checked_sha256": "a" * 64,
                      "approval_route": "production_line_all_stages",
                      "ruling_sha256": None, "qc_status": "advisory",
                      "final_package_date": "2026-12-10",
                      "final_package_sha256": "b" * 64}
            release_side = (lambda a, r: {"film_sha256": "a" * 64,
                "commit": "abc", "categories": {},
                "cold_pass_by": "fixture"}) if with_release else up._release_recompute_step
            with mock.patch.object(up, "load_client", return_value={}), \
                    mock.patch.object(up, "access_token", return_value="tok"), \
                    mock.patch.object(up, "_approval_doc", return_value={"captions": {"file_sha256": "c" * 64}}), \
                    mock.patch.object(up, "_release_recompute_step", side_effect=release_side), \
                    mock.patch.object(up, "_assert_final_package_unchanged", return_value=None), \
                    mock.patch.object(up, "verify_caption_binding", return_value={"captions_sha256": "c" * 64, "srt_bytes": b"srt", "final_package_sha256": "b" * 64}), \
                    mock.patch.object(up, "verify_captions", return_value=1), \
                    mock.patch.object(up, "_scheduled_publish_ats", return_value=[]), \
                    mock.patch.object(up, "validate_publish_slot", return_value=None), \
                    mock.patch.object(up, "verify_state_record", side_effect=recorder("verify_state_record", report)), \
                    mock.patch.object(up, "verify_channel", side_effect=recorder("verify_channel")), \
                    mock.patch.object(up, "_channel_uploads", side_effect=lambda token, http=None: [{"video_id": i, "title": {"OLD1": "The Crash of 1929", "VID": "Some Topic", "SIMULATED_NEW_PUBLICATION": "An Unclaimed Upload"}.get(i, i)} for i in uploaded_ids]), \
                    mock.patch.object(up, "_catalogue_step", side_effect=step), \
                    mock.patch.object(up, "update_video_status", side_effect=recorder("update_video_status", {"id": "VID", "status": {"privacyStatus": "private", "publishAt": "2027-01-05T21:00:00Z", "selfDeclaredMadeForKids": False}})):
                with contextlib.redirect_stdout(out):
                    try:
                        up.cmd_set_visibility(args)
                    except up.UploadError as exc:
                        error = exc
            doc = json.loads(catalogue.read_text())
        return calls, error, out.getvalue(), doc

    def test_unclaimed_upload_blocks_catalogue(self):
        # Family 6: disagreement blocks every packet.
        calls, error, out, _doc = self.run_visibility(
            ["OLD1", "VID", "SIMULATED_NEW_PUBLICATION"])
        self.assertIsNotNone(error)
        self.assertIn("SIMULATED_NEW_PUBLICATION", str(error))
        self.assertIn("catalogue_step", calls)
        self.assertNotIn("update_video_status", calls)

    def test_append_precedes_compare_and_visibility(self):
        calls, error, out, doc = self.run_visibility(
            ["OLD1", "VID"])
        self.assertIsNone(error)
        self.assertLess(calls.index("catalogue_step"),
                        calls.index("update_video_status"))
        # The append happened (the episode is claimed
        # before the comparison judged it) and left the
        # queue.
        self.assertEqual(doc["published"][-1]["topic"],
                         "Some Topic")
        self.assertEqual(doc["published"][-1]["video_id"],
                         "VID")
        self.assertEqual(doc["queue"], [])
        # The verdict is bound into the record.
        record_line = [line for line in out.splitlines()
                       if line.startswith("VISIBILITY_RECORD ")]
        self.assertEqual(len(record_line), 1)
        record = json.loads(record_line[0][len(
            "VISIBILITY_RECORD "):])
        self.assertTrue(
            record["catalogue_verification"]["ok"])
        self.assertEqual(
            record["catalogue_verification"]["comparison"]
            ["unclaimed_uploads"], [])

    def test_fabricated_label_blocks_catalogue(self):
        # Verification round 2 (2026-12-05): the
        # entry's video_id is real and claimed, but its
        # topic label is fabricated — the title half of
        # the comparison must refuse before any
        # visibility change, in the same sequence.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            doc = json.loads(json.dumps(self.CATALOGUE))
            doc["published"][0]["topic"] = \
                "A Fabricated Label"
            catalogue.write_text(json.dumps(doc))
            calls, error, out, _doc = \
                self.run_visibility_on(catalogue,
                                       ["OLD1", "VID"])
            self.assertIsNotNone(error)
            self.assertIn("title_mismatches", str(error))
            self.assertNotIn("update_video_status", calls)

    def test_bare_year_label_blocks_catalogue(self):
        # Round 7 (re-attack A3): the entry's topic
        # replaced by the bare year '1929' — its digits
        # match the channel title 'The Crash of 1929'
        # exactly, and before this round the comparison
        # certified it (the number-link never required
        # the name to carry a content token of its
        # own). A bare number is not a name: the route
        # must refuse before any visibility call.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            doc = json.loads(json.dumps(self.CATALOGUE))
            doc["published"][0]["topic"] = "1929"
            catalogue.write_text(json.dumps(doc))
            calls, error, out, _doc = \
                self.run_visibility_on(catalogue,
                                       ["OLD1", "VID"])
            self.assertIsNotNone(error)
            self.assertIn("title_mismatches", str(error))
            self.assertNotIn("update_video_status", calls)

    def test_rerun_after_block_is_not_wedged(self):
        # A blocked publication appended the episode;
        # once the channel disagreement is resolved the
        # re-run must not refuse on its own append.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            calls1, error1, _o1, _d1 = self.run_visibility_on(
                catalogue,
                ["OLD1", "VID", "SIMULATED_NEW_PUBLICATION"])
            self.assertIsNotNone(error1)
            self.assertNotIn("update_video_status", calls1)
            calls2, error2, _o2, doc2 = \
                self.run_visibility_on(catalogue,
                                       ["OLD1", "VID"])
            self.assertIsNone(error2)
            self.assertIn("update_video_status", calls2)
            self.assertEqual(
                [e["topic"] for e in doc2["published"]],
                ["Crash of 1929", "Some Topic"])

    def test_e15_scheduling_without_catalogue_refuses(self):
        # Verification round 2, item 9: from episode 15
        # the catalogue step is mandatory on this route —
        # a status-only invocation (the route E14 was
        # scheduled through) refuses before any
        # visibility change.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            calls, error, _out, _doc = \
                self.run_visibility_on(
                    catalogue, ["OLD1", "VID"],
                    episode="e15-bank-holiday",
                    with_catalogue=False)
            self.assertIsNotNone(error)
            self.assertIn("catalogue step", str(error))
            self.assertIn("mandatory", str(error))
            self.assertNotIn("catalogue_step", calls)
            self.assertNotIn("update_video_status", calls)

    def test_e15_with_catalogue_publishes(self):
        # Item 9 control: the same episode WITH the
        # catalogue step in the invocation publishes, and
        # the fabricated cases still block (covered by
        # the tests above).
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            calls, error, _out, _doc = \
                self.run_visibility_on(
                    catalogue, ["OLD1", "VID"],
                    episode="e15-bank-holiday")
            self.assertIsNone(error)
            self.assertIn("catalogue_step", calls)
            self.assertIn("update_video_status", calls)

    def test_e14_without_catalogue_refuses(self):
        # Family 5: catalogue mandatory every packet.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            calls, error, _out, _doc = \
                self.run_visibility_on(
                    catalogue, ["OLD1", "VID"],
                    episode="e14-panic-1893",
                    with_catalogue=False)
            self.assertIsNotNone(error)
            self.assertIn("catalogue step", str(error))
            self.assertNotIn("update_video_status", calls)

    def test_e18_without_release_recompute_refuses(self):
        # WS4: from episode 18 the release recompute is
        # mandatory on this route — declarations alone
        # never publish.
        with tempfile.TemporaryDirectory() as tmp:
            catalogue = Path(tmp) / "catalogue.json"
            catalogue.write_text(json.dumps(self.CATALOGUE))
            calls, error, _out, _doc = \
                self.run_visibility_on(
                    catalogue, ["OLD1", "VID"],
                    episode="e18-continental-dollar",
                    with_release=False)
            self.assertIsNotNone(error)
            self.assertIn("release recompute is mandatory",
                          str(error))
            self.assertNotIn("update_video_status", calls)

    def test_unparseable_slug_without_catalogue_refuses(self):
        # Round 6 (re-attack A classes 3+4): an absent
        # or unparseable episode identity takes the
        # STRICTEST rule — before this round these slugs
        # skipped the mandate entirely and published
        # with no catalogue step.
        for slug in ("ep15-bank-holiday", "e15_bank_holiday",
                     "e15bank", "", None):
            with tempfile.TemporaryDirectory() as tmp:
                catalogue = Path(tmp) / "catalogue.json"
                catalogue.write_text(
                    json.dumps(self.CATALOGUE))
                calls, error, _out, _doc = \
                    self.run_visibility_on(
                        catalogue, ["OLD1", "VID"],
                        episode=slug, with_catalogue=False)
                self.assertIsNotNone(error, slug)
                self.assertIn("catalogue step",
                              str(error), slug)
                self.assertNotIn("update_video_status",
                                 calls, slug)


class UploadBindingTests(unittest.TestCase):
    """Migration step 5 (audit-6 attack #1): the upload-hash
    binding, end to end against REAL sealed records (the
    BoundaryTests fixture builder). The planted defect is a
    file swapped between the final check and the upload:
    cmd_upload with --state must refuse it before any network
    callable runs; the honest file uploads and its record
    carries BOTH hashes, equal; set-visibility shows both
    hashes in the visibility record and refuses an upload
    record that was never bound."""

    def _fixture(self, tmp):
        helper = BoundaryTests("test_state_record_happy_path")
        helper.setUp()
        self.addCleanup(helper._restore_env)
        return helper.build_record(
            tmp, package=helper.valid_package())

    def _run_upload(self, tmp, state, video):
        import contextlib
        import io
        import types
        calls = []

        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name)
                return result
            return _fn

        package = Path(tmp) / "package.md"
        package.write_text(PACKAGE, encoding="utf-8")
        record_out = Path(tmp) / "upload-record.json"
        args = types.SimpleNamespace(
            package=str(package), video=str(video),
            captions=None, thumbnail=None, title=None,
            state=str(state) if state else None,
            alignment=None,
            category_id=up.DEFAULT_CATEGORY_ID,
            client="client.json", token="token.json",
            record_out=str(record_out))
        error = None
        with mock.patch.object(up, "load_client", return_value={}), \
                mock.patch.object(up, "access_token",
                                  return_value="tok"), \
                mock.patch.object(
                    up, "verify_channel",
                    side_effect=recorder("verify_channel")), \
                mock.patch.object(
                    up, "resumable_upload",
                    side_effect=recorder("resumable_upload",
                                         "VID")):
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    up.cmd_upload(args)
                except up.UploadError as exc:
                    error = exc
        record = None
        if record_out.is_file():
            record = json.loads(
                record_out.read_text(encoding="utf-8"))
        return calls, error, record

    def test_upload_with_state_binds_both_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self._fixture(tmp)
            calls, error, record = self._run_upload(
                tmp, state, video)
            self.assertIsNone(error)
            self.assertEqual(
                calls, ["verify_channel", "resumable_upload"])
            self.assertIsNotNone(record)
            self.assertEqual(record["checked_sha256"],
                             BoundaryTests.VIDEO_SHA256)
            self.assertEqual(record["video_sha256"],
                             BoundaryTests.VIDEO_SHA256)

    def test_upload_swapped_file_refused_before_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, _video = self._fixture(tmp)
            swapped = Path(tmp) / "swapped.mp4"
            swapped.write_bytes(b"a different, unchecked render")
            calls, error, record = self._run_upload(
                tmp, state, swapped)
            self.assertIsNotNone(error)
            self.assertIn("not the checked file", str(error))
            self.assertEqual(calls, [])
            self.assertIsNone(record)

    def test_upload_missing_state_record_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            _state, video = self._fixture(tmp)
            calls, error, record = self._run_upload(
                tmp, Path(tmp) / "no-such-state.json", video)
            self.assertIsNotNone(error)
            self.assertIn("seal hash", str(error))
            self.assertEqual(calls, [])
            self.assertIsNone(record)

    def _run_visibility(self, tmp, state, video, up_rec_doc):
        import contextlib
        import io
        import types
        calls = []
        def recorder(name, result=None):
            def _fn(*a, **k):
                calls.append(name); return result
            return _fn
        up_rec = Path(tmp) / "upload-record.json"
        up_rec.write_text(json.dumps(up_rec_doc))
        catalogue = Path(tmp) / "catalogue.json"
        catalogue.write_text(json.dumps({"published": [], "queue": [
            {"topic": "Some Topic", "card_title": "X"}],
            "in_production": None}))
        args = types.SimpleNamespace(
            video_id="VID", video=str(video), state=str(state),
            upload_record=str(up_rec), captions="captions.srt",
            alignment="alignment.json", ruling=None, publish=False,
            publish_at="2027-01-05T21:00:00Z", thumbnail=None,
            catalogue=str(catalogue), catalogue_topic="Some Topic",
            client="client.json", token="token.json")
        error = None; out = io.StringIO()
        with mock.patch.object(up, "load_client", return_value={}), \
                mock.patch.object(up, "access_token", return_value="tok"), \
                mock.patch.object(up, "_release_recompute_step", return_value={"film_sha256": "a" * 64, "commit": "abc", "categories": {}, "cold_pass_by": "fixture"}), \
                mock.patch.object(up, "_approval_doc", return_value={"captions": {"file_sha256": "c" * 64}}), \
                mock.patch.object(up, "_assert_final_package_unchanged", return_value=None), \
                mock.patch.object(up, "verify_caption_binding", return_value={"captions_sha256": "c" * 64, "srt_bytes": b"srt", "final_package_sha256": json.loads(Path(state).read_text())["stages"]["final_package"]["sha256"]}), \
                mock.patch.object(up, "verify_captions", return_value=1), \
                mock.patch.object(up, "_catalogue_step", return_value={"ok": True, "topic": "Some Topic"}), \
                mock.patch.object(up, "_scheduled_publish_ats", return_value=[]), \
                mock.patch.object(up, "validate_publish_slot", return_value=None), \
                mock.patch.object(up, "verify_channel", side_effect=recorder("verify_channel")), \
                mock.patch.object(up, "update_video_status", side_effect=recorder("update_video_status", {"id": "VID", "status": {"privacyStatus": "private", "publishAt": "2027-01-05T21:00:00Z", "selfDeclaredMadeForKids": False}})):
            with contextlib.redirect_stdout(out):
                try:
                    up.cmd_set_visibility(args)
                except up.UploadError as exc:
                    error = exc
        record = None
        for line in out.getvalue().splitlines():
            if line.startswith("VISIBILITY_RECORD "):
                record = json.loads(line[len("VISIBILITY_RECORD "):])
        return calls, error, record

    def test_visibility_record_shows_both_hashes_equal(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self._fixture(tmp)
            digest = BoundaryTests.VIDEO_SHA256
            calls, error, record = self._run_visibility(
                tmp, state, video,
                {"kind": "youtube_upload_record",
                 "video_id": "VID",
                 "video_sha256": digest,
                 "checked_sha256": digest,
                 "captions_sha256": "c" * 64})
            self.assertIsNone(error)
            self.assertIn("update_video_status", calls)
            self.assertIsNotNone(record)
            self.assertEqual(record["checked_sha256"], digest)
            self.assertEqual(record["uploaded_sha256"], digest)

    def test_visibility_unbound_upload_record_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, video = self._fixture(tmp)
            digest = BoundaryTests.VIDEO_SHA256
            calls, error, record = self._run_visibility(
                tmp, state, video,
                {"kind": "youtube_upload_record",
                 "video_id": "VID",
                 "video_sha256": digest,
                 "captions_sha256": "c" * 64})
            self.assertIsNotNone(error)
            self.assertIn("checked_sha256", str(error))
            self.assertNotIn("update_video_status", calls)
            self.assertIsNone(record)


class RulingRouteTests(unittest.TestCase):
    """v2.12 item 6 (remainder): the ruling-accepting
    publish route. An episode published by hand under a
    recorded Gate-5 ruling (the E11/E12 pattern) has no
    sealed final_package; verify_state_record must accept
    a ruling record carrying the SAME content contract
    plus a ruling block, verify the full_render stage
    instead, and bind the ruling's own hash into the
    report. The seal verification itself is
    episode_state's tested surface and is seamed here
    (the B16-U / B17C precedent); every binding leg
    under test runs for real."""

    def setUp(self):
        import subprocess
        system_py = (Path(__file__).resolve().parents[1]
                     / "TOOLCHAIN" / "SYSTEM" / "scripts"
                     / "python")
        sys.path.insert(0, str(system_py))
        import episode_state as E
        na_spec = importlib.util.spec_from_file_location(
            "narration_alignment",
            Path(__file__).resolve().parents[1]
            / "TOOLCHAIN" / "FROZEN_FORMAT_V1" / "tools"
            / "narration_alignment.py")
        na = importlib.util.module_from_spec(na_spec)
        na_spec.loader.exec_module(na)
        self.E = E
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / 'e19-fixture'
        d.mkdir()
        self.dir = d
        self.video = d / "video.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error",
             "-f", "lavfi", "-i",
             "testsrc=duration=3:size=320x240:rate=30",
             "-f", "lavfi", "-i",
             "sine=frequency=440:duration=3",
             "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-shortest", str(self.video)],
            check=True)
        self.video_sha = hashlib.sha256(
            self.video.read_bytes()).hexdigest()
        narration = ("Alpha bravo charlie. "
                     "Delta echo foxtrot.")
        (d / "narration.txt").write_text(narration)
        atoms = [{"word": w, "start": i * 0.5,
                  "end": i * 0.5 + 0.5}
                 for i, w in enumerate(narration.split())]
        asr = json.dumps({"words": atoms}).encode()
        artifact = na.seal(na.build_alignment(
            narration.encode(), asr))
        self.align = d / "alignment.json"
        self.align.write_text(json.dumps(artifact))
        align_sha = hashlib.sha256(
            self.align.read_bytes()).hexdigest()
        srt = ("1\n00:00:00,000 --> 00:00:01,500\n"
               "Alpha bravo charlie.\n\n"
               "2\n00:00:01,500 --> 00:00:03,000\n"
               "Delta echo foxtrot.\n")
        self.srt = d / "captions.srt"
        self.srt.write_text(srt)
        self.srt_sha = hashlib.sha256(
            srt.encode()).hexdigest()
        render_doc = {"deliverable": {"sha256": self.video_sha}}
        (d / "full-render-record.json").write_text(
            json.dumps(render_doc))
        self.contract = {
            "qc_status": "QC complete",
            "gemini_qc_video_pass": {
                "attempts": ["fixture pass"],
                "budget_accounting": "fixture"},
            "deliverable": {"sha256": self.video_sha},
            "captions": {"file_sha256": self.srt_sha}}
        self.ruling_doc = dict(
            self.contract,
            ruling={"owner": "Nikita",
                    "basis": "Gate-5 ruling fixture: hand-"
                             "executed publication, E11/E12 "
                             "pattern"})
        self.ruling = d / "gate5-ruling.json"
        self._write_ruling(self.ruling_doc)
        self.stages = {
            stage: {"artifact": "full-render-record.json",
                    "sha256": hashlib.sha256(
                        json.dumps(render_doc).encode()
                    ).hexdigest()}
            for stage in E.STAGES}
        self.stages.update({
            "text_lock": {
                "artifact": "narration.txt",
                "sha256": hashlib.sha256(
                    narration.encode()).hexdigest()},
            "voice": {"checks": {
                "narration_alignment": {"sha256": align_sha}}},
            "full_render": {
                "artifact": "full-render-record.json",
                "sha256": hashlib.sha256(
                    json.dumps(render_doc).encode()
                ).hexdigest()}})
        self.state = d / "episode-state.json"
        self._write_state(self.stages)
        self.verified_stages = []
        original = E.verify_stage
        self.addCleanup(setattr, E, "verify_stage", original)
        E.verify_stage = lambda path, stage: \
            self.verified_stages.append(stage)

    def _write_ruling(self, doc):
        self.ruling.write_text(json.dumps(doc))
        self.ruling_sha = hashlib.sha256(
            self.ruling.read_bytes()).hexdigest()

    def _write_state(self, stages):
        state = {"schema": self.E.SCHEMA,
                 "episode": "e12-ruling-fixture",  # pre-flip legacy route
                 "stages": stages}
        state["state_sha256"] = self.E._seal(state)
        self.state.write_text(json.dumps(state))

    def test_ruling_route_refuses(self):
        with self.assertRaisesRegex(up.UploadError, "ruling route is deleted"):
            up.verify_state_record(self.state, self.video, ruling_path=self.ruling)
        self.assertEqual(self.verified_stages, [])

    def test_ruling_for_another_film_refuses(self):
        doc = dict(self.ruling_doc); doc["deliverable"] = {"sha256": "0" * 64}
        self._write_ruling(doc)
        with self.assertRaises(up.UploadError):
            up.verify_state_record(self.state, self.video, ruling_path=self.ruling)

    def test_ruling_without_ruling_block_refuses(self):
        self._write_ruling(dict(self.contract))
        with self.assertRaisesRegex(up.UploadError, "ruling route is deleted"):
            up.verify_state_record(self.state, self.video, ruling_path=self.ruling)

    def test_ruling_without_qc_accounting_still_refuses(self):
        doc = dict(self.ruling_doc)
        del doc["gemini_qc_video_pass"]; del doc["qc_status"]
        self._write_ruling(doc)
        with self.assertRaisesRegex(up.UploadError, "ruling route is deleted"):
            up.verify_state_record(self.state, self.video, ruling_path=self.ruling)

    def test_caption_binding_via_final_package(self):
        package = dict(self.contract)
        (self.dir / "final-package-record.json").write_text(json.dumps(package))
        stages = dict(self.stages)
        stages["final_package"] = {"artifact": "final-package-record.json",
            "sha256": hashlib.sha256(json.dumps(package).encode()).hexdigest()}
        self._write_state(stages)
        binding = up.verify_caption_binding(self.state, self.video, self.srt, self.align)
        self.assertEqual(binding["captions_sha256"], self.srt_sha)
        self.assertIsNone(binding["ruling_sha256"])
        self.assertEqual(binding["final_package_sha256"], stages["final_package"]["sha256"])

    def test_production_line_route_identity(self):
        package = dict(self.contract)
        (self.dir / "final-package-record.json").write_text(json.dumps(package))
        stages = dict(self.stages)
        stages["final_package"] = {"artifact": "final-package-record.json",
            "sha256": hashlib.sha256(json.dumps(package).encode()).hexdigest()}
        self._write_state(stages)
        report = up.verify_state_record(self.state, self.video)
        self.assertEqual(report["approval_route"], "production_line_all_stages")
        self.assertIsNone(report["ruling_sha256"])
        self.assertEqual(report["final_package_sha256"], stages["final_package"]["sha256"])
        self.assertEqual(self.verified_stages,
                         list(self.E.STAGES))


class FlipRouteTests(unittest.TestCase):
    """Era deletion families 5+6: the publish path
    enforces the production line for every packet:
    every stage must pass episode_state check under
    current rules; identity is hash-bound after."""

    def setUp(self):
        system_py = (Path(__file__).resolve().parents[1]
                     / "TOOLCHAIN" / "SYSTEM" / "scripts"
                     / "python")
        sys.path.insert(0, str(system_py))
        import episode_state as E
        self.E = E
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / 'e19-fixture'
        d.mkdir()
        self.dir = d
        self.video = d / "video.mp4"
        self.video.write_bytes(b"flip film bytes")
        self.video_sha = hashlib.sha256(
            b"flip film bytes").hexdigest()
        render_doc = {"deliverable": {"sha256": self.video_sha}}
        (d / "full-render-record.json").write_text(
            json.dumps(render_doc))
        stages = {"full_render": {
            "artifact": "full-render-record.json",
            "sha256": hashlib.sha256(
                json.dumps(render_doc).encode()).hexdigest(),
            "date": "2026-12-20"}}
        state = {"schema": E.SCHEMA,
                 "episode": "e18-continental-dollar",
                 "stages": stages}
        state["state_sha256"] = E._seal(state)
        self.state = d / "episode-state.json"
        self.state.write_text(json.dumps(state))
        # The old seal would refuse this packet (no
        # final_package, no QC contract); prove the flip
        # route never asks it.
        self.verified = []
        original = E.verify_stage
        self.addCleanup(setattr, E, "verify_stage", original)
        E.verify_stage = lambda path, stage: \
            self.verified.append(stage)

    def test_missing_stages_refuse_identity_still_hash(self):
        with self.assertRaisesRegex(up.UploadError,
                                    "no topic stage"):
            up.verify_state_record(self.state, self.video)
        self.assertEqual(self.verified, [])
        # Upload identity (checked deliverable) is
        # hash-only and asks no stage rules.
        self.assertEqual(
            up.checked_deliverable_sha256(self.state),
            self.video_sha)
        self.assertEqual(self.verified, [])

    def test_wrong_film_refuses_after_stage_checks(self):
        render_sha = hashlib.sha256(
            (self.dir / "full-render-record.json")
            .read_bytes()).hexdigest()
        stages = {stage: {
            "artifact": "full-render-record.json",
            "sha256": render_sha, "date": "2026-12-20"}
            for stage in self.E.STAGES}
        path = self._state("e18-continental-dollar", stages)
        other = self.dir / "other.mp4"
        other.write_bytes(b"other bytes")
        with self.assertRaisesRegex(up.UploadError,
                                    "does not match"):
            up.verify_state_record(path, other)
        self.assertEqual(self.verified,
                         list(self.E.STAGES))

    def test_release_recompute_forwards_audio_master(self):
        # set-visibility --audio-master must reach
        # release_check (which forwards it to
        # final_gates' sync_offset leg): the E18 refusal
        # read as a dropped flag, so pin the wiring.
        import types
        seen = {}

        class FakeReleaseCheck:
            class ReleaseRefused(ValueError):
                pass

            @staticmethod
            def release_check(release, video, verdicts,
                              plan_frames, audio_master=None,
                              repo=None, commit=None,
                              final_package_sha256=None):
                seen.update(
                    release=release, video=video,
                    verdicts=verdicts,
                    plan_frames=plan_frames,
                    audio_master=audio_master, repo=repo,
                    commit=commit,
                    final_package_sha256=
                    final_package_sha256)
                return {"film_sha256": "f" * 64,
                        "advisory_findings": [
                            "final_gates.loudness"],
                        "advisory_incomplete": [
                            "final_gates.av_parity"]}

        args = types.SimpleNamespace(
            release="release.json", video="film.mp4",
            verdicts=["verdicts.json"], plan_frames=100,
            audio_master="master.m4a", repo="repo",
            commit="abc123")
        report = {"episode": "e18-continental-dollar",
                  "video_sha256": "f" * 64,
                  "final_package_sha256": "e" * 64}
        import contextlib
        import io
        out = io.StringIO()
        with mock.patch.object(
                up, "_release_check_module",
                return_value=FakeReleaseCheck), \
                contextlib.redirect_stdout(out):
            result = up._release_recompute_step(args, report)
        # Tiering: the print names the tier-1
        # authorization and the advisory findings —
        # never an all-pass final_gates claim.
        self.assertIn("fifteen tier-1", out.getvalue())
        self.assertIn("final_gates.loudness",
                      out.getvalue())
        self.assertNotIn("final_gates PASS",
                         out.getvalue())
        self.assertEqual(result["film_sha256"], "f" * 64)
        self.assertEqual(seen["audio_master"], "master.m4a")
        self.assertEqual(seen["plan_frames"], 100)
        self.assertEqual(seen["final_package_sha256"],
                         "e" * 64)

    def _state(self, episode, stages):
        state = {"schema": self.E.SCHEMA,
                 "episode": episode, "stages": stages}
        state["state_sha256"] = self.E._seal(state)
        path = self.dir / "episode-state-x.json"
        path.write_text(json.dumps(state))
        return path

    def test_publish_refuses_missing_stage(self):
        # Family 6: a record with only full_render
        # cannot publish, whatever its episode.
        stages = {"full_render": {
            "artifact": "full-render-record.json",
            "sha256": "a" * 64, "date": "2026-12-20"}}
        path = self._state("e18-continental-dollar", stages)
        with self.assertRaisesRegex(
                up.UploadError, "no topic stage"):
            up.verify_state_record(path, self.video)

    def test_publish_verifies_every_stage(self):
        render_sha = hashlib.sha256(
            (self.dir / "full-render-record.json")
            .read_bytes()).hexdigest()
        stages = {stage: {
            "artifact": "full-render-record.json",
            "sha256": render_sha, "date": "2026-12-20"}
            for stage in self.E.STAGES}
        path = self._state("e18-continental-dollar", stages)
        report = up.verify_state_record(path, self.video)
        self.assertEqual(report["approval_route"],
                         "production_line_all_stages")
        self.assertEqual(self.verified,
                         list(self.E.STAGES))
        # Pre-final caption binding verifies through
        # full_render only.
        self.verified.clear()
        report = up.verify_state_record(
            path, self.video, publish=False)
        self.assertEqual(
            report["approval_route"],
            "production_line_through_full_render")
        self.assertEqual(
            self.verified,
            [st for st in self.E.STAGES
             if st != "final_package"])

    def test_unticked_stage_refuses_publish(self):
        # Real verify_stage: an unticked topic stage
        # refuses publication by name.
        stages = {stage: {
            "artifact": "full-render-record.json",
            "sha256": "a" * 64, "date": "2026-12-20"}
            for stage in self.E.STAGES}
        path = self._state("e18-continental-dollar", stages)
        # Real stage-rule computation.
        def real_verify(pth, stage):
            record = self.E.load(pth)
            errs = self.E.stage_rule_errors(
                record, stage, base=Path(pth).parent,
                record_path=pth)
            if errs:
                raise ValueError("; ".join(errs))
        self.E.verify_stage = real_verify
        with self.assertRaisesRegex(
                up.UploadError,
                "production line refuses publication"):
            up.verify_state_record(path, self.video)

    def test_era_keys_deleted(self):
        for name in ("FLIP_FROM_DATE", "FLIP_FROM_EPISODE",
                     "_flip_era", "LINE_ENFORCED_FROM_DATE",
                     "LINE_ENFORCED_FROM_EPISODE",
                     "_line_era"):
            self.assertFalse(hasattr(up, name), name)

    def test_studio_readback_producer(self):
        def http(method, url, headers):
            if "/videos?" in url:
                return 200, {}, json.dumps({"items": [{
                    "id": "VID",
                    "snippet": {
                        "title": "What Were Greenbacks?",
                        "channelId": "UCx",
                        "thumbnails": {
                            "default": {"url": "u"}}},
                    "status": {"privacyStatus": "private",
                               "publishAt": None},
                    "recordingDetails": {
                        "recordingDate": None},
                    "contentDetails": {
                        "duration": "PT10M5S"}}]}).encode()
            return 200, {}, json.dumps({"items": [{
                "id": "cap1",
                "snippet": {"language": "en",
                            "trackKind": "standard",
                            "isDraft": False}}]}).encode()
        record = up.studio_readback("tok", "VID", http=http)
        self.assertEqual(record["kind"],
                         "youtube_studio_readback")
        self.assertEqual(record["video_id"], "VID")
        self.assertEqual(record["captions"][0]
                         ["trackKind"], "standard")
        self.assertEqual(record["duration_seconds"], 605)
        with self.assertRaisesRegex(
                up.UploadError, "does not return exactly"):
            up.studio_readback("tok", "OTHER", http=http)

    def test_approval_doc_falls_back_to_full_render(self):
        # Batch 3 ordering: before final_package seals,
        # captions bind in the full-render record.
        render_doc = {
            "deliverable": {"sha256": self.video_sha},
            "captions": {"file_sha256": "9" * 64}}
        (self.dir / "full-render-record.json").write_text(
            json.dumps(render_doc))
        doc = up._approval_doc(self.state)
        self.assertEqual(
            up._bound_caption_sha(doc), "9" * 64)

    def test_flip_era_ruling_cannot_substitute(self):
        ruling = self.dir / "ruling.json"
        ruling.write_text(json.dumps(
            {"ruling": {"owner": "x", "basis": "y"}}))
        with self.assertRaisesRegex(
                up.UploadError, "ruling route is deleted"):
            up.verify_state_record(
                self.state, self.video, ruling_path=ruling)


class DefaultRepoTests(unittest.TestCase):
    def test_default_repo_is_kit_builder(self):
        # Studio retirement (2026-12-05): episode releases live on
        # kit-builder; the retired Studio repo must not be the
        # default target of any release read or download.
        self.assertEqual("mojeroshd/kit-builder", up.DEFAULT_REPO)


class ShortsRouteTests(unittest.TestCase):
    # Daily Shorts subcommand (owner order 2026-12-10): the runtime
    # upload_shorts.py driver folded into the gated youtube_upload
    # binding. Batch 1 (2026-12-11..17) is the proven shape.
    ITEM = {"file": "e13-short1.mp4", "date": "2026-12-11",
            "episode": "E13", "episode_id": "C-9568b9wqU",
            "title": "In 1933, keeping your own gold became a federal crime",
            "hook": "On April 5, 1933, holding gold back became a crime.",
            "hashtags": "#Shorts #Gold"}

    def test_publish_at_is_1620_new_york(self):
        # EST (batch 1) and EDT both land at 16:20 local.
        self.assertEqual("2026-12-11T21:20:00Z",
                         up.short_publish_at("2026-12-11"))
        self.assertEqual("2026-07-11T20:20:00Z",
                         up.short_publish_at("2026-07-11"))

    def test_metadata_copies_episode_tags_and_links_episode(self):
        meta = up.short_metadata(self.ITEM, {"C-9568b9wqU": ["gold"]})
        self.assertEqual(["gold"], meta["tags"])
        self.assertIn("https://www.youtube.com/watch?v=C-9568b9wqU",
                      meta["description"])
        body = up.build_video_body(meta,
                                   category_id=up.SHORTS_CATEGORY_ID)
        self.assertEqual("27", body["snippet"]["categoryId"])
        self.assertEqual("private", body["status"]["privacyStatus"])
        self.assertNotIn("publishAt", body["status"])

    def test_metadata_refuses_missing_tags(self):
        with self.assertRaisesRegex(up.UploadError, "no tags recorded"):
            up.short_metadata(self.ITEM, {})

    def test_plan_skips_uploaded_and_refuses_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            batch = Path(td)
            (batch / "e13-short1.mp4").write_bytes(b"x")
            plan = up.plan_shorts([self.ITEM], {}, batch)
            self.assertEqual("upload", plan[0][1])
            plan = up.plan_shorts(
                [self.ITEM], {"e13-short1.mp4": {"id": "gsDdvYzTe9w"}},
                batch)
            self.assertEqual("skip", plan[0][1])
            missing = dict(self.ITEM, file="nope.mp4")
            with self.assertRaisesRegex(up.UploadError, "missing"):
                up.plan_shorts([missing], {}, batch)



class PublishLaneTests(unittest.TestCase):
    """Two scheduling lanes (owner cadence + daily Shorts):
    longs Tue/Thu/Sat 16:00 America/New_York, Shorts daily
    16:20. Neither lane consumes the other's slot. Regression:
    a 16:20 Short on Thu 2026-12-17 refused the E18 long slot
    under the old one-video-per-date rule. December dates are
    EST (UTC-5): 16:00 ET = 21:00Z, 16:20 ET = 21:20Z."""

    LONG_THU = "2026-12-17T21:00:00Z"   # Thu 16:00 ET
    SHORT_THU = "2026-12-17T21:20:00Z"  # Thu 16:20 ET

    def test_long_thu_succeeds_with_short_same_day(self):
        up.validate_publish_slot(self.LONG_THU, [self.SHORT_THU],
                                 lane="long")
        # default lane is long (pre-lane callers unchanged)
        up.validate_publish_slot(self.LONG_THU, [self.SHORT_THU])

    def test_short_succeeds_with_long_same_day(self):
        up.validate_publish_slot(self.SHORT_THU, [self.LONG_THU],
                                 lane="short")

    def test_long_tue_and_sat_pass(self):
        up.validate_publish_slot("2026-12-15T21:00:00Z", [],
                                 lane="long")  # Tue
        up.validate_publish_slot("2026-12-19T21:00:00Z", [],
                                 lane="long")  # Sat

    def test_long_refused_on_non_tue_thu_sat(self):
        for day in ("2026-12-14", "2026-12-16", "2026-12-18",
                    "2026-12-20"):  # Mon, Wed, Fri, Sun
            with self.assertRaisesRegex(up.UploadError,
                                        "Tue/Thu/Sat"):
                up.validate_publish_slot(f"{day}T21:00:00Z", [],
                                         lane="long")

    def test_long_refused_when_long_slot_occupied(self):
        with self.assertRaisesRegex(up.UploadError, "already held"):
            up.validate_publish_slot(self.LONG_THU, [self.LONG_THU],
                                     lane="long")

    def test_short_daily_any_weekday_and_occupied_refused(self):
        # Wed: no long that day, Short still schedules.
        up.validate_publish_slot("2026-12-16T21:20:00Z",
                                 ["2026-12-16T21:00:00Z"],
                                 lane="short")
        with self.assertRaisesRegex(up.UploadError, "already held"):
            up.validate_publish_slot(self.SHORT_THU, [self.SHORT_THU],
                                     lane="short")

    def test_lane_times_are_not_interchangeable(self):
        with self.assertRaisesRegex(up.UploadError, "not 16:00"):
            up.validate_publish_slot(self.SHORT_THU, [], lane="long")
        with self.assertRaisesRegex(up.UploadError,
                                    "not 16:20 or 20:20"):
            up.validate_publish_slot(self.LONG_THU, [], lane="short")

    def test_two_shorts_a_day_distinct_slots(self):
        # Owner order 2026-12-13: 16:20 + 20:20 ET coexist;
        # a third/duplicate/off-slot Short still refuses.
        evening = "2026-12-17T01:20:00Z"  # 20:20 ET Dec 16
        up.validate_publish_slot(evening, ["2026-12-16T21:20:00Z"],
                                 lane="short")
        up.validate_publish_slot("2026-12-16T21:20:00Z", [evening],
                                 lane="short")
        with self.assertRaisesRegex(up.UploadError, "already held"):
            up.validate_publish_slot(evening, [evening], lane="short")
        with self.assertRaisesRegex(up.UploadError,
                                    "not 16:20 or 20:20"):
            up.validate_publish_slot("2026-12-16T23:20:00Z", [],
                                     lane="short")
        self.assertEqual("2026-12-17T01:20:00Z",
                         up.short_publish_at("2026-12-16", slot=2))
        with self.assertRaisesRegex(up.UploadError, "slot 3"):
            up.short_publish_at("2026-12-16", slot=3)

    def test_unknown_time_video_blocks_both_lanes(self):
        # 15:00 ET same date: no known lane — fail closed.
        stray = "2026-12-17T20:00:00Z"
        for publish_at, lane in ((self.LONG_THU, "long"),
                                 (self.SHORT_THU, "short")):
            with self.assertRaisesRegex(up.UploadError,
                                        "already held"):
                up.validate_publish_slot(publish_at, [stray],
                                         lane=lane)

    def test_unknown_lane_refused(self):
        with self.assertRaisesRegex(up.UploadError, "unknown publish lane"):
            up.validate_publish_slot(self.LONG_THU, [], lane="medium")

    def test_lanes_hold_in_edt(self):
        # Thu 2026-07-16, EDT (UTC-4): 16:00 ET = 20:00Z.
        up.validate_publish_slot("2026-07-16T20:00:00Z",
                                 ["2026-07-16T20:20:00Z"],
                                 lane="long")
        up.validate_publish_slot("2026-07-16T20:20:00Z",
                                 ["2026-07-16T20:00:00Z"],
                                 lane="short")

    def _run_shorts(self, items, scheduled):
        """cmd_shorts with the network mocked; returns
        (error, uploaded_publish_ats)."""
        import types
        with tempfile.TemporaryDirectory() as td:
            batch = Path(td)
            for item in items:
                (batch / item["file"]).write_bytes(b"x")
            (batch / "manifest.json").write_text(json.dumps(items))
            tags = batch / "tags.json"
            tags.write_text(json.dumps({"EPID": ["gold"]}))
            args = types.SimpleNamespace(
                batch_dir=str(batch), tags=str(tags),
                dry_run=False, client="c", token="t")
            sent = []

            def fake_update(token, video_id, publish_at=None,
                            _gate=None):
                sent.append(publish_at)
                return {"status": {"publishAt": publish_at}}

            def fake_http(method, url, headers=None, body=None):
                if method == "PUT":
                    return 200, {}, b"{}"
                payload = {"items": [{
                    "id": "VID", "snippet": {"title": "t"},
                    "status": {"privacyStatus": "private",
                               "publishAt": sent[-1] if sent else None},
                    "recordingDetails": {}}]}
                return 200, {}, json.dumps(payload).encode()

            error = None
            with mock.patch.object(up, "load_client",
                                   return_value={}), \
                    mock.patch.object(up, "access_token",
                                      return_value="tok"), \
                    mock.patch.object(up, "verify_channel"), mock.patch.object(up, "_probe_short_file", return_value=None), \
                    mock.patch.object(
                        up, "_scheduled_publish_ats",
                        return_value=list(scheduled)), \
                    mock.patch.object(
                        up, "resumable_upload",
                        return_value="VID") as upload, \
                    mock.patch.object(up, "update_video_status",
                                      side_effect=fake_update), \
                    mock.patch.object(up, "http_request",
                                      side_effect=fake_http):
                try:
                    up.cmd_shorts(args)
                except up.UploadError as exc:
                    error = exc
            return error, sent, upload.call_count

    _SHORT_ITEM = {"file": "s1.mp4", "date": "2026-12-17",
                   "episode": "E18", "episode_id": "EPID",
                   "title": "t", "hook": "h", "hashtags": "#Shorts"}

    def test_cmd_shorts_unaffected_by_long_same_day(self):
        error, sent, uploads = self._run_shorts(
            [self._SHORT_ITEM], scheduled=[self.LONG_THU])
        self.assertIsNone(error)
        self.assertEqual(sent, [self.SHORT_THU])
        self.assertEqual(uploads, 1)

    def test_cmd_shorts_refused_when_short_slot_taken(self):
        error, sent, uploads = self._run_shorts(
            [self._SHORT_ITEM], scheduled=[self.SHORT_THU])
        self.assertIsNotNone(error)
        self.assertIn("already held", str(error))
        self.assertEqual((sent, uploads), ([], 0))

    def test_cmd_shorts_duplicate_date_in_batch_refused_first(self):
        dupe = dict(self._SHORT_ITEM, file="s2.mp4")
        error, sent, uploads = self._run_shorts(
            [self._SHORT_ITEM, dupe], scheduled=[])
        self.assertIsNotNone(error)
        self.assertIn("already held", str(error))
        # pre-flight: nothing uploaded before the refusal
        self.assertEqual((sent, uploads), ([], 0))

if __name__ == "__main__":
    unittest.main()
