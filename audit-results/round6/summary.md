# Staging audit summary

Generated: 2026-12-30T18:32:12.519338+00:00

## Classification counts

- `access-protected`: 18
- `candidate-open-app`: 1
- `candidate-open-app-manual-stripe-check`: 6
- `candidate-open-app-no-test-signal`: 11
- `http-error-excluded`: 4
- `json-api-only`: 76
- `no-dns`: 6364
- `not-an-app`: 5
- `prod-excluded`: 97
- `redirect-to-prod`: 6
- `redirected-external`: 8
- `thin-response-excluded`: 2
- `wildcard-dns-suppressed`: 678

## reportable_candidate (manual verification still required)

- https://staging.recraft.ai — Recraft | AI for designers, creatives, sellers, and teams — open HTML app on a staging-like host; test-mode-text-near-stripe — root security.txt: mailto:vulnerability@recraft.ai

## candidate-open-app-manual-stripe-check


- https://staging.abacus.ai — Stripe present but mode cannot be proven from page source
- https://preprod.abacus.ai — Stripe present but mode cannot be proven from page source
- https://demo.abacus.ai — Stripe present but mode cannot be proven from page source
- https://next.abacus.ai — Stripe present but mode cannot be proven from page source
- https://test.whizi.io — Stripe present but mode cannot be proven from page source
- https://dev.pika.art — Stripe present but mode cannot be proven from page source

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
