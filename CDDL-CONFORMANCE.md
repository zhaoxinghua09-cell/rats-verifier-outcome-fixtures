# Does this bundle conform to Appendix B? Not the first three fixtures. Here is the lint.

On 2026-12-01 the author of `draft-elekula-rats-ai-model-admission-00` read the three headline
fixtures and said they do not match the published CDDL. He named three points. He was right on
all three, and right on a fourth the check had never asked. Every check in this bundle passed
them, because every check asked *what shape is this* and none asked *do the types match*.

A bundle whose purpose is to stop assumptions from surviving cannot keep a category of
untested assumption on its own side. So Appendix B is now a check (`tools/cddl_lint.py`), the
three fixtures are recorded as non-conforming instead of quietly fixed, and the conforming
twins live beside them.

## What the lint says, mechanically

```
$ python tools/cddl_lint.py cases/case-A1.cbor cases/case-A2.cbor cases/case-B1.cbor
FAIL  cases/case-A1.cbor
      - label 2.1: 2 — CDDL "measured"/"asserted"/"unmeasured"     (2.2 .. 2.5 likewise)
FAIL  cases/case-A2.cbor
      - label 2.1 .. 2.5: integers — CDDL "measured"/"asserted"/"unmeasured"
      - label 7: NoneType null — CDDL digest32
      - label 9: epoch-status 0 — CDDL 1..5
FAIL  cases/case-B1.cbor
      - label 3: transaction-id present but not bstr .size(16..32)
        (CDDL has ? 3 — omit it, do not send null)
```

(Output abridged to one line per field family; the tool prints one line per violating field.)

That is his letter, reproduced by a program rather than agreed with in prose. The relevant
CDDL, verbatim: `2: { 1: "measured" / "asserted" / "unmeasured", ... }`, `7: digest32`,
`9: 1..5`, and `protocol-error = { 1: 1, 2: 1..21, ? 3: transaction-id, 4: tstr, 5: bool }`.

## Why the old bytes stay, and the twins are new files

The author holds the exact bytes that were sent to him. Rewriting `case-A1.cbor` in place would
make his copy disagree with ours on the same filename — a worse failure than the one being
fixed. So:

| file | status | decision | note |
|---|---|---|---|
| `cases/case-A1.cbor` | retained, **non-conforming** | `REFUSE_DECIDED` | the bytes he read |
| `cases/case-A2.cbor` | retained, **non-conforming** | `NO_VERDICT_RETRY_LATER` | the bytes he read |
| `cases/case-B1.cbor` | retained, **non-conforming** | `NO_VERDICT_FATAL` | the bytes he read |
| `cases/conforming/A1c.cbor` | conforming | `REFUSE_DECIDED` | text trustworthiness, 32-octet digests, epoch-status 3 |
| `cases/conforming/A2c.cbor` | conforming | `NO_VERDICT_RETRY_LATER` | status 3 carrying the 32-octet AAS digest (§9.5: identifies, does not attest) |
| `cases/conforming/B1c.cbor` | conforming | `NO_VERDICT_FATAL` | transaction-id omitted, not null |

`tools/build_conforming.py` builds them, `cddl_lint` lints them, and `run_checks.py` asserts
both that they pass and that the legacy three still fail — if the legacy three ever lint clean,
the recorded defect has been repaired in place by accident and the build stops.

## The "status-3 gap": withdrawn on 2026-12-02

v7.5.0–v7.5.8 of this bundle claimed that status 3 had no conforming encoding: label 7 is
mandatory `digest32`, and we read a digest as a claim that the authorization *had been
validated*, which status 3 denies. The draft's author rejected that reading on 2026-12-02, and
the published text supports him:

- §9.5: "The authorization digest is SHA-256 over the exact COSE_Sign1 AAS token bytes." It
  **identifies** the authorization object; it attests nothing about validation.
- §9.1 carries label 7, `complete COSE_Sign1 AAS`, inside the Appraisal Request itself, so the
  digest is computable whether or not signature validation, status retrieval or appraisal
  completed.
- §9.3 status 3 is "not assessed; the Verifier could not complete appraisal" — not "the AAS
  was absent or unusable".

So a status 3 result carrying the correct 32-octet AAS digest is a conforming encoding, and
`cases/conforming/A2c.cbor` is that encoding: lint PASS, decision `NO_VERDICT_RETRY_LATER`.
The proposed `? 7` repair is **withdrawn**; no CDDL change is needed for status 3.

What remains true, and is not affected by the retraction:

| encoding | outcome |
|---|---|
| `7:` 32-octet digest | conforms, and is a correct statement about which AAS was sent |
| `7:` null | violates `digest32` — `A2_null_7.cbor`, rejected |
| `7:` omitted | violates the mandate — `A2_omit_7.cbor`, rejected |

The defect the retraction leaves behind is ours, not the draft's: `tools/rp_decide.py` used to
reject a status 3 carrying a digest, a constraint the text does not contain. That rule is
removed as of v7.6.0, and `A2c` is the case that keeps it removed.

## The count, restated again

The 2026-12-01 reply said his sentence covered 3 of 7 objects; that numerator was wrong, and
the v7.5.x restatement ("zero positives, two with twins, status 3 cannot") was wrong a second
time, for the reason above. As of v7.6.0:

- Of the seven paired objects, **zero** are positive conformance examples as originally sent.
- With twins, **three** are: `A1c`, `A2c`, `B1c`.
- No further CDDL change is required; the open item is clarification of *which failures are
  status 3 and which are protocol error* (§14.2 code 19 vs §9.3 status 3), which the author
  agrees needs text.

## Scope: this is about -00, not about the profile-01 document

`draft-elekula-rats-ai-model-admission-profile-01` is a different data model, not a revision of
this one: its claim is `model-admission`, its statuses are text (`"complete" / "incomplete" /
"failed"`), its epoch status is `"active" / "invalidated"`, and its appraisal result is
`"accepted" / "rejected" / "indeterminate"`. Nothing in this bundle — no fixture, no decision
value, no error code — applies to it. Two observations do carry over, and they are the point:

1. -01 states the same rule in different words (§12.9: the RP MUST NOT read `indeterminate`
   as `accepted`; §17.6: an indeterminate result MUST NOT authorize execution). The concern
   is the same in both encodings; only the surface differs.
2. -01 puts the third state in text (`indeterminate`) rather than in an integer with a
   mandatory companion digest, which is what -00's status 3 needs. We have not audited -01's
   own §9.2 CDDL, so this is an observation from its prose, not a conformance finding about
   -01.

## Re-run it

```
python tools/build_conforming.py          # builds the twins, prints bytes and decisions
python tools/cddl_lint.py                 # lints cases/conforming/*
python tools/cddl_lint.py cases/case-A1.cbor cases/case-A2.cbor cases/case-B1.cbor
python tools/run_checks.py                # 19 checks, ends with ALL CHECKS PASS
```

## Known divergence, 2026-12-03: label 7 null vs absent (A2_null_7 / A2_omit_7)

`cddl_lint.py` rejects `cases/conforming/A2_null_7.cbor` (label 7 present, value null) and
`A2_omit_7.cbor` (label 7 absent), while `rp_decide.py` answers `NO_VERDICT_RETRY_LATER`
for both. This is one object seen by two surfaces, not one surface being wrong:

- the CDDL surface holds the stricter reading: when status is 3 the mandatory label 7 is a
  digest, so null is not an encoding that surface accepts;
- the reference RP treats a null digest as "no digest asserted" and still reaches a status-3
  decision, because a null authorization digest carries no claim either way.

Recorded as a divergence so that neither surface is silently changed. It disappears when the
draft text settles §9.5 (whether label 7 is OPTIONAL-bstr-only or also nullable); until then
both positions are reported, and `run_checks.py` asserts only that the RP decisions match
`tests/expected.json`.
