# Staging audit summary

Generated: 2026-12-30T20:31:42.574361+00:00

## Classification counts

- `access-protected`: 1
- `candidate-open-app`: 2
- `candidate-open-app-manual-stripe-check`: 4
- `candidate-open-app-no-test-signal`: 13
- `no-dns`: 123
- `not-an-app`: 1
- `redirect-to-prod`: 1
- `redirected-external`: 1
- `wildcard-dns-suppressed`: 8

## reportable_candidate (manual verification still required)

- https://test.vanceai.com — VanceAI | AI Photo Enhancement, Generation &amp; Editing Tools Provider — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published
- https://test2.vanceai.com — VanceAI | AI Photo Enhancement, Generation &amp; Editing Tools Provider — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published

## candidate-open-app-manual-stripe-check


- https://new.creatify.ai — Stripe present but mode cannot be proven from page source
- https://beta.mage.space — Stripe present but mode cannot be proven from page source
- https://preview.sogni.ai — Stripe present but mode cannot be proven from page source
- https://staging.sogni.ai — Stripe present but mode cannot be proven from page source

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
