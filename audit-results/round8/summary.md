# Staging audit summary

Generated: 2026-12-30T19:05:18.371676+00:00

## Classification counts

- `access-protected`: 45
- `candidate-open-app`: 2
- `candidate-open-app-manual-stripe-check`: 8
- `candidate-open-app-no-test-signal`: 18
- `http-error-excluded`: 18
- `json-api-only`: 252
- `no-dns`: 11415
- `not-an-app`: 9
- `open-app-live-key-do-not-pay`: 5
- `prod-excluded`: 177
- `redirect-to-prod`: 27
- `redirected-external`: 20
- `thin-response-excluded`: 57
- `wildcard-dns-suppressed`: 1547

## reportable_candidate (manual verification still required)

- https://staging.fireworks.ai — Log In - Fireworks AI — open HTML app on a staging-like host; staging-environment-marker — root security.txt: not published
- https://web-dev.topazlabs.com — Log in | Topaz Labs — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published

## candidate-open-app-manual-stripe-check


- https://web-staging.clay.com — Stripe present but mode cannot be proven from page source
- https://dev.fireworks.ai — Stripe present but mode cannot be proven from page source
- https://preview.fireworks.ai — Stripe present but mode cannot be proven from page source
- https://dev.nebius.com — Stripe present but mode cannot be proven from page source
- https://dev.originality.ai — Stripe present but mode cannot be proven from page source
- https://staging.invideo.io — Stripe present but mode cannot be proven from page source
- https://alpha.bito.ai — Stripe present but mode cannot be proven from page source
- https://test.fastgpt.cn — Stripe present but mode cannot be proven from page source

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
