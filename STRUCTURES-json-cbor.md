# Proposed structures for the two cases (JSON view + CBOR wire form)

*Companion sheet to `NOTE-verifier-behaviour.md`. Non-normative, illustrative. Labels follow §9.3 (result) and §14.1 (error) of draft-elekula-rats-ai-model-admission-00.*

## 1. Why a JSON view at all

The wire form is CBOR (§4.2, §6.4, §9.3). JSON is provided **only** so a reviewer can read the fields without a decoder; it is a *view*, never an alternative encoding. The paired fixtures under `cases/case-*.json` carry the SHA-256 of the CBOR bytes they were derived from, and the pairing is checked in `tools/encoding_parity.py`. The conforming twins under `cases/conforming/` are bare label maps; `tools/rp_decide.py` decides them directly. A JSON fixture that does not pair is a defect, not a second format.

## 2. Case A — signed Attestation Result (status 2 or 3)

Outer object: `COSE_Sign1` tag 18, payload = CWT Claims-Set (§6.4). Submodule `ai-model-admission-result`, labels 1–11:

| # | JSON key | Type | A1 (status 2) | A2 (status 3) |
|---|---|---|---|---|
| 1 | `status` | uint | `2` | `3` |
| 2 | `trustworthiness` | map 1–5 → enum | mixed, honest per §7.6/§7.7 | same map, values unchanged |
| 3 | `policy-id` | tstr | `rats-ai-model-admission/example-policy-1` | same |
| 4 | `transaction-id` | bstr(16) | present | present |
| 5 | `appraisal-request-digest` | bstr(32) | present | present |
| 6 | `evidence-digest` | bstr(32) | present | present |
| 7 | `authorization-digest` | bstr(32) | present | **present with 32 octets (A2c, conforming); null only in A2, recorded as non-conforming** * |
| 8 | `admission-target` | map §7.3 | present | present |
| 9 | `epoch-status` | uint | `1` authorized | `0` unknown |
| 10 | `reason-codes` | array of uint | `[11, 15]` | `[19]` |
| 11 | `verifier-evidence-time` | int | present | present |

\* For `3` the AAS may never have been validated. Appendix B types label 7 as `digest32` with no `?`, so the digest is mandatory: `A2c` carries it and is the conforming status-3 record. `A2` carries null and is retained only as the bytes the author holds; it is recorded as non-conforming in CDDL-CONFORMANCE.md. When present, the RP treats the digest as an identifier to compare, never as proof that the AAS was validated. (`0...0` is forbidden: it reads as a real digest.)

Trustworthiness enum: `0 unmeasured`, `1 asserted`, `2 measured`. Only `2` may appear where §7.6/§7.7 hold for that claim; a signature alone never upgrades a value.

Distinguishability without prose: `status` plus `reason-codes` fully determine the RP path. No free-text field participates in a decision.

## 3. Case B — protocol Error (no result)

§14.1 map, exactly five keys:

| # | JSON key | Type | B1 |
|---|---|---|---|
| 1 | `version` | uint | `1` |
| 2 | `error-code` | uint | `1` (malformed-message) |
| 3 | `transaction-id` | bstr or absent | absent (could not be parsed) |
| 4 | `message` | tstr | diagnostic only |
| 5 | `retryable` | bool | `false` |

Hard constraints: no `status`, no `admission-target`, no digests, no `trustworthiness`. An object that carries both an error code and a status is malformed by construction and must be rejected — that is the "two shapes disjoint" check, and it is tested.

## 4. CBOR encoding rules used by the fixtures

- Deterministic CBOR (RFC 8949 §4.2.1): map keys sorted bytewise, no indefinite lengths, shortest-form integers.
- Digests: SHA-256 over the exact token bytes; `appraisal-request-digest` includes the §9.4 domain-separation string `IETF-RATS-AI-MODEL-APPRAISAL-REQUEST-v1`.
  The digests **in the shipped fixtures** are placeholders (`0x11` repeated, and so on). They are not recomputable from token bytes that are not in this bundle, and nothing here should be read as a claim that they are. A real deployment computes them over its own AAS.
- Fixture signatures are **placeholders** and are labelled as such; they are not valid cryptographic test vectors and must not be presented as ones (§18).
- Byte-level layout for A1 (payload only, before COSE wrapping):

```
{1: 2, 2: {1: 2, 2: 2, 3: 1, 4: 0, 5: 1},
 3: "rats-ai-model-admission/example-policy-1",
 4: h'000102...0f', 5: h'<32>', 6: h'<32>', 7: null,
 8: {1: h'<32>', 2: h'<32>', 3: h'<32>', 4: "runtime-instance-0001",
     5: "event-0001", 6: "epoch-0001", 7: 7, 8: "execution-domain-a", 9: "rp-example"},
 9: 1, 10: [11, 15], 11: 1796000000}
```

## 5. RP decision surface (the only thing an RP may act on)

| Wire shape | Decision | Retry | Recorded outcome |
|---|---|---|---|
| result `status 1` | `ADMIT` if local policy also passes | — | admission outcome |
| result `status 2` | `REFUSE_DECIDED` | no (new transaction only after change) | admission outcome + codes |
| result `status 3` | `NO_VERDICT_RETRY_LATER` | new transaction | no admission outcome |
| Error `retryable=false` | `NO_VERDICT_FATAL` | no | no admission outcome |
| Error `retryable=true` | `NO_VERDICT_RETRYABLE` | yes, bounded | no admission outcome |
| no response / timeout | `NO_VERDICT_TIMEOUT` | bounded | no admission outcome |

`REFUSE_DECIDED` and `NO_VERDICT_*` are different rows on purpose: one is a decision, the other is the absence of one. Collapsing them is the defect this note is about.

**RP decision values (non-normative).** §12.3 lists `1 admitted / 2 rejected / 3 pending` and does not say how our outcomes map onto it. The bundle's local mapping is below; the draft does not require it, and a relying party may read §12.3 differently.

| our outcome | §12.3 value | note |
|---|---|---|
| `ADMIT` | `1 admitted` | |
| `REFUSE_DECIDED` | `2 rejected` | |
| `NO_VERDICT_RETRY_LATER` | `3 pending` | status 3: no verdict |
| `NO_VERDICT_RETRYABLE` / `_FATAL` | none | a §14.1 error asserts nothing to map |
