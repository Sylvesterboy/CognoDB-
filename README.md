# DepGraph — Software Supply Chain Risk Explorer

A graph-database-backed app for exploring npm dependency chains, shared-maintainer
risk, and vulnerability blast radius — built on **CognoDB** (openCypher over Bolt).

Built for the Wexa AI CognoDB take-home assignment.

---

## 1. The use case

Every `npm install` pulls in a tree of transitive dependencies most developers
never look at directly. Two questions security and platform teams ask
constantly are:

- **"If package X has a vulnerability, what of ours is actually exposed?"**
  — not just direct consumers, but everything downstream, however many hops
  away.
- **"How much of our stack quietly depends on one maintainer's account not
  getting compromised?"** — real incidents like the `ua-parser-js` account
  takeover (2021) and the `event-stream` malicious-maintainer case (2018)
  happened exactly this way.

DepGraph answers both, over a graph of **real npm registry data**: 306
packages and 457+ dependency edges crawled live from `registry.npmjs.org`,
plus a curated set of real, publicly-documented CVEs and security incidents
attached to the packages they actually affected.

## 2. Why a graph database?

The two questions above are both **transitive-closure** queries over an
arbitrarily deep, cyclic-capable graph — exactly the case relational schemas
handle worst:

- **Blast radius** ("who transitively depends on X?") in SQL means a
  recursive CTE over a self-referential `dependencies(package_id,
  depends_on_id)` table, re-run per query, with manual depth limits and
  cycle guards, and a query plan that gets more expensive the deeper the
  chain goes. In Cypher it's a single bounded variable-length pattern:
  `(exposed)-[:DEPENDS_ON*1..10]->(vulnerable)`.
- **"How are these two unrelated-looking packages connected?"** — Cypher's
  built-in `shortestPath()` walks the graph natively. The SQL equivalent is
  a bidirectional recursive search you'd have to hand-roll and hope you
  don't blow up on a wide fan-out node like `lodash`.
- The **data model itself is graph-shaped before you even query it**:
  packages depend on packages, maintainers maintain packages, versions are
  affected by vulnerabilities. Modeling that as foreign-key joins works,
  but every interesting question ("what's N hops away", "what connects
  these two nodes") requires joining the same table against itself a
  variable number of times — which SQL can't express without knowing N in
  advance.

Where a relational DB would genuinely be fine: simple lookups like "what's
the license of package X" or "list this package's direct dependencies" —
those are just one join. The graph earns its place specifically on the
multi-hop, arbitrary-depth questions, which is why this app leads with
those.

## 3. Data model

```mermaid
graph LR
    M[Maintainer] -- MAINTAINS --> P1[Package]
    P1 -- HAS_VERSION --> V[Version]
    V -- "DEPENDS_ON&nbsp;&#123;range&#125;" --> P2[Package]
    V -- AFFECTED_BY --> VU[Vulnerability]
    P1 -- LICENSED_UNDER --> L[License]

    classDef pkg fill:#1a2027,stroke:#4fd1c5,color:#e9edf1
    classDef other fill:#1a2027,stroke:#8a94a0,color:#e9edf1
    class P1,P2 pkg
    class M,V,VU,L other
```

| Node | Key property | Notes |
|---|---|---|
| `Package` | `name` (unique) | `crawled: true` for the 306 packages we pulled full metadata for; `crawled: false` for dependency-only "stub" packages referenced by a crawled package but not fetched themselves (keeps real out-degree without exploding the free-tier instance) |
| `Version` | `number`, scoped under its `Package` | Up to 5 most recent published versions per package, with `published_at` |
| `Maintainer` | `username` (unique) | From npm's public maintainer list per package |
| `Vulnerability` | `id` (unique, real CVE/GHSA id) | `severity`, `summary`, `published_at` |
| `License` | `id` (unique, e.g. `MIT`) | Lets you also ask "what else in here is GPL-licensed" |

| Relationship | From → To | Property |
|---|---|---|
| `MAINTAINS` | `Maintainer → Package` | — |
| `HAS_VERSION` | `Package → Version` | — |
| `DEPENDS_ON` | `Version → Package` | `range` (the semver range from `package.json`, e.g. `^6.14.0`) |
| `AFFECTED_BY` | `Version → Vulnerability` | — |
| `LICENSED_UNDER` | `Package → License` | — |

`DEPENDS_ON` points from a specific *version* to the depended-on *package*
(not a specific version of it) because that's what a real `package.json`
declares — a range, not a pin. This is also what makes the multi-hop
traversal work: walking `HAS_VERSION` then `DEPENDS_ON` repeatedly is
exactly how npm itself resolves a tree.

## 4. Main queries, explained

All queries live in `backend/app/queries.py`, each as its own documented
function. Every value that varies with user input is a driver parameter —
never string-concatenated into the Cypher. The full list:

- **`search_packages(q)`** — substring match for the search box.
- **`get_package` / `get_maintainers` / `get_direct_dependencies` /
  `get_direct_dependents` / `get_vulnerabilities`** — one-hop lookups for
  the package detail page.
- **`dependency_tree(name, depth)`** — **multi-hop traversal #1.** Walks
  outward from a package up to `depth` logical dependency hops (each of
  which is 2 graph hops: `HAS_VERSION` then `DEPENDS_ON`). Powers the force
  graph.
- **`blast_radius(name, depth)`** — **multi-hop traversal #2, and the
  "awkward in SQL" query.** Walks the same edges *backwards* to find every
  package that transitively depends on `name`, at any depth up to the
  bound. This is the query behind "if this package had a vulnerability
  today, what's exposed."
- **`bus_factor(name)`** — one hop out to a package's maintainers, then one
  hop back out to everything else they maintain. Surfaces the
  shared-maintainer risk pattern behind incidents like `ua-parser-js`.
- **`shortest_path(from, to)`** — Cypher's native `shortestPath()` over the
  *undirected* dependency graph, so it can find a connection that runs
  "downstream" from one package and "upstream" from the other, meeting at a
  shared dependency.
- **`top_depended_on(limit)`** — direct in-degree ranking, for the sidebar
  leaderboard.

**A note on the `*1..N` syntax**: Cypher does not allow the bound of a
variable-length relationship pattern to be a query parameter — it must be a
literal at parse time. That's a language limitation, not a workaround for
avoiding parameters. The depth value is clamped server-side to an integer
between 1 and 5 (`_clamp_depth` in `queries.py`) *before* it's interpolated,
so it can never be anything other than a small int — there's no injection
surface. Every other value (package names, search terms) goes through the
driver as a real bound parameter.

## 5. Project structure

```
backend/
  app/
    main.py          FastAPI app, CORS, health check
    config.py         env-var configuration
    db.py             driver lifecycle + graceful-failure wrapper
    queries.py        every Cypher statement, documented
    schemas.py        Pydantic response models
    routers/
      packages.py     search, detail, dependencies, tree
      risk.py         blast-radius, bus-factor, path-finder, leaderboard
  seed/
    fetch_npm_data.py crawls the real npm registry (BFS, depth-limited)
    vulnerabilities.py curated real CVE/GHSA records
    seed_graph.py     loads everything into CognoDB (parameterized, batched)
    data/npm_graph.json   cached crawl result (committed, so seeding is
                          reproducible without re-hitting the registry)
frontend/
  src/
    App.jsx, api.js
    components/       Sidebar, Dashboard, PackagePage, DependencyGraph
                       (D3 force-directed graph), VulnerabilityPanel,
                       BlastRadiusPanel, BusFactorPanel, PathFinder
```

## 6. Setup & run

### 6.1 Create your CognoDB instance

1. Go to [console.cognodb.com/signup](https://console.cognodb.com/signup)
   and create a free account (no credit card).
2. Create a free (`c0`) instance and pick a region.
3. Copy the connection URI (`bolt+s://<instance-id>.databases.cognodb.cloud`)
   and the generated password for user `cognodb` — **the password is shown
   once**, so save it now.

### 6.2 Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: paste your COGNODB_URI and COGNODB_PASSWORD
```

Seed the graph (uses the committed `seed/data/npm_graph.json` cache by
default — no network calls to npm needed to seed; re-run
`fetch_npm_data.py` first only if you want a fresh crawl):

```bash
cd seed
export $(cat ../.env | xargs)   # loads COGNODB_URI / COGNODB_PASSWORD
python3 seed_graph.py
```

You should see a summary like:

```
Seed complete:
  Package nodes:      306
  Maintainer nodes:   ...
  Version nodes:      ...
  Vulnerability nodes:12
  DEPENDS_ON edges:   ...
```

Run the API:

```bash
cd ../..   # back to backend/
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8001/docs` for interactive API docs, or
`http://localhost:8001/api/health` for a quick connectivity check.

### 6.3 Frontend

```bash
cd frontend
npm install
cp .env.example .env   # defaults to http://localhost:8000, adjust if needed
npm run dev
```

Visit `http://localhost:5173`.

### 6.4 Re-crawling fresh npm data (optional)

The committed `seed/data/npm_graph.json` is a real snapshot, not synthetic
data — but the registry moves, so you can refresh it:

```bash
cd backend/seed
python3 fetch_npm_data.py     # takes a few minutes; respects registry rate limits
python3 seed_graph.py         # re-load into CognoDB (idempotent — uses MERGE)
```

## 7. Deployment

- **Backend**: any host that runs a long-lived Python process works
  (Render, Railway, Fly.io free tiers). Set `COGNODB_URI`,
  `COGNODB_PASSWORD`, and `CORS_ORIGINS` as environment variables in the
  host's dashboard — never in code.
- **Frontend**: `npm run build` produces `frontend/dist/`, deployable as a
  static site to Vercel, Netlify, or Cloudflare Pages. Set `VITE_API_URL`
  to your deployed backend's URL.

**Demo link:** _add your hosted URL here before submitting_
**Screen recording:** _add a link (e.g. Loom/YouTube unlisted) here before submitting_

## 8. Screenshots

_Add screenshots of your running app here before submitting — the
dashboard, a package detail page with the dependency graph, and the
blast-radius view with a vulnerability selected are the most useful ones to
include._

## 9. Error handling

If CognoDB is unreachable (instance paused, wrong credentials, network
issue), the backend returns a `503` with a clear message instead of a raw
500 — `backend/app/db.py`'s `DatabaseUnavailableError` is the only place
that talks to the socket, and every router catches it. The frontend shows
a banner (`App.jsx` health check) rather than a blank or broken page.
#   C o g n o D B -  
 