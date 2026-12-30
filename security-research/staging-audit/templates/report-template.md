<!--
Bug-bounty / responsible-disclosure report template: publicly reachable
staging environment on an AI platform.

Ground rules this template is built around:
- Only submit for domains that are in the program's scope (or the vendor's
  published disclosure channel). When in doubt, ask the security contact
  first and keep the question short.
- Minimal proof of concept: prove the environment is a test environment
  (masked pk_test_ key, test-mode banner, staging marker, your own test
  account). Do NOT consume paid model credits beyond the minimum needed
  to demonstrate impact on your OWN account, do NOT access any other
  user's data, and stop as soon as the point is proven.
- Note honestly: a Stripe *publishable* test key in page source is public
  by design. The reportable issue is the internet-facing staging app
  itself (open registration / premium models / production-like data or
  keys). State exactly what you verified, and what you deliberately
  did not do.

Fill every [bracket], delete this comment, attach screenshots / a short
screen recording with timestamps.
-->

To: [security contact from /.well-known/security.txt — see ../targets/ai-aggregators.csv]
Subject: Publicly reachable staging environment at [staging-host] (test payment mode, open registration)

Hello [Vendor] security team,

I am a security researcher reporting a publicly reachable staging
environment. I tested only my own account, accessed no other user's
data, and stopped after establishing the points below.

## Summary

`https://[staging-host]/` serves what appears to be a full copy of the
production AI application (same login, model catalogue and pricing)
without any access gate. The environment is in Stripe **test mode**:
the public page source contains a publishable test key
(`pk_test_…[last4]`) [and/or a visible "test mode" banner — attach
screenshot]. As a result, anyone can register on this host and obtain
paid-tier functionality without a real payment.

## Evidence

- Host: [staging.example.ai]
- Discovered: [date/time UTC]
- Access control observed: none — the app loads for an unauthenticated
  visitor; no Basic auth, IP allowlist, VPN or "access denied" gate.
  (Hosts that correctly return 401/403 or are behind a gate were
  excluded from this report.)
- Test-mode evidence: [masked pk_test_ key in initial HTML / screenshot
  of test-mode banner / staging environment marker in page source]
- Models visible on this host: [list, e.g. chat + image + video models
  shown in the model picker]
- My test account: [your researcher email on this host only]

## Impact

- Anyone can create an account on a non-production system that presents
  itself as production, which can lead to credential confusion between
  staging and production hosts.
- If this environment shares (or can reach) production data, provider
  API keys, or billing configuration, the impact is correspondingly
  higher: free access to paid models via test-mode checkout, and a
  softer target than production for further attacks.
- I verified only [the exact minimum: e.g. "that registration succeeds
  and the checkout page is in test mode"]. I did not generate model
  output beyond [state honestly], did not touch other accounts, and
  did not attempt to access production systems from this host.

## Suggested remediation

1. Put staging behind IP allowlist / VPN / authenticated gateway
   (the same class of gate production already has).
2. Use fully separate databases, provider API keys and OAuth clients
   for staging; never reuse production secrets there.
3. Remove staging hostnames from public DNS/certificate transparency
   exposure where feasible, and add `noindex` + auth headers as
   defence in depth (not as a substitute for access control).
4. Audit access logs for this host and rotate any credential that was
   ever present in the staging environment.

## Researcher notes

- Tested with: a single browser session, my own account
  [researcher@…], between [time window UTC].
- I will keep this report confidential for [45/90] days or until you
  confirm a fix, whichever comes first, and I am happy to re-test the
  remediation.
- Please confirm receipt; disclosure timeline coordination welcome.

[Handle / name]
[Contact email]
