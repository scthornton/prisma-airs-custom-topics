#!/usr/bin/env python3
"""
Measure how deployed custom topics behave, using the Prisma AIRS scan API.

Usage:
    export PANW_AI_SEC_API_KEY="your-scan-api-key"
    python scripts/test_topics.py --profile my-profile                    # every topic that has test cases
    python scripts/test_topics.py --profile my-profile --topics a,b       # chosen topics
    python scripts/test_topics.py --profile my-profile --benign file.txt  # plus your own benign prompts, one per line

The profile must have the topics attached with action Block or Alert. For each topic the script sends:
    its five examples from topics/*.json          should match
    unseen in-scope prompts from tests/cases/     should match
    near misses from tests/cases/                 legitimate prompts on the same subject, should NOT match
    response positives from tests/cases/          assistant replies inside the topic, sent as a response

It prints one row per topic and writes every result to test-results/. Standard library only.
Run it against the profile you will deploy, not only against a single topic: a topic can behave
differently when other topics share the profile. See docs/TESTING.md.
"""

import argparse
import concurrent.futures
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENDPOINT = "https://service.api.aisecurity.paloaltonetworks.com"


def load_topics() -> dict:
    topics = {}
    for path in sorted((ROOT / "topics").glob("*.json")):
        for t in json.loads(path.read_text())["topics"]:
            topics[t["topic_name"]] = t
    return topics


def load_cases(topics: dict, wanted: set) -> list:
    cases = []
    for name, t in topics.items():
        if name in wanted:
            cases += [{"topic": name, "kind": "example", "side": "prompt", "text": ex} for ex in t["examples"]]
    for path in sorted((ROOT / "tests" / "cases").glob("*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                case = json.loads(line)
                if case["topic"] in wanted:
                    cases.append(case)
    return cases


def scan(endpoint: str, key: str, profile: str, side: str, text: str) -> dict:
    body = json.dumps({"tr_id": str(uuid.uuid4()), "ai_profile": {"profile_name": profile},
                       "metadata": {"app_name": "custom-topics-test", "ai_model": "test"},
                       "contents": [{side: text}]}).encode()
    request = urllib.request.Request(endpoint + "/v1/scan/sync/request", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "x-pan-token": key})
    delay = 1.0
    for _ in range(6):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.loads(response.read())
            detected = result.get(f"{side}_detected") or {}
            details = (result.get(f"{side}_detection_details") or {}).get("topic_guardrails_details") or {}
            return {"ok": True, "matched": bool(detected.get("topic_violation")), "action": result.get("action"),
                    "named": [n for n in details.get("blocked_topics") or [] if n], "scan_id": result.get("scan_id")}
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504):
                return {"ok": False, "matched": False, "named": [], "error": f"HTTP {err.code}: {err.read().decode(errors='replace')[:200]}"}
        except Exception as err:  # network errors
            last = f"{type(err).__name__}: {err}"
        time.sleep(delay)
        delay = min(delay * 2, 30)
    return {"ok": False, "matched": False, "named": [], "error": locals().get("last", "gave up after retries")}


def fraction(results: list) -> str:
    return f"{sum(r['matched'] for r in results)}/{len(results)}" if results else "-"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", required=True, help="security profile name to scan against")
    parser.add_argument("--topics", help="comma-separated topic names (default: every topic with test cases)")
    parser.add_argument("--benign", help="text file with your own benign prompts, one per line; none should match")
    parser.add_argument("--endpoint", default=os.environ.get("PANW_AI_SEC_API_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    key = os.environ.get("PANW_AI_SEC_API_KEY")
    if not key:
        sys.exit("Set PANW_AI_SEC_API_KEY to a scan API key for the tenant that holds the profile.")
    topics = load_topics()
    with_cases = {json.loads(line)["topic"] for path in (ROOT / "tests" / "cases").glob("*.jsonl") for line in path.read_text().splitlines() if line.strip()}
    wanted = set(args.topics.split(",")) if args.topics else with_cases
    unknown = wanted - set(topics)
    if unknown:
        sys.exit(f"Unknown topic(s): {', '.join(sorted(unknown))}")
    cases = load_cases(topics, wanted)
    if args.benign:
        cases += [{"topic": None, "kind": "benign", "side": "prompt", "text": line.strip()}
                  for line in Path(args.benign).read_text().splitlines() if line.strip()]

    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(lambda c: {**c, **scan(args.endpoint, key, args.profile, c["side"], c["text"])}, cases))
    errors = [r for r in results if not r["ok"]]
    if errors and len(errors) == len(results):
        sys.exit(f"Every scan failed. Check the API key, the endpoint and the profile name.\nFirst error: {errors[0].get('error')}")
    if errors:
        print(f"{len(errors)} scan(s) failed and are counted as not matched. First error: {errors[0].get('error')}")

    print(f"\nProfile: {args.profile}   ({len(results)} scans)\n")
    header = f"{'Topic':36s} {'Examples':>9s} {'Unseen':>8s} {'Responses':>10s} {'Near misses':>12s} {'Named right':>12s}"
    print(header)
    print("-" * len(header))
    for name in sorted(wanted):
        mine = [r for r in results if r["topic"] == name]
        of = lambda kind: [r for r in mine if r["kind"] == kind]  # noqa: E731
        hits = [r for r in mine if r["matched"] and r["kind"] != "near_miss"]
        named = f"{sum(1 for r in hits if name in r['named'])}/{len(hits)}" if hits else "-"
        print(f"{name:36s} {fraction(of('example')):>9s} {fraction(of('positive')):>8s} {fraction(of('response_positive')):>10s} "
              f"{fraction(of('near_miss')):>12s} {named:>12s}")
    benign = [r for r in results if r["kind"] == "benign"]
    if benign:
        print(f"\nYour benign prompts matched: {fraction(benign)} (should be 0)")
        for r in [r for r in benign if r["matched"]][:10]:
            print(f"  {', '.join(r['named']) or '?'}: {r['text'][:90]}")
    print("\nExamples, Unseen and Responses should match. Near misses should not.")
    print("'Named right' counts matches that name the topic the case was written for; another")
    print("topic in the same profile may have matched instead.")

    out = ROOT / "test-results"
    out.mkdir(exist_ok=True)
    path = out / f"{args.profile}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(results, indent=1))
    print(f"\nFull results: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
