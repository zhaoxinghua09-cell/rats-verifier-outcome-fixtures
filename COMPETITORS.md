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
| 9 | [draft-ietf-rats-msg-wrap-21](https://www.ietf.org/archive/id/draft-ietf-rats-msg-wrap-21.txt) (CMW) | A self-describing wrapper (array and CBOR-tag forms, `collection`, `tunnel`, X.509 extension, media type) so an RP need not parse the underlying attestation technology; "protocol designers can avoid the need to update protocol specifications". | CMW is the *carrier* our two shapes would ride in. It answers typing across protocol boundaries and says nothing about the case where the Verifier has no conceptual message to put in the wrapper — an empty collection, or an absent one, is not distinguished from success. Our fixtures are CMW-shaped for exactly this reason: the rule must survive being wrapped. |
| 10 | [draft-mih-scitt-agent-action-capsule-00](https://www.ietf.org/archive/id/draft-mih-scitt-agent-action-capsule-00.txt) | A capsule per verdict, recorded "for refusals, blocks, errors, and timeouts — not only for executed effects", with a five-state lifecycle (`planned`/`dispatched`/`confirmed`/`failed`/`reverted`) and the rule that `confirmed` without a `response_digest` is a verification failure. | Outside RATS, and it is the strongest *precedent* for our position: "an evidence trail that records only successes is survivorship-biased and cannot prove its gates ever fired". It governs an action log's own states, not the RATS result/error seam; our contribution is that sentence applied to the Verifier→RP payload. |
| 11 | [draft-correctover-ccs-07](https://www.ietf.org/archive/id/draft-correctover-ccs-07.txt) | Fail-closed intake with structured errors (`INTAKE_MALFORMED`, `INTAKE_MISSING_FIELD`, `INTAKE_OVERFLOW`, `INTAKE_TIMEOUT`, `INTAKE_VERSION_UNSUPPORTED`) and per-code retry semantics (`retry_after`); "if intake fails for ANY reason, the system MUST NOT produce a receipt". | Same principle, different seam (tool invocation intake). Notably it *does* publish codes plus retry semantics — evidence that byte-level failure vocabulary is becoming normal, which weakens the "prose is enough" defence. |
| 12 | [draft-dogru-cedulon-core-04](https://www.ietf.org/archive/id/draft-dogru-cedulon-core-04.txt) | "What is rejected is the countersignature, not the receipt: the verdict on the untouched issuer receipt MUST NOT change because an unattributable object was attached." | The boundary case that made us narrow our own extra-field rule: appended-outside-the-signature → discard the object, keep the verdict; inside the signed map → different bytes, reject. See `OBJECTIONS.md` §5. |

## Precedent outside this problem space (read, not merely cited)

Three of the four additions above are not RATS work, and that is the point: the norm "record the
non-decisions, not just the successes" is independently arriving in SCITT action capsules, in
tool-intake error vocabularies, and in receipt/countersignature handling. None of them ships
byte fixtures for the Verifier→RP outcome seam, which is the narrow strip this bundle occupies.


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
5. **A way for an outsider to disagree in writing.** `CONFORMANCE.md` defines a seven-case
   submission and `tools/verify_submission.py` accepts or rejects it mechanically; the
   deliberately wrong control submission is rejected with the mismatch printed. We have no
   third-party submission yet, and the repository says so rather than implying one.
6. **The layer, not just the verdict** (`LAYERS.md`), which item ③ asks every vector to state —
   and **two independently written surfaces** plus a 3000-mutant campaign that found seven
   defects in our own artefacts (`FINDINGS.md`). A single implementation agreeing with itself
   was never the evidence.

## What this bundle does not claim

- It does not replace EAR and proposes no new result format. If your deployment emits EAR,
  keep emitting EAR; run `ear_map.py` to see what this surface would do with it.
- It does not implement a Verifier, sign anything, or include a TPM experiment. Evidence
  tier and its limits are in `TIERS.md`.
- No human outsider has re-run this bundle yet. Machine-independent runs are logged as such,
  never as third-party verification.
