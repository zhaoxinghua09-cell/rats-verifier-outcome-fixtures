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
| `cases/conforming/B1c.cbor` | conforming | `NO_VERDICT_FATAL` | transaction-id omitted, not null |

`tools/build_conforming.py` builds them, `cddl_lint` lints them, and `run_checks.py` asserts
both that they pass and that the legacy three still fail — if the legacy three ever lint clean,
the recorded defect has been repaired in place by accident and the build stops.

## The status-3 gap: the CDDL cannot encode "not assessed"

The third of his points is not just a defect in our fixture. Take status 3, *not assessed: the
Verifier could not complete appraisal*. Label 7, `authorization-digest`, is **mandatory** and
fixed at 32 octets. An authorization digest asserts the authorization that was checked and
found, which is precisely what status 3 says did not happen. So:

| encoding | outcome |
|---|---|
| `7:` 32-octet digest | conforms to the CDDL, and is a false claim about a check that did not complete |
| `7:` null | honest, and violates `digest32` |
| `7:` omitted | honest, and violates the mandate |

There is no third option. `cases/conforming/A2_omit_7.cbor` and `A2_null_7.cbor` are both kept
in the tree and both rejected by the lint, so the impossibility is a file, not an argument.
Repair is one of three edits, and the draft's author has to choose: make `7` optional, allow a
dedicated sentinel, or state that status 3 carries the *requested* authorization digest and
explain why that is not a claim about validity.

## 3 of 7, restated

The reply sent at 05:07 on 2026-12-01 said his sentence covered 3 of 7 objects. That number
was arithmetically right and its numerator was wrong: A1, A2 and B1 were counted as
"conforming signed results", and none of the three is conforming. The corrected statement:

- Of the seven paired objects, **zero** are positive conformance examples before the twins exist.
- With `A1c` and `B1c`, **two** are. Status 3 has no conforming example, and cannot until the
  gap above is closed — which is a stronger version of the original 3-of-7 point, not a weaker
  one.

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
