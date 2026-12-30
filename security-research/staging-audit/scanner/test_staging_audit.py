"""Offline unit tests for staging_audit.classify_response.

No network access: every case is a synthetic response shaped like the
buckets the researcher wants excluded (401 JSON, redirects, access pages)
plus the one bucket worth a manual, in-scope verification.
"""

import unittest

from staging_audit import (
    classify_response,
    extract_asset_urls,
    extract_signals,
    filter_ct_candidates,
    is_staging_like,
    parse_ct_hostnames,
    prefix_of,
)

OPEN_APP = """<!doctype html><html><head><title>AI Workspace</title></head>
<body><nav>Models Pricing Sign in</nav><main>Chat with every model.
Create account to get credits and an API key.</main></body></html>"""

OPEN_APP_PK_TEST = OPEN_APP.replace(
    "</body>", "<script>const k='pk_test_51H7exampleKEYexampleKEY12';</script></body>"
)
OPEN_APP_PK_LIVE = OPEN_APP.replace(
    "</body>", "<script>const k='pk_live_51H7exampleKEYexampleKEY12';</script></body>"
)
OPEN_APP_STRIPE_UNKNOWN = OPEN_APP.replace(
    "</body>", "<script src='https://js.stripe.com/v3'></script></body>"
)


def run(**kw):
    base = dict(
        prefix="staging",
        candidate_host="staging.example.ai",
        root_domain="example.ai",
        status=200,
        final_host="staging.example.ai",
        content_type="text/html; charset=utf-8",
        text=OPEN_APP,
    )
    base.update(kw)
    return classify_response(**base)


class TestExcludedBuckets(unittest.TestCase):
    def test_401_json_is_access_protected_not_reportable(self):
        cls, rep, _ = run(status=401, content_type="application/json", text='{"error":"unauthorized"}')
        self.assertEqual(cls, "access-protected")
        self.assertFalse(rep)

    def test_403_access_denied_page(self):
        cls, rep, _ = run(status=403, text="<html><body>Access denied</body></html>")
        self.assertEqual(cls, "access-protected")
        self.assertFalse(rep)

    def test_redirect_to_prod(self):
        cls, rep, _ = run(final_host="example.ai")
        self.assertEqual(cls, "redirect-to-prod")
        self.assertFalse(rep)

    def test_json_only_200(self):
        cls, rep, _ = run(content_type="application/json", text='{"ok": true}')
        self.assertEqual(cls, "json-api-only")
        self.assertFalse(rep)

    def test_no_dns(self):
        cls, rep, _ = run(status=0, final_host=None, text="")
        self.assertEqual(cls, "no-dns")
        self.assertFalse(rep)

    def test_parked_domain(self):
        cls, rep, _ = run(
            text="<html><body>Buy this domain — parked domain</body></html>"
        )
        self.assertEqual(cls, "not-an-app")
        self.assertFalse(rep)

    def test_wildcard_dns_suppressed(self):
        cls, rep, _ = run(wildcard_match=True)
        self.assertEqual(cls, "wildcard-dns-suppressed")
        self.assertFalse(rep)

    def test_prod_prefix_excluded_even_when_open(self):
        cls, rep, _ = run(prefix="prod", candidate_host="prod.example.ai")
        self.assertEqual(cls, "prod-excluded")
        self.assertFalse(rep)


class TestOpenAppBuckets(unittest.TestCase):
    def test_open_app_with_pk_test_is_reportable_candidate(self):
        cls, rep, reasons = run(text=OPEN_APP_PK_TEST)
        self.assertEqual(cls, "candidate-open-app")
        self.assertTrue(rep)
        self.assertIn("stripe-publishable-test-key", reasons)

    def test_open_app_without_any_signal_is_not_reportable(self):
        cls, rep, _ = run()
        self.assertEqual(cls, "candidate-open-app-no-test-signal")
        self.assertFalse(rep)

    def test_open_app_stripe_unknown_mode_needs_manual_check(self):
        cls, rep, _ = run(text=OPEN_APP_STRIPE_UNKNOWN)
        self.assertEqual(cls, "candidate-open-app-manual-stripe-check")
        self.assertFalse(rep)

    def test_open_app_live_key_is_never_reportable(self):
        cls, rep, _ = run(text=OPEN_APP_PK_LIVE)
        self.assertEqual(cls, "open-app-live-key-do-not-pay")
        self.assertFalse(rep)


class TestSignals(unittest.TestCase):
    def test_pk_test_key_is_masked(self):
        sig = extract_signals(OPEN_APP_PK_TEST)
        self.assertTrue(sig.stripe_test_key)
        self.assertTrue(sig.stripe_test_key_masked.startswith("pk_test_"))
        self.assertNotIn("exampleKEYexampleKEY", sig.stripe_test_key_masked)


class TestPassiveCT(unittest.TestCase):
    PAYLOAD = (
        '[{"name_value": "*.staging.example.ai\\ndev.example.ai"},'
        ' {"name_value": "example.ai\\nwww.example.ai"},'
        ' {"name_value": "api.staging.example.ai\\nother.com"},'
        ' {"name_value": "*.example.ai"}]'
    )
    WORDS = ["staging", "dev", "test", "qa"]

    def test_parse_ct_hostnames_strips_wildcard_and_other_roots(self):
        hosts = parse_ct_hostnames(self.PAYLOAD, "example.ai")
        self.assertIn("staging.example.ai", hosts)
        self.assertIn("dev.example.ai", hosts)
        self.assertIn("api.staging.example.ai", hosts)
        self.assertNotIn("example.ai", hosts)
        self.assertNotIn("other.com", hosts)

    def test_parse_ct_hostnames_bad_json_is_empty(self):
        self.assertEqual(parse_ct_hostnames("not json", "example.ai"), set())

    def test_filter_keeps_only_staging_like(self):
        hosts = parse_ct_hostnames(self.PAYLOAD, "example.ai")
        got = filter_ct_candidates(hosts, "example.ai", self.WORDS)
        # www.example.ai has no staging-like label -> excluded
        self.assertEqual(
            got,
            ["api.staging.example.ai", "dev.example.ai", "staging.example.ai"],
        )

    def test_is_staging_like_any_label(self):
        self.assertTrue(is_staging_like("foo.qa.example.ai", "example.ai", {"qa"}))
        self.assertFalse(is_staging_like("www.example.ai", "example.ai", {"qa"}))
        self.assertFalse(is_staging_like("qa.other.com", "example.ai", {"qa"}))

    def test_prefix_of(self):
        self.assertEqual(prefix_of("staging.example.ai", "example.ai"), "staging")
        self.assertEqual(prefix_of("api.staging.example.ai", "example.ai"), "api")
        # With a wordlist, the staging-like label wins over "api"
        self.assertEqual(
            prefix_of("api.dev.example.ai", "example.ai", {"dev", "staging"}), "dev"
        )

    def test_extract_asset_urls_same_host_js_only(self):
        html = (
            '<script src="/_next/static/a.js"></script>'
            "<script src='https://staging.example.ai/b.js'></script>"
            '<script src="https://cdn.other.com/c.js"></script>'
            '<script src="/style.css"></script>'
            '<script src="/_next/static/a.js"></script>'
        )
        got = extract_asset_urls(html, "staging.example.ai", 10)
        self.assertEqual(
            got,
            [
                "https://staging.example.ai/_next/static/a.js",
                "https://staging.example.ai/b.js",
            ],
        )
        self.assertEqual(extract_asset_urls(html, "staging.example.ai", 1),
                         ["https://staging.example.ai/_next/static/a.js"])

    def test_fetch_ct_hostnames_builds_encoded_query(self):
        # Regression test: quote must be imported and the crt.sh query must
        # encode "%." exactly once (q decodes to "%.<root>").
        import io
        import json as _json
        import urllib.parse as _up
        import urllib.request as _ur

        import staging_audit as sa

        captured = {}

        class FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            payload = _json.dumps([{"name_value": "staging.example.ai"}]).encode()
            return FakeResp(payload)

        orig = _ur.urlopen
        _ur.urlopen = fake_urlopen
        try:
            got = sa.fetch_ct_hostnames("example.ai", "UA", 5)
        finally:
            _ur.urlopen = orig
        query = _up.parse_qs(_up.urlparse(captured["url"]).query)
        self.assertEqual(query.get("q"), ["%.example.ai"])
        self.assertEqual(got, {"staging.example.ai"})


if __name__ == "__main__":
    unittest.main()


class TestWorkersArg(unittest.TestCase):
    def test_dry_run_list_accepts_workers(self):
        import contextlib
        import io
        import os
        import tempfile

        from staging_audit import main as audit_main

        with tempfile.TemporaryDirectory() as td:
            wl = os.path.join(td, "wl.txt")
            tg = os.path.join(td, "tg.txt")
            open(wl, "w").write("dev\nstaging\n")
            open(tg, "w").write("example.ai\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = audit_main(
                    ["--wordlist", wl, "--targets", tg,
                     "--dry-run-list", "--workers", "4"]
                )
            self.assertEqual(rc, 0)
            self.assertIn("https://dev.example.ai/", buf.getvalue())
