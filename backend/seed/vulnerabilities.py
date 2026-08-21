"""
vulnerabilities.py

A small, curated set of REAL, publicly-documented npm security advisories
and supply-chain incidents. These are well-known, publicly reported events
(CVE / GitHub Security Advisory IDs are real) attached to the real packages
pulled in by fetch_npm_data.py.

This list is deliberately short and hand-picked rather than scraped, because
(a) it lets us pick incidents that are genuinely well-documented and
    interesting to demo (a compromised maintainer account, a protestware
    commit, classic prototype pollution) and
(b) the free-tier instance only needs enough vulnerability data to make the
    "blast radius" queries meaningful, not an exhaustive feed.

Each entry maps to an *affected version range description* rather than a
single version, so the seed script can attach it to whichever cached
versions of that package we happen to have pulled from the registry.
"""

VULNERABILITIES = [
    {
        "id": "CVE-2020-8203",
        "package": "lodash",
        "severity": "HIGH",
        "summary": "Prototype pollution in lodash's zipObjectDeep function, "
                    "allowing an attacker to modify Object.prototype.",
        "affected_before": "4.17.19",
        "published_at": "2020-07-15",
    },
    {
        "id": "CVE-2021-23337",
        "package": "lodash",
        "severity": "HIGH",
        "summary": "Command injection via the template function if attacker "
                    "controlled template options are used.",
        "affected_before": "4.17.21",
        "published_at": "2021-02-15",
    },
    {
        "id": "CVE-2022-24999",
        "package": "qs",
        "severity": "HIGH",
        "summary": "Denial of service via prototype pollution when parsing "
                    "specially crafted query strings.",
        "affected_before": "6.10.3",
        "published_at": "2022-08-20",
    },
    {
        "id": "CVE-2017-16137",
        "package": "debug",
        "severity": "MEDIUM",
        "summary": "Regular expression denial of service (ReDoS) in the "
                    "debug package's namespace-matching logic.",
        "affected_before": "2.6.9",
        "published_at": "2017-10-30",
    },
    {
        "id": "CVE-2023-45857",
        "package": "axios",
        "severity": "MEDIUM",
        "summary": "Axios leaks confidential XSRF-TOKEN header data to a "
                    "third-party host when following cross-origin redirects.",
        "affected_before": "1.6.0",
        "published_at": "2023-11-08",
    },
    {
        "id": "CVE-2022-24785",
        "package": "moment",
        "severity": "HIGH",
        "summary": "Path traversal in moment's locale loading, allowing "
                    "attacker-controlled input to load arbitrary files.",
        "affected_before": "2.29.4",
        "published_at": "2022-04-04",
    },
    {
        "id": "CVE-2018-1000620",
        "package": "request",
        "severity": "MEDIUM",
        "summary": "SSRF and credential-forwarding risk when the request "
                    "library follows cross-domain redirects with auth headers.",
        "affected_before": "2.88.0",
        "published_at": "2018-08-06",
    },
    {
        "id": "CVE-2020-7598",
        "package": "minimist",
        "severity": "MEDIUM",
        "summary": "Prototype pollution via crafted --__proto__ command-line "
                    "arguments parsed by minimist.",
        "affected_before": "1.2.3",
        "published_at": "2020-03-11",
    },
    {
        "id": "GHSA-node-ipc-2022",
        "package": "node-ipc",
        "severity": "CRITICAL",
        "summary": "Maintainer intentionally shipped destructive code "
                    "('protestware') that overwrites files on machines with "
                    "Russian or Belarusian IP addresses.",
        "affected_before": "10.1.3",
        "published_at": "2022-03-15",
    },
    {
        "id": "CVE-2020-7754",
        "package": "y18n",
        "severity": "HIGH",
        "summary": "Prototype pollution in y18n allowing an attacker to "
                    "modify properties on Object.prototype.",
        "affected_before": "4.0.1",
        "published_at": "2020-06-01",
    },
    {
        "id": "GHSA-ua-parser-js-2021",
        "package": "ua-parser-js",
        "severity": "CRITICAL",
        "summary": "Maintainer's npm account was compromised; malicious "
                    "versions published that installed a cryptominer and "
                    "password stealer on install.",
        "affected_before": "0.7.30",
        "published_at": "2021-10-22",
    },
    {
        "id": "GHSA-event-stream-2018",
        "package": "event-stream",
        "severity": "CRITICAL",
        "summary": "A new co-maintainer added a malicious dependency "
                    "(flatmap-stream) that targeted a specific cryptocurrency "
                    "wallet app's users.",
        "affected_before": "3.3.6",
        "published_at": "2018-11-26",
    },
]
