#!/usr/bin/env python3
"""Claim gate: the only status sentence the agent may say to the owner.

Reads real state itself -- GitHub PR head, Checks API check-runs (never
the combined commit status, which misses Actions check-runs), reviews,
a defect list, and hash-chained dispatch receipts -- and outputs
PLANNED / PARTIAL (n of N), open: ... / DONE, evidence: ...
A DONE/green/sent claim is REFUSED (exit 2) when any evidence is red,
pending, absent, stale, bound to a different head, CHANGES_REQUESTED,
an open defect exists, or a dispatch receipt is missing/stale/mismatched
or its remote id cannot be re-read.  --watch polls to a terminal state
instead of parking the claim for a later hour.  --fa prints the Persian
sentence with no hashes.  `say` additionally logs the claim (allowed or
refused) to .claim-gate/claims.jsonl (gitignored runtime state).

Examples:
  claim_gate.py check --repo mojeroshd/kit-builder --pr 14 --claim done
  claim_gate.py check --repo mojeroshd/kit-builder --pr 14 --claim green \
      --expect-head <sha> --watch --fa
  claim_gate.py say --claim sent --sent-to coderabbit \
      --sent-what "review request PR #14"
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dispatch_receipt import read_receipts, verify_chain  # noqa: E402

DEFAULT_CHECKS = ("gate-suites", "edge-grid", "docpage-motion")
DEFAULT_RECEIPTS = ".claim-gate/receipts.jsonl"
DEFAULT_LOG = ".claim-gate/claims.jsonl"
PASS_CONCLUSIONS = ("success", "neutral")


# ---------------------------------------------------------------- state
def gh_get(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": "claim-gate"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_state(repo, pr):
    pull = gh_get(f"/repos/{repo}/pulls/{pr}")
    head = pull["head"]["sha"]
    # Checks API only; combined status does not carry Actions check-runs.
    runs = gh_get(f"/repos/{repo}/commits/{head}/check-runs"
                  "?per_page=100")["check_runs"]
    reviews = gh_get(f"/repos/{repo}/pulls/{pr}/reviews?per_page=100")
    return {
        "repo": repo, "pr": pr, "head_sha": head,
        "pr_state": pull["state"], "merged": bool(pull.get("merged")),
        "check_runs": [{"name": r["name"], "status": r["status"],
                        "conclusion": r["conclusion"]} for r in runs],
        "reviews": [{"state": r["state"], "commit_id": r["commit_id"],
                     "user": (r.get("user") or {}).get("login", "")}
                    for r in reviews],
    }


def remote_reread(repo, receipt):
    """Re-read a github_comment receipt's remote id; True if it exists."""
    if receipt.get("provider") != "github_comment" or not repo:
        return None  # not remotely re-readable here
    try:
        gh_get(f"/repos/{repo}/issues/comments/{receipt['remote_id']}")
        return True
    except Exception:
        return False


def read_defects(path):
    """Defect file: JSON {total, open:[names]} or lines, open = '- [ ]'."""
    if not path:
        return {"total": 0, "open": []}
    text = Path(path).read_text(encoding="utf-8")
    try:
        d = json.loads(text)
        return {"total": int(d.get("total", len(d.get("open", [])))),
                "open": list(d.get("open", []))}
    except ValueError:
        open_items = [ln[5:].strip() for ln in text.splitlines()
                      if ln.strip().startswith("- [ ]")]
        total = sum(1 for ln in text.splitlines()
                    if ln.strip().startswith(("- [ ]", "- [x]")))
        return {"total": total, "open": open_items}


# ------------------------------------------------------------- evaluate
def evaluate(state, claim, required_checks=DEFAULT_CHECKS,
             expect_head=None, defects=None, receipts=None,
             sent_to=None, sent_what=None, require_review=False,
             max_receipt_age_h=24.0, now=None, remote_ok=None):
    """Return dict(status, n, N, open_items, evidence, allowed)."""
    defects = defects or {"total": 0, "open": []}
    receipts = receipts or []
    now = now or datetime.now(timezone.utc)
    open_items, evidence = [], []
    total = 0

    if claim == "planned":
        return {"status": "PLANNED", "n": 0, "N": 0, "open_items": [],
                "evidence": [], "allowed": True}

    head = state.get("head_sha", "") if state else ""

    if claim in ("done", "green"):
        if not state:
            open_items.append("no PR state read")
            total += 1
        else:
            total += 1
            if expect_head and expect_head != head:
                open_items.append(
                    f"stale head: claim bound to {expect_head[:8]}, "
                    f"PR head is {head[:8]}")
            else:
                evidence.append(f"head {head[:8]}")
            runs = {r["name"]: r for r in state.get("check_runs", [])}
            for name in required_checks:
                total += 1
                r = runs.get(name)
                if r is None:
                    open_items.append(f"check {name} absent")
                elif r["status"] != "completed":
                    open_items.append(f"check {name} {r['status']}")
                elif r["conclusion"] not in PASS_CONCLUSIONS:
                    open_items.append(
                        f"check {name} {r['conclusion']}")
                else:
                    evidence.append(f"{name} success")
            # Latest review per user on this head decides.
            latest = {}
            for rv in state.get("reviews", []):
                if rv.get("commit_id") == head:
                    latest[rv.get("user", "")] = rv["state"]
            total += 1
            if "CHANGES_REQUESTED" in latest.values():
                open_items.append("review CHANGES_REQUESTED on head")
            elif require_review and not (
                    set(latest.values()) & {"APPROVED", "COMMENTED"}):
                open_items.append("no clean review on head")
            elif latest:
                evidence.append("review " + ",".join(
                    sorted(set(latest.values()))))
            total += defects["total"]
            for name in defects["open"]:
                open_items.append(f"open defect: {name}")

    if claim == "sent":
        total += 1
        problems = verify_chain(receipts)
        match = [r for r in receipts
                 if r.get("to") == sent_to
                 and (not sent_what or r.get("what") == sent_what)]
        if problems:
            open_items.append("receipt chain broken: "
                              + "; ".join(problems))
        elif not match:
            open_items.append(
                f"no dispatch receipt for {sent_to!r}"
                + (f" / {sent_what!r}" if sent_what else ""))
        else:
            r = match[-1]
            try:
                ts = datetime.fromisoformat(r["ts"])
                age_h = (now - ts).total_seconds() / 3600
            except (KeyError, ValueError):
                age_h = None
            if age_h is None or age_h > max_receipt_age_h:
                open_items.append("dispatch receipt stale or undated")
            elif remote_ok is False:
                open_items.append(
                    "receipt remote id cannot be re-read")
            else:
                evidence.append(
                    f"receipt {r['provider']}:{r['remote_id']} "
                    f"to {r['to']}")

    n = max(total - len(open_items), 0)
    if claim == "partial":
        return {"status": "PARTIAL", "n": n, "N": total,
                "open_items": open_items, "evidence": evidence,
                "allowed": True}
    if open_items:
        return {"status": "PARTIAL", "n": n, "N": total,
                "open_items": open_items, "evidence": evidence,
                "allowed": False}
    return {"status": "DONE", "n": total, "N": total, "open_items": [],
            "evidence": evidence, "allowed": True}


def render(result, fa=False):
    if fa:
        if result["status"] == "DONE":
            return "انجام شد"
        if result["status"] == "PLANNED":
            return "برنامه‌ریزی‌شده"
        open_fa = [re.sub(r"\b[0-9a-f]{7,40}\b", "", o).strip(" :")
                   for o in result["open_items"]]
        return (f"نیمه‌کاره ({result['n']} از {result['N']})، مونده: "
                + "؛ ".join(open_fa))
    if result["status"] == "DONE":
        return "DONE, evidence: " + "; ".join(result["evidence"])
    if result["status"] == "PLANNED":
        return "PLANNED"
    return (f"PARTIAL ({result['n']} of {result['N']}), open: "
            + "; ".join(result["open_items"]))


def terminal(state, required_checks):
    runs = {r["name"]: r for r in state.get("check_runs", [])}
    return all(name in runs and runs[name]["status"] == "completed"
               for name in required_checks)


# ------------------------------------------------------------------ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "say"))
    ap.add_argument("--claim", required=True,
                    choices=("done", "green", "sent", "partial",
                             "planned"))
    ap.add_argument("--repo")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--expect-head")
    ap.add_argument("--checks", default=",".join(DEFAULT_CHECKS),
                    help="comma-separated required check-run names")
    ap.add_argument("--require-review", action="store_true")
    ap.add_argument("--defects", help="defect list file (JSON or md)")
    ap.add_argument("--receipts", default=DEFAULT_RECEIPTS)
    ap.add_argument("--sent-to")
    ap.add_argument("--sent-what")
    ap.add_argument("--max-receipt-age-h", type=float, default=24.0)
    ap.add_argument("--state-file",
                    help="fixture state JSON instead of GitHub (tests)")
    ap.add_argument("--watch", action="store_true",
                    help="poll until checks terminal, then judge")
    ap.add_argument("--interval", type=float, default=30.0)
    ap.add_argument("--timeout", type=float, default=3600.0)
    ap.add_argument("--fa", action="store_true")
    ap.add_argument("--log", default=DEFAULT_LOG)
    args = ap.parse_args(argv)
    required = tuple(c.strip() for c in args.checks.split(",") if c.strip())

    state = None
    if args.state_file:
        state = json.loads(Path(args.state_file).read_text("utf-8"))
    elif args.repo and args.pr:
        deadline = time.time() + args.timeout
        while True:
            try:
                state = fetch_state(args.repo, args.pr)
            except Exception as exc:  # unreadable state refuses, never passes
                print(f"REFUSED claim {args.claim!r}; GitHub state "
                      f"unreadable ({exc}); allowed sentence: "
                      + render({"status": "PARTIAL", "n": 0, "N": 1,
                                "open_items": ["state unreadable"]},
                               fa=args.fa), file=sys.stderr)
                return 2
            if not args.watch or terminal(state, required):
                break
            if time.time() >= deadline:
                break
            time.sleep(args.interval)

    receipts = read_receipts(args.receipts)
    remote_ok = None
    if args.claim == "sent" and receipts and not args.state_file:
        match = [r for r in receipts if r.get("to") == args.sent_to]
        if match:
            remote_ok = remote_reread(args.repo, match[-1])
    elif args.claim == "sent" and state is not None:
        remote_ok = state.get("remote_ok")

    result = evaluate(
        state, args.claim, required_checks=required,
        expect_head=args.expect_head, defects=read_defects(args.defects),
        receipts=receipts, sent_to=args.sent_to,
        sent_what=args.sent_what, require_review=args.require_review,
        max_receipt_age_h=args.max_receipt_age_h, remote_ok=remote_ok)
    sentence = render(result, fa=args.fa)
    if args.mode == "say":
        log = Path(args.log)
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"),
                "claim": args.claim, "allowed": result["allowed"],
                "sentence": sentence,
                "head": (state or {}).get("head_sha", "")},
                ensure_ascii=False) + "\n")
    if result["allowed"]:
        print(sentence)
        return 0
    print(f"REFUSED claim {args.claim!r}; allowed sentence: {sentence}",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
