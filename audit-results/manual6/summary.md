# Staging audit summary

Generated: 2026-12-30T20:35:40.964791+00:00

## Classification counts

- `access-protected`: 1
- `candidate-open-app`: 3
- `candidate-open-app-manual-stripe-check`: 1
- `candidate-open-app-no-test-signal`: 7
- `no-dns`: 52
- `open-app-live-key-do-not-pay`: 1
- `redirect-to-prod`: 1

## reportable_candidate (manual verification still required)

- https://dev.muapi.ai — Generative AI API Platform | Run FLUX, Kling &amp; Seedance | Muapi — open HTML app on a staging-like host; test-mode-text-near-stripe — root security.txt: not published
- https://console.sakana.ai — Sakana AI Console — open HTML app on a staging-like host; test-mode-text-near-stripe — root security.txt: mailto:infosec-central@sakana.ai
- https://console.yuanqiaoyun.com — New API — open HTML app on a staging-like host; test-mode-text-near-stripe — root security.txt: not published

## candidate-open-app-manual-stripe-check


- https://console.modular.com — Stripe present but mode cannot be proven from page source

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
