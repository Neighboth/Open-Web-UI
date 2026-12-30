# Staging audit summary

Generated: 2026-12-30T20:34:04.419457+00:00

## Classification counts

- `access-protected`: 9
- `candidate-open-app`: 1
- `candidate-open-app-no-test-signal`: 10
- `http-error-excluded`: 9
- `json-api-only`: 78
- `no-dns`: 5383
- `not-an-app`: 9
- `open-app-live-key-do-not-pay`: 1
- `prod-excluded`: 68
- `redirect-to-prod`: 6
- `redirected-external`: 2
- `thin-response-excluded`: 10
- `wildcard-dns-suppressed`: 646

## reportable_candidate (manual verification still required)

- https://console.sakana.ai — Sakana AI Console — open HTML app on a staging-like host; test-mode-text-near-stripe — root security.txt: mailto:infosec-central@sakana.ai

## candidate-open-app-manual-stripe-check

- (none)

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
