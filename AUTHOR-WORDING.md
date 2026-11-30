# The author's sentence, run against our seven

Kayode Elekula (the author of `draft-elekula-rats-ai-model-admission`) replied on 2026-11-30 agreeing
with the central clarification and proposing one sentence to carry it:

> "For each appraisal request, the Verifier MUST return either a signed Attestation Result under
> Section 9.3 or a Section 14 protocol Error when it cannot produce such result; a missing or
> incomplete response is treated by the Relying Party as a transport failure."

Agreement is worth recording; the sentence is worth testing. `tools/xcheck_sentence.py` sorts our seven
paired objects into the three buckets the sentence actually provides — signed result, protocol error,
neither — and prints where each one lands.

| object | bucket | this repository | note |
|---|---|---|---|
| `case-A1` | signed result, status 2 | `REFUSE_DECIDED` | covered |
| `case-A2` | signed result, status 3 | `NO_VERDICT_RETRY_LATER` | covered |
| `case-B1` | protocol error, code 1 | `NO_VERDICT_FATAL` | covered |
| `mixed status+error` | **both at once** | `MALFORMED` | no bucket |
| `string status` | signed, wrong type | `MALFORMED` | no bucket |
| `decided refusal, null authorization digest` | signed, missing required digest | `MALFORMED` | no bucket |
| `text says approved, code says failed` | signed, prose contradicts code | `NO_VERDICT_FATAL` | no bucket |

**Three of seven are covered; four are not, and all four are signed objects that fail 9.3.** The sentence
is silent exactly where a result is signed but wrong. Silence has a default direction: a relying party
reading it literally has no instruction other than "not A, not B → transport failure", which means a
malformed *signed* result would be retried rather than refused. That is the one outcome the three shapes
in this bundle exist to prevent, and the sentence would route traffic around it.

**A second reading risk, separate from the first.** "A missing or incomplete response" is ambiguous as
written: it can mean (a) nothing arrived, or (b) something arrived carrying the incomplete status
`127`. Under (b) a legitimate `NO_VERDICT_RETRY_LATER` outcome becomes indistinguishable from a network
failure, which moves the decision from the appraiser to the transport. Our `tests/ear_boundary.json`
carries `127` as an appraisal outcome for precisely this reason.

**What we propose, as a tightening rather than a replacement:**

> "For each appraisal request the Verifier MUST return exactly one of (a) a signed Attestation Result
> that satisfies Section 9.3, or (b) a Section 14 protocol Error when it cannot produce such a result.
> A response carrying both, or a signed result that does not satisfy 9.3, is a protocol Error under
> 14.2 — it is not a transport failure. A response that does not arrive, or arrives without a verifiable
> signature, is a transport failure for the Relying Party. A signed result whose status is `127`
> (incomplete) is an appraisal outcome and MUST NOT be treated as a transport failure."

Two changes only: 9.3 conformance becomes a condition inside (a) rather than a hope, and the phrase
"incomplete response" is split into the two things it currently covers.

Everything above is reproducible in one command; if the sentence is kept as written, the four rows in
the table are the cases a relying party will mis-handle, and they are already public.
