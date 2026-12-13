# Verifier behaviour when appraisal does not affirm
### Three outcomes, two wire shapes, one rule
*Note for Kayode O. Elekula on draft-elekula-rats-ai-model-admission-00 · Xinghua Zhao (individual expert) · 30 Nov 2026, revised 2 Dec 2026 and 13 Dec 2026 · one page*

**The rule.** An RP must never have to infer a verdict from transport. Exactly two wire shapes are allowed, and they are disjoint:

1. **a signed Attestation Result** whenever the Verifier produced one — including the non-affirming (status 2) and not assessed (status 3) results, neither of which is an admission decision (§9.3);
2. **a protocol Error object** (§14.1) whenever the Verifier produced *no decision* — malformed, untrusted, unavailable, internal.

In the surface defined here there is no third shape: never HTTP 200 with an unsigned error, never a signed result carrying an error code, never silence. Whether the drafts forbid every one of these is a separate question, answered where it can be quoted (§14.3 for the first).

§14.3 already forbids one of these outright, and it deserves quoting rather than paraphrasing: *"A server MUST NOT return HTTP 200 with an unsigned error in place of a required signed Attestation Result or Status Statement."* So the transport-level version of the collapse is closed **for the cases the draft calls required**. What is still open is narrower, and the note asks only for this: (a) a signed result that carries an error code (§14.1) is not excluded by that sentence; (b) the absence of any bytes is not addressed at all; (c) *required* is not defined, so the same server can return a signed result for one error and an unsigned body for the next. One sentence — the result submodule and the §14.1 error object are mutually exclusive, and neither is a substitute for the other's absence — would close (a) and (b) without touching the protocol.

**Case A — signed, non-affirming or not assessed (`status = 2 | 3`).** Appraisal ran. The Verifier is accountable for the result it signed, so the same submodule (labels 1–11 of §9.3) is used in all three statuses. What differs is only *why*, and it must be readable without parsing prose:

- `2` **non-affirming** — a required check failed. `reason-codes` carries the failing §14 code(s); `appraisal-failed (15)` is the umbrella, never the only code when a more specific one applies (`measurement-incomplete 14`, `digest-mismatch 11`, `authorization-revoked 18`, …).
- `3` **not assessed** — the Verifier could not complete appraisal (e.g. status unreachable at `next-update`, `status-unavailable 19`; or an indeterminate input). Nothing about the deployment has been established, in either direction.

RP behaviour differs accordingly: `2` → decided refusal, record codes, do **not** retry the same transaction; `3` → no verdict, no admission, retry under a new transaction once the missing input is obtainable. Neither maps to "admit"; neither may be cached as an admission outcome.

**Case B — protocol Error, no result.** §14.1 map with `error-code`, `transaction-id` (when known), `retryable`, diagnostics only. It asserts nothing about the deployment: no status, no target, no digests, no trustworthiness. RP records *no admission outcome*; it may retry only if `retryable` and local policy allow, and it must not reuse the consumed transaction.

**What must not collapse.** The three events are separately recorded, separately acted on, and separately auditable: (i) affirming result, (ii) signed non-affirming / not-assessed result, (iii) protocol failure. One status enum, one HTTP code, one boolean `ok`, or one log line with a string reason collapses them. Two failure modes follow from that collapse and both are silent: **absence read as approval** (a dropped/timeout response treated as "no objection"), and **failure read as evidence** (a `not assessed` message quoted later as "the Verifier examined it").

**What fits neither shape** (raised in review): a reply that is neither a well-formed result nor a well-formed error is **malformed** — rejected before any outcome is recorded, never coerced into one shape; a transport timeout is **no verdict**, not a synthesised error object, and is retried under a new transaction with a bound; diagnostic `message` text is never an input to a decision, only the code and `retryable` are; and the disjointness is testable by construction, not by convention — a parser that accepts an object holding both a status and an error-code contradicts the fixtures in this bundle (that object is included, and this surface rejects it). Whether a *different* parser is wrong is its author's call, not ours.

**Why this is not a new taxonomy.** EAR already names the same phenomenon, one layer up.
`draft-ietf-rats-ear-07` adds an `incomplete` tier (127), requires a Verifier that cannot parse or
independently verify a nested submod to treat it as incomplete rather than infer a tier it did not
establish, and forbids an RP to base automated decisions on `*_details` text. This note agrees with
all three and does not restate them. What it adds is the question EAR does not answer: whether the
bytes reach the RP **as a signed result at all**. Proposed relation — `incomplete` is the claim-level
spelling of "no verdict"; a §14.1 protocol Error is the shape-level spelling of the same event when
there is no claims-set to carry it. Where a result exists, use EAR semantics; where none exists,
do not manufacture a result whose only content is `none` or `incomplete`, because a signed result
that asserts nothing is indistinguishable from one that was assembled by an intermediary.

**Where an extension sits matters.** If an implementation permits data appended *beside* a signed
result (the COSE countersignature pattern), the correct rule is to discard the unattributable object
and leave the signed result's verdict untouched — this is the position taken in
`draft-dogru-cedulon-core-04`, and it is right. Rejecting the whole result is correct only when the
extra field is *inside* the signed map: then the bytes are no longer the shape that was signed, and
"extra field" and "different object" are the same thing. Our fixtures test the second case only.


*A1* — signed `status 2`, target digest mismatch, codes `[11, 15]`, trustworthiness `measured` only where §7.6/§7.7 hold.
*A2* — signed `status 3`, status object past `next-update`, codes `[19]`, no verdict.
*B1* — protocol error `1 malformed-message`, `retryable false`, no result object.

Each fixture ships with its CBOR bytes, SHA-256, and an RP decision function whose output is the *only* thing an RP may act on.

**Encoding, stated because prose alone misled a second reader.** On the wire the digests are
**byte strings** (hex text appears only in a JSON view); `transaction-id` is text or a byte
string, and it may be **null** in an error map when the transaction is unknown. A second
implementation written from the paragraph above rejected a conforming object for exactly these
two reasons before it was corrected (`FINDINGS.md`). Field names without encodings are an
incomplete shape definition, so this sentence belongs in the note rather than in a README.

**Boundary.** Proposed framing, not a WG position, not a request to change the draft; no claim that the current text forbids these collapses — it does not yet state the disjointness requirement explicitly, which is the only change this note argues for.

## Where this surface is stricter than the draft

Being stricter is a choice a reader is entitled to challenge, so it is listed rather than left to be discovered:

| our rule | the draft | consequence |
|---|---|---|
| `status = 2` with empty `reason-codes` is `MALFORMED` | §9.3 lists `reason-codes` but never says it must be non-empty when checks fail | we reject a byte string the draft permits |
| a digest shorter than 32 octets is `MALFORMED` | §9.3 says `bstr; 32 octets` | not stricter — this one was missing and has been added |

These rows are **questions put to the WG, not requirements this bundle asks anyone to adopt**; the parser here merely has to pick an answer so that it can be tested at all.

**Withdrawn in v7.6.0.** The earlier row “`status = 3` carrying `authorization-digest` is `MALFORMED`” was stricter than the draft: §9.5 defines the digest as SHA-256 over the AAS token bytes and asserts nothing about whether that object was validated. A status-3 result may carry label 7. `cases/conforming/A2c.cbor` carries it and is the conforming status-3 record; `case-A2.cbor` carries `null` and remains the “digest not established” variant. The old rule is not softened — it is removed.

## What the draft does not decide: §12.3

§12.2 gates admission on an affirming appraisal; §12.3 then lists RP response values `1 admitted / 2 rejected / 3 pending`. It does not say what an RP does with a protocol Error (§14.1) that asserts no appraisal at all. This bundle does **not** map that error to `2 rejected`: doing so would collapse “decided refusal” and “no appraisal” into one record, which is the collapse the bundle exists to prevent. The error path is recorded as **no decision**, and the RP response is left open.

That is an open text gap, not an expectation of this bundle. A future revision should either add a “no decision” response value or state explicitly that a protocol error is answered with a §14.1 error and no §12.3 decision. Until then, no implementation should be graded as if the draft had chosen one.

A second silence sits beside it: §12.2 gates admission on an affirming appraisal, and §12.3 lists `1 admitted / 2 rejected / 3 pending`, but the text does not say whether a signed **status 2** maps to RP response `2` and a signed **status 3** to `3`. The bundle's local mapping is `REFUSE_DECIDED → 2` and `NO_VERDICT_RETRY_LATER → 3`; that mapping is non-normative and is labelled as such in `STRUCTURES-json-cbor.md`. Do not read it as a draft requirement.

The first exists because a decided refusal with no stated reason is the exact shape that gets
collapsed into "failure" by a careless RP. They are arguable; we would rather be told they are
wrong now than have them discovered later as an inconsistency.


## Open text questions (recorded 2026-12-13, per the author's 13 December mail)

These are ambiguities in the draft, not expectations of ours; nothing here is graded.

- §12.3 lists `1 admitted / 2 rejected / 3 pending` but does not say how a §14.1 protocol
  Error maps to an RP decision value.
- The relationship between a signed **non-affirming** Attestation Result and a §14.2 error
  carrying `appraisal-failed (15)` is not explicit.
- §11.6 does not yet account for the **not-assessed** outcome defined in §9.3.

On the wire: label 7 is mandatory and fixed at 32 octets (Appendix B `7: digest32`).
`case-A2.cbor` carries null and is retained as an explicitly **non-conforming** negative
vector, not as a variant of the conforming record (`A2c`). Null is not a substitute.
