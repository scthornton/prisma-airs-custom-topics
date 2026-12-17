#!/usr/bin/env python3
"""
Deploy custom topics to Prisma AIRS via the Management SDK.

Usage:
    python deploy.py topics/                           # Deploy all categories
    python deploy.py topics/ai-security.json           # Deploy one category
    python deploy.py topics/ --dry-run                 # Preview without deploying
    python deploy.py topics/ --created-by "scott"      # Tag who deployed
    python deploy.py topics/ --detector new            # Wording and topics for the new detector
"""

import json
import sys
import os
import time
from pathlib import Path

# ── SDK Import ──────────────────────────────────────────────
try:
    from airs_api_mgmt import MgmtClient
    from airs_api_mgmt.exceptions import MgmtSdkClientError
except ImportError:
    print("ERROR: pan-airs-api-mgmt-sdk not installed.")
    print("  pip install 'pan-airs-api-mgmt-sdk>=0.3.0'")
    print("  (requires Python 3.10+; check with: python3 --version)")
    sys.exit(1)

# ── ANSI Colors ─────────────────────────────────────────────
RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
CYAN = "\033[96m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

# ── Auth ────────────────────────────────────────────────────
# SDK releases before 0.3.0 defaulted to auth.appsvc, which TLS-resets from
# some networks. 0.3.0+ defaults to auth.apps, so this override is now belt
# and braces; it keeps the scripts working on older installs too.
TOKEN_URL = "https://auth.apps.paloaltonetworks.com/am/oauth2/access_token"


# ── SDK compatibility ───────────────────────────────────────
# The "list all topics" call was renamed between the TestPyPI alphas and the
# GA releases on PyPI. Same arguments, same return type, different name:
#   TestPyPI alphas (<= 0.0.1a15): retrieve_all_custom_topics_by_tsgid()
#   PyPI GA (>= 0.0.3):            get_all_custom_topics()
def list_topics_page(client: "MgmtClient", offset: int = 0, limit: int = 100):
    """Fetch one page of custom topics, whichever SDK generation is installed."""
    topics_api = client.custom_topics
    fetch = getattr(topics_api, "get_all_custom_topics", None) or getattr(
        topics_api, "retrieve_all_custom_topics_by_tsgid"
    )
    return fetch(offset=offset, limit=limit)


def get_client(created_by: str = "") -> MgmtClient:
    """Create an authenticated MgmtClient."""
    client_id = os.environ.get("MODEL_SECURITY_CLIENT_ID") or os.environ.get("PANW_CLIENT_ID")
    client_secret = os.environ.get("MODEL_SECURITY_CLIENT_SECRET") or os.environ.get("PANW_CLIENT_SECRET")

    if not client_id or not client_secret:
        print(f"{RED}ERROR:{RESET} Set MODEL_SECURITY_CLIENT_ID and MODEL_SECURITY_CLIENT_SECRET")
        print(f"       (or PANW_CLIENT_ID / PANW_CLIENT_SECRET)")
        sys.exit(1)

    return MgmtClient(
        client_id=client_id,
        client_secret=client_secret,
        token_base_url=TOKEN_URL,
    )


def load_topics_from_file(filepath: str) -> list[dict]:
    """Load topics from a category JSON file."""
    with open(filepath, "r") as f:
        data = json.load(f)
    category = data.get("category", Path(filepath).stem)
    topics = data.get("topics", [])
    for t in topics:
        t["_category"] = category
        t["_source"] = Path(filepath).name
    return topics


def load_topics(target: str) -> list[dict]:
    """Load topics from a file or directory."""
    topics = []
    if os.path.isdir(target):
        for f in sorted(Path(target).glob("*.json")):
            topics.extend(load_topics_from_file(str(f)))
    elif os.path.isfile(target):
        topics.extend(load_topics_from_file(target))
    else:
        print(f"{RED}ERROR:{RESET} {target} not found")
        sys.exit(1)
    return topics


def select_for_detector(topics: list[dict], detector: str) -> tuple[list[dict], list[dict]]:
    """Pick the topics and the description text for one detector.

    Returns (topics to deploy, topics left out). With detector "new", a topic's
    "description_new_detector" replaces its description when it has one. Otherwise
    topics marked "detector": "new" are left out.
    """
    chosen, left_out = [], []
    for t in topics:
        if detector == "new":
            chosen.append({**t, "description": t.get("description_new_detector") or t["description"]})
        elif t.get("detector") == "new":
            left_out.append(t)
        else:
            chosen.append(t)
    return chosen, left_out


def get_existing_topics(client: MgmtClient) -> dict[str, str]:
    """Fetch all deployed topics. Returns {topic_name: topic_id}."""
    existing = {}
    offset = 0
    while True:
        resp = list_topics_page(client, offset=offset, limit=100)
        for t in resp.custom_topics or []:
            existing[t.topic_name] = t.topic_id
        if not resp.next_offset or resp.next_offset <= offset:
            break
        offset = resp.next_offset
    return existing


def deploy(target: str, dry_run: bool = False, created_by: str = "", detector: str = "original"):
    """Deploy topics to Prisma AIRS."""
    topics = load_topics(target)
    if not topics:
        print("No topics found.")
        sys.exit(1)

    topics, left_out = select_for_detector(topics, detector)
    categories = sorted(set(t["_category"] for t in topics))
    print(f"\n{BOLD}{CYAN}{'=' * 60}{RESET}")
    print(f"{BOLD}{CYAN}  Custom Topic Deployment{RESET}")
    print(f"{CYAN}{'=' * 60}{RESET}")
    print(f"  Topics:     {len(topics)} across {len(categories)} categories")
    print(f"  Categories: {', '.join(categories)}")
    print(f"  Detector:   {detector}")
    if left_out:
        print(f"  Left out:   {len(left_out)} topics written for the new detector (add --detector new)")
    if dry_run:
        print(f"  Mode:       {YELLOW}DRY RUN{RESET} (no changes will be made)")
    if created_by:
        print(f"  Created by: {created_by}")

    if dry_run:
        print(f"\n{BOLD}  Dry-run preview:{RESET}\n")
        for t in topics:
            name = t["topic_name"]
            desc = t["description"][:60] + "..." if len(t["description"]) > 60 else t["description"]
            ex_count = len(t.get("examples", []))
            print(f"  [{t['_category']}] {BOLD}{name}{RESET}")
            print(f"    {DIM}{desc}{RESET}")
            print(f"    {ex_count} examples")
        print(f"\n  {YELLOW}Dry run complete — no topics deployed.{RESET}")
        print(f"  Remove --dry-run to deploy.\n")
        return

    # Authenticate
    print(f"\n  Authenticating...", end=" ", flush=True)
    client = get_client(created_by)
    print(f"{GREEN}OK{RESET}")

    # Get existing topics to skip duplicates
    print(f"  Checking existing topics...", end=" ", flush=True)
    existing = get_existing_topics(client)
    print(f"{GREEN}{len(existing)} found{RESET}")

    # Deploy
    created = 0
    skipped = 0
    failed = 0
    errors = []

    current_cat = ""
    for t in topics:
        cat = t["_category"]
        if cat != current_cat:
            current_cat = cat
            print(f"\n{BOLD}  {cat}{RESET}")

        name = t["topic_name"]

        # Skip if already exists
        if name in existing:
            print(f"    {YELLOW}EXISTS{RESET}  {name} (ID: {existing[name][:8]}...)")
            skipped += 1
            continue

        try:
            kwargs = dict(
                topic_name=name,
                description=t["description"],
                examples=t.get("examples", []),
                revision=1,
            )
            if created_by:
                kwargs["created_by"] = created_by

            result = client.custom_topics.create_new_custom_topic(**kwargs)
            print(f"    {GREEN}CREATED{RESET} {name} (ID: {result.topic_id[:8]}...)")
            created += 1
            # Small delay to avoid rate limiting
            time.sleep(0.3)

        except MgmtSdkClientError as e:
            # 409 = already exists (race condition with our check)
            if "409" in str(e) or "already exists" in str(e).lower():
                print(f"    {YELLOW}EXISTS{RESET}  {name} (conflict)")
                skipped += 1
            else:
                print(f"    {RED}FAILED{RESET}  {name}: {e}")
                errors.append((name, str(e)))
                failed += 1

        except Exception as e:
            print(f"    {RED}FAILED{RESET}  {name}: {type(e).__name__}: {e}")
            errors.append((name, str(e)))
            failed += 1

    # Summary
    print(f"\n{BOLD}{'=' * 60}{RESET}")
    print(f"{BOLD}  Summary{RESET}")
    print(f"{'=' * 60}")
    print(f"  {GREEN}Created:{RESET}  {created}")
    print(f"  {YELLOW}Skipped:{RESET}  {skipped} (already deployed)")
    if failed:
        print(f"  {RED}Failed:{RESET}   {failed}")
        for name, err in errors:
            print(f"    - {name}: {err}")
    if skipped and detector == "new":
        print("  Topics that already exist keep the description they were created with.")
        print("  To switch one to the new wording, remove it first (scripts/undeploy.py)")
        print("  or edit it in Strata Cloud Manager.")
    print()


def main():
    if len(sys.argv) < 2 or "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)

    target = sys.argv[1]
    dry_run = "--dry-run" in sys.argv
    created_by = ""
    detector = "original"

    for i, arg in enumerate(sys.argv):
        if arg == "--created-by" and i + 1 < len(sys.argv):
            created_by = sys.argv[i + 1]
        if arg == "--detector" and i + 1 < len(sys.argv):
            detector = sys.argv[i + 1]

    if detector not in ("original", "new"):
        print(f"{RED}ERROR:{RESET} --detector must be 'original' or 'new'")
        sys.exit(1)

    deploy(target, dry_run=dry_run, created_by=created_by, detector=detector)


if __name__ == "__main__":
    main()
