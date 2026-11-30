# Where this sits among the neighbouring work

Written 2026-11-30; revised after reading the current texts (links checked anonymously on
2026-11-30).

The honest short version: **we are not the first to ask for negative test vectors.**
`draft-sokolov-rats-aep-composition-05` asks for them, and
`draft-elekula-rats-pqc-attestation-00` makes them a profile requirement. What we could not
find anywhere is the *bytes* plus a *runnable* decision surface for the one question an RP
actually has to answer: "may I act on what I just received, or do I have to say I don't know
yet?"

| # | Work | What it does | What it does not do (our gap) |
|---|------|--------------|-------------------------------|
| 1 | [draft-ietf-rats-ear-06](https://datatracker.ietf.org/doc/draft-ietf-rats-ear/06/) (2026-11-19) + [draft-ietf-rats-ar4si-10](https://www.ietf.org/archive/id/draft-ietf-rats-ar4si-10.html) | Defines a claims-set whose `ear_status` is one of **five** tiers — `none` 0, `affirming` 2, `warning` 32, `contraindicated` 96, **`incomplete` 127** — and requires `ear_status` to be of no higher trust than the worst claim in the vector. Forbids automated decisions on `*_details` text. | EAR describes *what a result contains*. It never says *when a result must not be emitted at all*. No rule separating "a signed result" from "a protocol error", no byte fixtures, no executable RP function. |
| 2 | [draft-sokolov-rats-aep-composition-05](https://www.ietf.org/archive/id/draft-sokolov-rats-aep-composition-05.html) (2026-08-18) | States that "the composition has two outputs that must not be collapsed" (EAR vs application decision) and publishes a V1–V6 vector list requiring each vector to identify **the exact input bytes, the expected layer of rejection, the expected EAR fields and the expected application decision** — "a single boolean 'valid' result is insufficient". | Its axis is AEP/action composition; its V4/V5/V6 are "specified here and are not claims about that run"; the vectors are a table, not shippable bytes. No RP-side decision function. |
| 3 | [draft-elekula-rats-pqc-attestation-00](https://datatracker.ietf.org/doc/html/draft-elekula-rats-pqc-attestation-00) (2026-11; same author as the draft this bundle answers) | Requires ten internal statuses to stay distinct (transport failure, malformed encoding, unsupported algorithm, size-limit rejection, invalid signature, untrusted signer, stale artifact, session-context mismatch, failed appraisal, authorization denial) and says "failure to obtain or validate a required attestation artifact MUST NOT be interpreted as successful attestation". Profiles SHOULD ship negative vectors: malformed encodings, unsupported algorithms, invalid signatures, stale values, cross-session substitution, role confusion, oversized objects, provenance failures. | A normative *demand*, not a delivery. Nothing to run, nothing byte-exact. This bundle is one concrete delivery of that demand at the outcome layer. |
| 4 | [Project Veraison](https://www.veraison-project.org/book/overview.html) — `veraison/ear`, `c-ear`, `rust-ear` | Real open-source Verifier stack producing EAR, with libraries for encoding/decoding/verifying. | Per [draft-ietf-rats-ear-02 §6.1](https://datatracker.ietf.org/doc/html/draft-ietf-rats-ear-02): the Go package is alpha and **"only the JWT serialization is implemented"**; C and Rust are pre-alpha. CBOR-side conformance is thin — which is why our fixtures are CBOR-first. |
| 5 | [draft-messous-eat-ai-00](https://www.ietf.org/archive/id/draft-messous-eat-ai-00.txt) | Puts AI-model attributes into EAT. | Defines the carrying position only. Silent on what to send when you cannot decide. |
| 6 | [draft-ietf-rats-verifiable-proof-of-environment-00](https://datatracker.ietf.org/doc/html/draft-ietf-rats-verifiable-proof-of-environment-00) | Lets the result be EAR, an X.509 extension, or "any other encoding that satisfies the RP's policy", and relies on a CRITICAL extension to force fail-closed. | Documents the fragmentation problem rather than solving it: three encodings, no shared rule for the non-decision case. |
| 7 | [draft-tsyrulnikov-rats-attested-inference-receipt-02](https://www.ietf.org/archive/id/draft-tsyrulnikov-rats-attested-inference-receipt-02.txt) | AIR receipts; carefully separates an "AIR Receipt Validator" from the RATS Verifier role. | Its existence is evidence that role confusion is real. Our discipline at this layer covers roles *and* wire shapes. |
| 8 | ISTO Standards Tracker (DNS Research Foundation) | engage / monitor / track participation ledger. | No evidence grading: it cannot answer "who verified this, and how". |

## What this bundle claims

1. **Shape-level disjointness, as a rule.** Two wire shapes and only two: a signed result with
   status 1/2/3, or a §14.1 protocol error that asserts no appraisal. Anything else is malformed,
   not "a weaker result".
2. **The bytes.** Three CBOR fixtures (381 / 347 / 37 bytes) plus nine adversarial objects,
   each with the decision it must produce.
3. **A runnable surface.** `tools/rp_decide.py` returns six decisions; the deliberately broken
   control returns ADMIT for all nine, which is how we know the negative control really fails.
4. **An explicit bridge to EAR.** `tools/ear_map.py` maps an EAR claims-set onto the same
   decisions — including the AR4SI *ranges* (2–31 affirming, 32–95 warning, 96–126
   contraindicated) and the EAR `incomplete` tier (127) — so an EAR implementer can test
   their output against this surface without adopting it.

## What this bundle does not claim

- It does not replace EAR and proposes no new result format. If your deployment emits EAR,
  keep emitting EAR; run `ear_map.py` to see what this surface would do with it.
- It does not implement a Verifier, sign anything, or include a TPM experiment. Evidence
  tier and its limits are in `TIERS.md`.
- No human outsider has re-run this bundle yet. Machine-independent runs are logged as such,
  never as third-party verification.
