"""
fetch_npm_data.py

Pulls REAL package metadata from the public npm registry (registry.npmjs.org)
and crawls the dependency graph a few hops deep, starting from a curated list
of well-known packages. The result is cached to seed/data/npm_graph.json so
that seed_graph.py can load it into CognoDB without re-hitting the network
every time.

This is intentionally a plain script (not a package) so it's easy to read
top to bottom in a walkthrough.

Usage:
    python fetch_npm_data.py

Config (env vars, all optional):
    SEED_MAX_PACKAGES   max distinct packages to collect (default 350)
    SEED_MAX_DEPTH      max BFS depth from the seed roots (default 3)
"""

import json
import os
import time
import urllib.request
import urllib.error
from collections import deque

REGISTRY = "https://registry.npmjs.org"
OUT_PATH = os.path.join(os.path.dirname(__file__), "data", "npm_graph.json")

MAX_PACKAGES = int(os.environ.get("SEED_MAX_PACKAGES", "350"))
MAX_DEPTH = int(os.environ.get("SEED_MAX_DEPTH", "3"))

# Roots chosen to give a graph with real, interesting structure: popular
# frameworks/tools that share a lot of common low-level dependencies
# (this is what creates the "shared maintainer" / "shared dependency" risk
# patterns the app is built to surface).
SEED_ROOTS = [
    "express", "koa", "fastify", "next", "react", "react-dom", "vue",
    "webpack", "babel-loader", "@babel/core", "eslint", "jest", "axios",
    "lodash", "chalk", "commander", "yargs", "request", "moment",
    "socket.io", "mongoose", "sequelize", "prisma", "typescript",
    "vite", "rollup", "esbuild", "prettier", "nodemon", "dotenv",
]


def fetch_package(name):
    url = f"{REGISTRY}/{urllib.parse.quote(name, safe='@/')}" if False else f"{REGISTRY}/{name.replace('/', '%2F')}"
    req = urllib.request.Request(url, headers={"User-Agent": "cognodb-assignment-seed-script"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"  [skip] {name}: HTTP {e.code}")
        return None
    except Exception as e:
        print(f"  [skip] {name}: {e}")
        return None


def extract_package_record(raw):
    """Pull out just the fields we need from a full npm registry document."""
    latest_tag = raw.get("dist-tags", {}).get("latest")
    versions = raw.get("versions", {})
    latest = versions.get(latest_tag, {}) if latest_tag else {}

    maintainers = [
        m.get("name") for m in raw.get("maintainers", []) if m.get("name")
    ]

    license_id = latest.get("license")
    if isinstance(license_id, dict):
        license_id = license_id.get("type")

    deps = latest.get("dependencies", {}) or {}

    # A handful of recent versions, so the graph has real Version nodes
    # (not just a single "latest" blob) without pulling in a package's
    # entire multi-hundred-release history.
    time_map = raw.get("time", {})
    version_numbers = [v for v in versions.keys()][-5:]

    return {
        "name": raw.get("name"),
        "description": (raw.get("description") or "")[:280],
        "latest_version": latest_tag,
        "license": license_id or "UNKNOWN",
        "maintainers": maintainers[:8],
        "dependencies": deps,  # name -> version range, for the latest version
        "versions": [
            {
                "number": v,
                "published_at": time_map.get(v),
            }
            for v in version_numbers
        ],
        "homepage": raw.get("homepage") or "",
    }


def crawl():
    seen = {}
    queue = deque((root, 0) for root in SEED_ROOTS)
    queued = set(SEED_ROOTS)

    while queue and len(seen) < MAX_PACKAGES:
        name, depth = queue.popleft()
        if name in seen:
            continue

        print(f"fetching {name} (depth {depth})...")
        raw = fetch_package(name)
        time.sleep(0.05)  # be polite to the registry
        if raw is None or "dist-tags" not in raw:
            continue

        record = extract_package_record(raw)
        seen[name] = record

        if depth < MAX_DEPTH:
            for dep_name in record["dependencies"].keys():
                if dep_name not in queued and len(queued) < MAX_PACKAGES * 3:
                    queue.append((dep_name, depth + 1))
                    queued.add(dep_name)

    return seen


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    print(f"Crawling npm registry from {len(SEED_ROOTS)} seed packages "
          f"(max {MAX_PACKAGES} packages, depth {MAX_DEPTH})...")
    packages = crawl()
    with open(OUT_PATH, "w") as f:
        json.dump(packages, f, indent=2)
    print(f"\nSaved {len(packages)} real packages to {OUT_PATH}")


if __name__ == "__main__":
    import urllib.parse
    main()
