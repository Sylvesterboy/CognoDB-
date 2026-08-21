const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8001";

async function request(path) {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch (_) {
      /* ignore parse errors, use default message */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export const api = {
  health: () => request(`/api/health`),
  stats: () => request(`/api/stats`),
  leaderboard: (limit = 10) => request(`/api/leaderboard?limit=${limit}`),
  search: (q) => request(`/api/packages/search?q=${encodeURIComponent(q)}`),
  getPackage: (name) => request(`/api/packages/${encodeURIComponent(name)}`),
  dependencies: (name) => request(`/api/packages/${encodeURIComponent(name)}/dependencies`),
  dependents: (name) => request(`/api/packages/${encodeURIComponent(name)}/dependents`),
  vulnerabilities: (name) => request(`/api/packages/${encodeURIComponent(name)}/vulnerabilities`),
  tree: (name, depth = 3) => request(`/api/packages/${encodeURIComponent(name)}/tree?depth=${depth}`),
  blastRadius: (name, depth = 5) =>
    request(`/api/packages/${encodeURIComponent(name)}/blast-radius?depth=${depth}`),
  busFactor: (name) => request(`/api/packages/${encodeURIComponent(name)}/bus-factor`),
  path: (from, to) =>
    request(`/api/path?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`),
};
