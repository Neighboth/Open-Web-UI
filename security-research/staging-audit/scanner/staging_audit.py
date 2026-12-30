#!/usr/bin/env python3
"""Staging-environment auditor for AI platforms (authorized scope only).

What this tool does
-------------------
For every ``<prefix>.<root-domain>`` combination from a wordlist and a
targets file it performs **one** ``GET /`` request (plus one
``GET /.well-known/security.txt`` per root domain), then classifies the
response.  Responses that the researcher explicitly does *not* want to
report are filtered out rather than listed as findings:

* DNS does not resolve                      -> ``no-dns``
* redirects to the production host          -> ``redirect-to-prod``
* 401/403, access-denied, CDN challenge,
  HTTP Basic auth                           -> ``access-protected``
* JSON-only API responses                   -> ``json-api-only``
* 404 / parked / default server pages       -> ``not-an-app``
* wildcard DNS                              -> ``wildcard-dns-suppressed``
* ``prod`` prefix                           -> ``prod-excluded``
* any other non-200                         -> ``http-error-excluded``

A host is only marked ``reportable_candidate`` when it serves a real HTML
application (no redirect away from the candidate host, no access gate) AND
a test-environment signal is visible in the *public* page source, e.g. a
Stripe **publishable test key** (``pk_test_...``, masked in output),
a "test mode" banner, or an explicit staging/development environment
marker.  No login is attempted, no payment is attempted, no path is
fuzzed, and no other user's data is touched.  Manual verification steps
for an in-scope bug-bounty target are documented in ``../README.md``.

Safety guards
-------------
* The run refuses to start without ``--confirm-authorized-scope``.
* Requests are sequential by default (``--delay`` seconds apart, default
  1.0s); ``--workers N`` opts into bounded parallelism on authorized scopes.
* A ``--max-requests`` cap (default 500) prevents accidental mass runs.
* Dry-run mode (``--dry-run-list``) prints the candidate URLs without
  performing any network request at all.
* The User-Agent identifies the tool and a contact address taken from
  ``$STAGING_AUDIT_CONTACT`` so a site operator can reach the researcher.

Standard library only; Python >= 3.9.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlparse

MAX_BODY_BYTES = 256 * 1024
PROD_PREFIXES = {"prod", "production", "live", "www", "app", "web", "api"}

# --------------------------------------------------------------------------
# Signals visible in public page source (no authentication involved)
# --------------------------------------------------------------------------
_RE_PK_TEST = re.compile(r"\bpk_test_[0-9A-Za-z]{8,}\b")
_RE_PK_LIVE = re.compile(r"\bpk_live_[0-9A-Za-z]{8,}\b")
_RE_STRIPE = re.compile(r"(stripe|checkout\.stripe\.com|js\.stripe\.com)", re.I)
_RE_TEST_MODE = re.compile(
    r"(test\s+mode|testmodus|çevrimiçi test|test modunda|bu bir testtir|"
    r"you are in test mode)",
    re.I,
)
_RE_STAGING_BANNER = re.compile(
    r"\b(staging|preprod|pre-production|non-production)\b.{0,60}"
    r"\b(environment|ortam|şeridi|banner|uyarısı|warning)\b"
    r"|\b(environment|ortam)\s*[:=]\s*['\"]?(staging|stage|preprod|development|dev|test)\b"
    r"|\b(staging|stage|pre-prod)\b\s*[-–—|:]\s*(v\d|environment|ortam)",
    re.I,
)
_RE_ENV_URL = re.compile(
    r"(localhost|127\.0\.0\.1|staging\.|stage\.|dev\.|test\.|\.local\b)", re.I
)
_APP_MARKERS = [
    "sign in",
    "log in",
    "create account",
    "pricing",
    "dashboard",
    "chat",
    "models",
    "api key",
    "credits",
    "subscribe",
    "get started",
    "giriş yap",
    "kayıt ol",
    "panel",
    "kredi",
]
_ACCESS_TEXT = re.compile(
    r"(access denied|access restricted|restricted access|forbidden|"
    r"you are not authorized|unauthorized|attention required|just a moment|"
    r"verify you are human|erişim reddedildi|yetkisiz|erişime kapalı)",
    re.I,
)
_PARKED_TEXT = re.compile(
    r"(parked domain|domain for sale|buy this domain|welcome to nginx|"
    r"apache2 ubuntu default page|iis windows server|park edilmiş)",
    re.I,
)


def _mask_key(key: str) -> str:
    """Mask a Stripe publishable key, keeping only prefix + last 4 chars."""
    if len(key) <= 12:
        return key[:3] + "…"
    return f"{key[:8]}…{key[-4:]}"


@dataclass
class Signals:
    stripe_test_key: bool = False
    stripe_test_key_masked: str | None = None
    stripe_live_key: bool = False
    stripe_present: bool = False
    test_mode_text: bool = False
    staging_marker: bool = False
    env_host_hint: bool = False
    app_marker_count: int = 0


def extract_signals(text: str) -> Signals:
    sig = Signals()
    m = _RE_PK_TEST.search(text)
    if m:
        sig.stripe_test_key = True
        sig.stripe_test_key_masked = _mask_key(m.group(0))
    if _RE_PK_LIVE.search(text):
        sig.stripe_live_key = True
    sig.stripe_present = bool(_RE_STRIPE.search(text))
    sig.test_mode_text = bool(_RE_TEST_MODE.search(text))
    sig.staging_marker = bool(_RE_STAGING_BANNER.search(text))
    sig.env_host_hint = bool(_RE_ENV_URL.search(text))
    low = text.lower()
    sig.app_marker_count = sum(1 for marker in _APP_MARKERS if marker in low)
    return sig


def strong_test_signals(sig: Signals) -> list[str]:
    out: list[str] = []
    if sig.stripe_test_key:
        out.append("stripe-publishable-test-key")
    if sig.test_mode_text and sig.stripe_present:
        out.append("test-mode-text-near-stripe")
    if sig.staging_marker:
        out.append("staging-environment-marker")
    return out


# --------------------------------------------------------------------------
# Classification — pure function, unit-tested offline
# --------------------------------------------------------------------------
def classify_response(
    *,
    prefix: str,
    candidate_host: str,
    root_domain: str,
    status: int,
    final_host: str | None,
    content_type: str,
    text: str,
    has_basic_auth_challenge: bool = False,
    wildcard_match: bool = False,
) -> tuple[str, bool, list[str]]:
    """Return (classification, reportable_candidate, reasons).

    Order matters: every "do not report this" bucket from the researcher's
    criteria (401/403, JSON, redirect, access page, broken response) is
    decided before the open-app buckets.
    """
    reasons: list[str] = []
    ctype = (content_type or "").lower()
    body = (text or "").lstrip()

    if wildcard_match:
        return (
            "wildcard-dns-suppressed",
            False,
            ["random nonexistent prefix also resolves to the same answer"],
        )
    if prefix in PROD_PREFIXES:
        return ("prod-excluded", False, ["prefix is a production name, not staging"])

    if status == 0:
        return ("no-dns", False, ["host did not resolve"])

    redirected_elsewhere = bool(final_host) and final_host != candidate_host
    if redirected_elsewhere:
        if final_host == root_domain or (final_host or "").endswith("." + root_domain):
            reasons.append(f"redirects to {final_host}")
            return ("redirect-to-prod", False, reasons)
        reasons.append(f"redirects to external host {final_host}")
        return ("redirected-external", False, reasons)

    if status in (401, 403) or has_basic_auth_challenge or _ACCESS_TEXT.search(body[:8000]):
        reasons.append(f"HTTP {status} or access gate present")
        return ("access-protected", False, reasons)

    is_html = "html" in ctype or body.lower().startswith("<!doctype") or body.startswith("<")
    if "json" in ctype or (body.startswith(("{", "[")) and not is_html):
        return ("json-api-only", False, ["JSON API response, not a web app"])

    if status == 404 or _PARKED_TEXT.search(body[:8000]):
        return ("not-an-app", False, [f"HTTP {status} / parked or default page"])

    if status != 200:
        return ("http-error-excluded", False, [f"HTTP {status}"])

    sig = extract_signals(text)
    if not is_html or sig.app_marker_count == 0:
        return ("thin-response-excluded", False, ["200 but no recognisable web app"])

    strong = strong_test_signals(sig)
    if strong:
        reasons.append("open HTML app on a staging-like host")
        reasons.extend(strong)
        return ("candidate-open-app", True, reasons)
    if sig.stripe_live_key:
        reasons.append("open app but a LIVE publishable key is present")
        return ("open-app-live-key-do-not-pay", False, reasons)
    if sig.stripe_present:
        reasons.append("Stripe present but mode cannot be proven from page source")
        return ("candidate-open-app-manual-stripe-check", False, reasons)
    reasons.append("open app, but no test-environment signal in page source")
    return ("candidate-open-app-no-test-signal", False, reasons)


# --------------------------------------------------------------------------
# Network helpers (single GET / per host; polite by design)
# --------------------------------------------------------------------------
@dataclass
class FetchResult:
    status: int = 0
    final_url: str = ""
    final_host: str | None = None
    content_type: str = ""
    text: str = ""
    redirected: bool = False
    has_basic_auth_challenge: bool = False
    error: str | None = None


class _RedirectRecorder(urllib.request.HTTPRedirectHandler):
    def __init__(self) -> None:
        super().__init__()
        self.chain: list[str] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: N803
        self.chain.append(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_get(url: str, user_agent: str, timeout: float, max_bytes: int = MAX_BODY_BYTES) -> FetchResult:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept": "text/html,application/json,*/*"},
        method="GET",
    )
    recorder = _RedirectRecorder()
    opener = urllib.request.build_opener(recorder)
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read(max_bytes)
            text = body.decode("utf-8", errors="ignore")
            final = resp.geturl()
            return FetchResult(
                status=resp.status,
                final_url=final,
                final_host=urlparse(final).hostname,
                content_type=resp.headers.get_content_type()
                or resp.headers.get("Content-Type", ""),
                text=text,
                redirected=urlparse(final).netloc != urlparse(url).netloc,
                has_basic_auth_challenge="www-authenticate" in resp.headers,
            )
    except urllib.error.HTTPError as e:  # 4xx/5xx still carry a body worth classifying
        try:
            body = e.read(MAX_BODY_BYTES)
            text = body.decode("utf-8", errors="ignore")
        except Exception:
            text = ""
        return FetchResult(
            status=e.code,
            final_url=e.geturl() or url,
            final_host=urlparse(e.geturl() or url).hostname,
            content_type=e.headers.get_content_type() if e.headers else "",
            text=text,
            has_basic_auth_challenge=bool(e.headers and "www-authenticate" in e.headers),
        )
    except Exception as e:  # DNS, TLS, timeout, connect refused ...
        return FetchResult(status=0, final_url=url, error=f"{type(e).__name__}: {e}")


def resolve_ips(host: str) -> set[str]:
    try:
        return {info[4][0] for info in socket.getaddrinfo(host, 443)}
    except OSError:
        return set()


def fetch_security_contacts(root: str, user_agent: str, timeout: float) -> list[str]:
    """Read /.well-known/security.txt (RFC 9116) — never guess an address."""
    res = fetch_get(f"https://{root}/.well-known/security.txt", user_agent, timeout)
    contacts: list[str] = []
    if res.status == 200:
        for line in res.text.splitlines():
            if line.lower().startswith("contact:"):
                contacts.append(line.split(":", 1)[1].strip())
    return contacts


# --------------------------------------------------------------------------
# Passive discovery via Certificate Transparency (crt.sh)
#
# Big vendors do not leave staging open, and blindly guessing
# <prefix>.<root> for dozens of small AI SaaS brands creates thousands of
# junk requests.  CT logs are the passive alternative: a certificate was
# actually issued for the hostname at some point, so the hostname is
# known to exist (or to have existed).  Only those hosts are then checked
# with a single GET /.  This mode talks to crt.sh only for discovery;
# targets are contacted only in passive-ct-check mode.
# --------------------------------------------------------------------------
def parse_ct_hostnames(payload_text: str, root: str) -> set[str]:
    """Extract hostnames under `root` from a crt.sh JSON payload."""
    hosts: set[str] = set()
    try:
        entries = json.loads(payload_text)
    except (ValueError, TypeError):
        return hosts
    if not isinstance(entries, list):
        return hosts
    suffix = "." + root.lower()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        for key in ("name_value", "common_name"):
            raw = str(entry.get(key) or "")
            for name in raw.splitlines():
                name = name.strip().lower().lstrip("*.").rstrip(".")
                if name.endswith(suffix) and name != root.lower():
                    hosts.add(name)
    return hosts


def is_staging_like(host: str, root: str, prefixes: set[str]) -> bool:
    """True when any label left of `root` is a staging-like word."""
    suffix = "." + root.lower()
    if not host.lower().endswith(suffix):
        return False
    left = host[: -len(suffix)]
    return any(label in prefixes for label in left.split("."))


def prefix_of(host: str, root: str, prefixes: set[str] | None = None) -> str:
    """First label left of root; prefer a staging-like label when given.

    e.g. api.dev.example.com -> "api" by default, but "dev" when a
    wordlist set is supplied (so classification does not mistake an
    api.dev host for a production prefix).
    """
    suffix = "." + root.lower()
    left = host.lower()[: -len(suffix)] if host.lower().endswith(suffix) else host
    labels = left.split(".")
    if prefixes:
        for label in labels:
            if label in prefixes:
                return label
    return labels[0]


def filter_ct_candidates(hosts: set[str], root: str, prefixes: list[str]) -> list[str]:
    wanted = set(prefixes)
    return sorted(h for h in hosts if is_staging_like(h, root, wanted))


def fetch_ct_hostnames(
    root: str, user_agent: str, timeout: float, attempts: int = 3
) -> set[str]:
    """Query crt.sh for %.root — the only network call in passive modes.

    crt.sh frequently answers 502 / times out under load, so retry with
    backoff before giving up on a root.
    """
    url = f"https://crt.sh/?q={quote('%' + '.' + root)}&output=json"
    req = urllib.request.Request(
        url, headers={"User-Agent": user_agent, "Accept": "application/json"}
    )
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read(32 * 1024 * 1024)
            return parse_ct_hostnames(body.decode("utf-8", errors="ignore"), root)
        except Exception as e:  # crt.sh is slow/flaky; retry, then move on
            last_error = e
            if attempt < attempts:
                time.sleep(min(30.0, 5.0 * 2 ** (attempt - 1)))
    print(
        f"# crt.sh lookup failed for {root} after {attempts} attempts: "
        f"{type(last_error).__name__}: {last_error}",
        file=sys.stderr,
    )
    return set()



_SCRIPT_SRC_RE = re.compile(r"<script[^>]+src\s*=\s*[\"']?([^\s\"'<>]+)", re.I)


def extract_asset_urls(text: str, host: str, limit: int) -> list[str]:
    """Same-host <script src> URLs (public JS bundles) from homepage HTML."""
    urls: list[str] = []
    seen: set[str] = set()
    for src in _SCRIPT_SRC_RE.findall(text or ""):
        src = src.strip("\"'")
        absolute = urllib.request.urljoin(f"https://{host}/", src)
        parsed = urlparse(absolute)
        if parsed.hostname != host or not parsed.path.endswith(".js"):
            continue
        if absolute not in seen:
            seen.add(absolute)
            urls.append(absolute)
        if len(urls) >= limit:
            break
    return urls

# --------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------
def load_wordlist(path: Path) -> list[str]:
    words: list[str] = []
    seen: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        w = raw.split("#", 1)[0].strip().lower()
        if w and w not in seen:
            seen.add(w)
            words.append(w)
    return words


def load_targets(path: Path) -> list[str]:
    """Accept a .csv with a `domain` column or a plain one-domain-per-line .txt."""
    domains: list[str] = []
    seen: set[str] = set()
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                d = (row.get("domain") or "").strip().lower()
                if d and d not in seen:
                    seen.add(d)
                    domains.append(d)
    else:
        for raw in path.read_text(encoding="utf-8").splitlines():
            d = raw.split("#", 1)[0].strip().lower()
            if d and d not in seen:
                seen.add(d)
                domains.append(d)
    return domains


def candidate_hosts(roots: list[str], prefixes: list[str]) -> list[tuple[str, str]]:
    return [(p, f"{p}.{r}") for r in roots for p in prefixes]


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
@dataclass
class Finding:
    prefix: str
    root_domain: str
    host: str
    url: str
    classification: str
    reportable_candidate: bool
    reasons: list[str] = field(default_factory=list)
    http_status: int = 0
    final_host: str | None = None
    content_type: str = ""
    title: str | None = None
    stripe_test_key_masked: str | None = None
    stripe_live_key: bool = False
    stripe_present: bool = False
    security_contacts_root: list[str] = field(default_factory=list)
    error: str | None = None
    checked_at: str = ""


_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def _title_of(text: str) -> str | None:
    m = _TITLE_RE.search(text or "")
    if not m:
        return None
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    return title[:200] or None


def write_outputs(findings: list[Finding], out_dir: Path) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for f in findings:
        counts[f.classification] = counts.get(f.classification, 0) + 1

    with (out_dir / "findings.jsonl").open("w", encoding="utf-8") as fh:
        for f in findings:
            fh.write(json.dumps(asdict(f), ensure_ascii=False) + "\n")

    with (out_dir / "findings.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "host",
                "root_domain",
                "prefix",
                "classification",
                "reportable_candidate",
                "http_status",
                "final_host",
                "title",
                "stripe_test_key_masked",
                "stripe_present",
                "security_contacts_root",
                "reasons",
            ],
        )
        writer.writeheader()
        for f in findings:
            writer.writerow(
                {
                    "host": f.host,
                    "root_domain": f.root_domain,
                    "prefix": f.prefix,
                    "classification": f.classification,
                    "reportable_candidate": str(f.reportable_candidate).lower(),
                    "http_status": f.http_status,
                    "final_host": f.final_host or "",
                    "title": f.title or "",
                    "stripe_test_key_masked": f.stripe_test_key_masked or "",
                    "stripe_present": str(f.stripe_present).lower(),
                    "security_contacts_root": "; ".join(f.security_contacts_root),
                    "reasons": "; ".join(f.reasons),
                }
            )

    lines = [
        "# Staging audit summary",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Classification counts",
        "",
    ]
    lines += [f"- `{k}`: {v}" for k, v in sorted(counts.items())]
    lines += ["", "## reportable_candidate (manual verification still required)", ""]
    reportable = [f for f in findings if f.reportable_candidate]
    if reportable:
        for f in reportable:
            lines.append(
                f"- https://{f.host} — {f.title or '(no title)'} — "
                f"{'; '.join(f.reasons)} — root security.txt: "
                f"{'; '.join(f.security_contacts_root) or 'not published'}"
            )
    else:
        lines.append("- (none)")
    lines += ["", "## candidate-open-app-manual-stripe-check", ""]
    manual = [f for f in findings if f.classification == "candidate-open-app-manual-stripe-check"]
    lines.append("- (none)" if not manual else "")
    for f in manual:
        lines.append(f"- https://{f.host} — {'; '.join(f.reasons)}")
    lines += [
        "",
        "Everything classified `access-protected`, `json-api-only`, "
        "`redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or "
        "`not-an-app` was excluded on purpose — see README.md.",
        "",
    ]
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    return counts


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--wordlist", required=True, type=Path)
    ap.add_argument("--targets", required=True, type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("results"))
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between requests")
    ap.add_argument(
        "--workers", type=int, default=1,
        help="parallel check workers (1 = sequential with --delay between "
        "requests); only use >1 on scopes authorized for that rate",
    )
    ap.add_argument("--timeout", type=float, default=8.0)
    ap.add_argument("--ct-timeout", type=float, default=30.0, help="crt.sh timeout")
    ap.add_argument(
        "--asset-scan", type=int, default=0,
        help="also fetch up to N same-host JS bundles linked from the homepage and scan them for Stripe key signals (public static assets only)",
    )
    ap.add_argument("--max-requests", type=int, default=500)
    ap.add_argument(
        "--mode",
        choices=["wordlist", "passive-ct-list", "passive-ct-check"],
        default="wordlist",
        help="wordlist = guess <prefix>.<root> from the wordlist; "
        "passive-ct-list = only query crt.sh and print staging-like hosts "
        "that CT logs prove existed (no contact with targets); "
        "passive-ct-check = crt.sh discovery, then one GET / per found host",
    )
    ap.add_argument(
        "--dry-run-list",
        action="store_true",
        help="print candidate URLs only; no network traffic at all",
    )
    ap.add_argument(
        "--confirm-authorized-scope",
        action="store_true",
        help="required for a live run: you own these domains or they are "
        "in scope of a bug-bounty / responsible-disclosure program",
    )
    args = ap.parse_args(argv)

    prefixes = load_wordlist(args.wordlist)
    roots = load_targets(args.targets)

    contact = os.environ.get("STAGING_AUDIT_CONTACT", "researcher@example.com")
    ua = f"StagingAuditScanner/1.0 (+security-research; contact: {contact})"

    # Build (root -> [(prefix, host)]) combos for the selected mode.
    combos_by_root: list[tuple[str, list[tuple[str, str]]]]
    if args.mode == "wordlist":
        combos = candidate_hosts(roots, prefixes)
        if args.dry_run_list:
            for _, host in combos:
                print(f"https://{host}/")
            print(
                f"# {len(combos)} candidates = {len(roots)} roots x {len(prefixes)} prefixes",
                file=sys.stderr,
            )
            return 0
        combos_by_root = [
            (root, [(p, f"{p}.{root}") for p in prefixes]) for root in roots
        ]
    else:
        if args.dry_run_list:
            ap.error("--dry-run-list only applies to --mode wordlist")
        combos_by_root = []
        args.out_dir.mkdir(parents=True, exist_ok=True)
        ct_map: dict[str, list[str]] = {}
        for root in roots:
            found = filter_ct_candidates(
                fetch_ct_hostnames(root, ua, args.ct_timeout), root, prefixes
            )
            ct_map[root] = found
            print(f"# {root}: {len(found)} staging-like host(s) in CT logs", file=sys.stderr)
            time.sleep(args.delay)
            combos_by_root.append(
                (root, [(prefix_of(h, root, set(prefixes)), h) for h in found])
            )
        (args.out_dir / "ct-candidates.json").write_text(
            json.dumps(ct_map, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (args.out_dir / "ct-candidates.txt").write_text(
            "\n".join(h for hosts in ct_map.values() for h in hosts) + "\n",
            encoding="utf-8",
        )
        if args.mode == "passive-ct-list":
            for root, hosts in ct_map.items():
                for h in hosts:
                    print(f"https://{h}/  # {root}")
            total = sum(len(v) for v in ct_map.values())
            print(f"# {total} CT-discovered staging-like hosts (targets not contacted)", file=sys.stderr)
            return 0

    total_combos = sum(len(v) for _, v in combos_by_root)

    if not args.confirm_authorized_scope:
        ap.error(
            "refusing live run without --confirm-authorized-scope: only scan "
            "domains you own or that are in scope of a disclosure program"
        )
    if total_combos > args.max_requests:
        ap.error(
            f"{total_combos} candidates exceed --max-requests={args.max_requests}; "
            "raise the cap deliberately or trim the targets/wordlist"
        )

    findings: list[Finding] = []
    checked_at = datetime.now(timezone.utc).isoformat()
    workers = max(1, min(args.workers, 32))
    per_check_delay = args.delay if workers == 1 else 0.0

    def _root_info(root: str):
        # Wildcard-DNS probe (random prefix that must NOT exist) +
        # per-root security.txt contacts.
        probe_host = f"zzprobe{uuid.uuid4().hex[:10]}.{root}"
        info = (
            resolve_ips(probe_host),
            fetch_security_contacts(root, ua, args.timeout),
        )
        if per_check_delay:
            time.sleep(per_check_delay)
        return root, info

    def _check_one(task):
        root, prefix, host, wildcard_ips, contacts = task
        ips = resolve_ips(host)
        wildcard_match = bool(wildcard_ips) and ips == wildcard_ips
        if not ips:
            # Does not resolve at all: skip the HTTP attempt entirely
            # (matters for wordlist mode, where most guesses are NXDOMAIN).
            res = FetchResult(
                status=0,
                final_url=f"https://{host}/",
                error="no DNS resolution",
            )
        else:
            res = fetch_get(f"https://{host}/", ua, args.timeout)
        scan_text = res.text
        if args.asset_scan > 0 and res.status == 200 and "html" in (res.content_type or ""):
            parts = [scan_text]
            for asset_url in extract_asset_urls(scan_text, host, args.asset_scan):
                asset = fetch_get(asset_url, ua, args.timeout, max_bytes=1024 * 1024)
                if asset.text:
                    parts.append(asset.text[: 512 * 1024])
                if per_check_delay:
                    time.sleep(per_check_delay)
            scan_text = "\n".join(parts)
        classification, reportable, reasons = classify_response(
            prefix=prefix,
            candidate_host=host,
            root_domain=root,
            status=res.status,
            final_host=res.final_host,
            content_type=res.content_type,
            text=scan_text,
            has_basic_auth_challenge=res.has_basic_auth_challenge,
            wildcard_match=wildcard_match,
        )
        sig = extract_signals(scan_text) if scan_text else Signals()
        finding = Finding(
            prefix=prefix,
            root_domain=root,
            host=host,
            url=f"https://{host}/",
            classification=classification,
            reportable_candidate=reportable,
            reasons=reasons,
            http_status=res.status,
            final_host=res.final_host,
            content_type=res.content_type,
            title=_title_of(res.text),
            stripe_test_key_masked=sig.stripe_test_key_masked,
            stripe_live_key=sig.stripe_live_key,
            stripe_present=sig.stripe_present,
            security_contacts_root=contacts,
            error=res.error,
            checked_at=checked_at,
        )
        print(f"{classification:42} https://{host}/", flush=True)
        if per_check_delay:
            time.sleep(per_check_delay)
        return finding

    with ThreadPoolExecutor(max_workers=workers) as pool:
        root_info = dict(pool.map(_root_info, [r for r, _ in combos_by_root]))
        tasks = []
        for root, root_prefixes in combos_by_root:
            wildcard_ips, contacts = root_info[root]
            for prefix, host in root_prefixes:
                tasks.append((root, prefix, host, wildcard_ips, contacts))
        findings = list(pool.map(_check_one, tasks))

    counts = write_outputs(findings, args.out_dir)
    print("\nWrote:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print(f"Results in {args.out_dir} (findings.jsonl / findings.csv / summary.md)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
