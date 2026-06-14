#!/usr/bin/env python3
"""
social_finder.py

Search for public social profiles for a given username by checking common profile URL patterns.

Usage:
    python social_finder.py <username>
    python social_finder.py <username> --platforms twitter,instagram,linkedin
    python social_finder.py <username> --output results.json

Notes:
 - This probes public profile URL patterns (e.g., twitter.com/<username>).
 - It does NOT bypass site APIs, authentication, or rate limits; use responsibly.
 - Some platforms use different handle conventions (e.g., TikTok uses @prefix in URLs). The script attempts common patterns.
 - For broader searching (different handles, display names), integrate a web-search API (SerpAPI, Bing Search) and pass results into this verifier.
"""

import argparse
import concurrent.futures
import json
import re
import sys
import time
from typing import Dict, List, Optional
import requests
from bs4 import BeautifulSoup

# Basic headers to look like a regular browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SocialFinder/1.0; +https://example.com/bot)"
}

# Common platforms and URL patterns to try.
# Pattern should contain "{u}" where username will be inserted.
PLATFORMS = {
    "twitter": [
        "https://twitter.com/{u}",
        "https://mobile.twitter.com/{u}"
    ],
    "instagram": [
        "https://www.instagram.com/{u}/"
    ],
    "facebook": [
        "https://www.facebook.com/{u}",
        "https://m.facebook.com/{u}"
    ],
    "linkedin": [
        "https://www.linkedin.com/in/{u}",
        "https://www.linkedin.com/company/{u}"
    ],
    "tiktok": [
        "https://www.tiktok.com/@{u}",
        "https://m.tiktok.com/h5/share/usr/{u}.html"  # sometimes used
    ],
    "youtube": [
        "https://www.youtube.com/@{u}",
        "https://www.youtube.com/user/{u}"
    ],
    "github": [
        "https://github.com/{u}"
    ],
    "mastodon": [
        # Mastodon is instance-based; try common instances (optional)
        "https://mastodon.social/@{u}",
        "https://fosstodon.org/@{u}"
    ],
    "pinterest": [
        "https://www.pinterest.com/{u}/"
    ],
    "snapchat": [
        # Snapchat doesn't have a stable public profile URL in the same way for usernames; included for completeness
        "https://www.snapchat.com/add/{u}"
    ],
    "telegram": [
        "https://t.me/{u}"
    ],
    "reddit": [
        "https://www.reddit.com/user/{u}"
    ],
    "medium": [
        "https://medium.com/@{u}"
    ],
    "soundcloud": [
        "https://soundcloud.com/{u}"
    ],
    "discord": [
        # Public invite/profile pages vary; often not discoverable by username only
    ]
}


def fetch_url(url: str, timeout: float = 8.0) -> Dict:
    """Fetch a URL and return status, final_url, and page title (if any)."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
    except requests.RequestException as e:
        return {"url": url, "ok": False, "status": None, "error": str(e)}
    status = resp.status_code
    final = resp.url
    title = None
    content_type = resp.headers.get("Content-Type", "")
    if status == 200 and "text/html" in content_type:
        try:
            soup = BeautifulSoup(resp.text, "html.parser")
            if soup.title and soup.title.string:
                title = soup.title.string.strip()
        except Exception:
            title = None
    return {"url": url, "ok": status in (200, 301, 302), "status": status, "final_url": final, "title": title}


def verify_username(username: str,
                    platforms: Optional[List[str]] = None,
                    concurrency: int = 10,
                    delay_between_requests: float = 0.0) -> Dict[str, List[Dict]]:
    """
    Check a username across selected platforms. Returns a dict with platform -> list of results.
    Each result contains: url, ok (bool), status, final_url, title or error.
    """
    username = username.strip()
    if not username:
        raise ValueError("Empty username")

    selected = platforms or list(PLATFORMS.keys())
    results = {}

    # Build checks
    checks = []
    for p in selected:
        p = p.lower()
        patterns = PLATFORMS.get(p)
        if not patterns:
            results[p] = [{"error": "No URL patterns configured for this platform"}]
            continue
        for pat in patterns:
            url = pat.format(u=username)
            checks.append((p, url))

    def worker(task):
        p, url = task
        res = fetch_url(url)
        # Very basic heuristics to confirm profile pages:
        # - Status 200 or redirect suggests presence
        # - Title contains username or platform-specific keywords increases confidence
        confidence = 0.0
        if res.get("ok"):
            confidence += 0.5
            title = (res.get("title") or "").lower()
            if title:
                if username.lower() in title or any(k in title for k in [p, "profile", "tweets", "posts", "videos", "photos"]):
                    confidence += 0.4
        # Compose result
        res_out = {k: v for k, v in res.items()}
        res_out["confidence"] = round(min(confidence, 1.0), 2)
        res_out["platform"] = p
        # Politeness delay (if requested)
        if delay_between_requests:
            time.sleep(delay_between_requests)
        return p, res_out

    # Run in threadpool for speed
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        future_to_task = {ex.submit(worker, task): task for task in checks}
        for fut in concurrent.futures.as_completed(future_to_task):
            p, res_out = fut.result()
            results.setdefault(p, []).append(res_out)

    return results


def parse_args():
    parser = argparse.ArgumentParser(description="Find public social profiles for a username by checking common profile URLs.")
    parser.add_argument("username", help="Username to search for (handle without @).")
    parser.add_argument("--platforms", help="Comma-separated platform keys to check (e.g. twitter,instagram). Default: all.",
                        default=None)
    parser.add_argument("--concurrency", type=int, default=12, help="Max concurrent requests (default 12).")
    parser.add_argument("--delay", type=float, default=0.0, help="Delay (seconds) between requests for politeness.")
    parser.add_argument("--output", "-o", help="Write JSON results to file.")
    return parser.parse_args()


def main():
    args = parse_args()
    platforms = [p.strip() for p in args.platforms.split(",")] if args.platforms else None
    try:
        results = verify_username(args.username, platforms=platforms, concurrency=args.concurrency, delay_between_requests=args.delay)
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        sys.exit(1)
    # Print pretty JSON to stdout
    out = {"username": args.username, "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": results}
    s = json.dumps(out, indent=2, ensure_ascii=False)
    print(s)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(s)
        print(f"Wrote results to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
