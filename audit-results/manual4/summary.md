# Staging audit summary

Generated: 2026-12-30T19:07:14.368093+00:00

## Classification counts

- `access-protected`: 4
- `candidate-open-app`: 6
- `candidate-open-app-manual-stripe-check`: 11
- `candidate-open-app-no-test-signal`: 21
- `http-error-excluded`: 1
- `json-api-only`: 1
- `no-dns`: 290
- `not-an-app`: 3
- `open-app-live-key-do-not-pay`: 1
- `redirect-to-prod`: 1
- `redirected-external`: 2
- `thin-response-excluded`: 1
- `wildcard-dns-suppressed`: 15

## reportable_candidate (manual verification still required)

- https://staging.fireworks.ai — Log In - Fireworks AI — open HTML app on a staging-like host; staging-environment-marker — root security.txt: not published
- https://staging.letsenhance.io — Let&#x27;s Enhance: AI Image App to Upscale, Sharpen &amp; Improve Quality Online | Try Free — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published
- https://dev.nebius.com — Nebius for Developers — open HTML app on a staging-like host; staging-environment-marker — root security.txt: mailto:security@nebius.com
- https://staging.rytr.me — Login | Rytr — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published
- https://web-dev.topazlabs.com — Log in | Topaz Labs — open HTML app on a staging-like host; stripe-publishable-test-key — root security.txt: not published
- https://qa-app.zendesk.com — Sign in to Upswing QA — open HTML app on a staging-like host; staging-environment-marker — root security.txt: https://www.zendesk.com/company/policies-and-guidelines/responsible-disclosure-policy/; https://bugcrowd.com/engagements/zendesk; mailto:security@zendesk.com

## candidate-open-app-manual-stripe-check


- https://stg.activepieces.com — Stripe present but mode cannot be proven from page source
- https://alpha.bito.ai — Stripe present but mode cannot be proven from page source
- https://web-staging.clay.com — Stripe present but mode cannot be proven from page source
- https://pre-prod.cline.bot — Stripe present but mode cannot be proven from page source
- https://staging-app.cline.bot — Stripe present but mode cannot be proven from page source
- https://test.fastgpt.cn — Stripe present but mode cannot be proven from page source
- https://dev.fireworks.ai — Stripe present but mode cannot be proven from page source
- https://preview.fireworks.ai — Stripe present but mode cannot be proven from page source
- https://staging.invideo.io — Stripe present but mode cannot be proven from page source
- https://dev.meta.ai — Stripe present but mode cannot be proven from page source
- https://dev.originality.ai — Stripe present but mode cannot be proven from page source

Everything classified `access-protected`, `json-api-only`, `redirect-to-prod`, `wildcard-dns-suppressed`, `no-dns` or `not-an-app` was excluded on purpose — see README.md.
