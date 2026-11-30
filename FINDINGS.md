# What a second implementation found in the first (and in the note)

Written 2026-11-30, after adding `tools/rp_decide_spec.py` (written from the rule, sharing no
code with `tools/rp_decide.py`) and `tools/fuzz_mutate.py` (deterministic byte mutation). Both
tools exist because a fixture that only one implementation can decide proves nothing.

Seven defects surfaced. Six were ours; one is a limit we now state instead of implying.

## Stage 1 — two implementations, 17 curated objects

| round | divergences | cause | who was wrong |
|---|---|---|---|
| 1 | 5 / 17 | the new implementation required digests to be **hex text**; the fixtures carry CBOR **byte strings** | ours (the second one) — it was written from the prose, and the prose never says how a digest is encoded |
| 2 | 1 / 17 | it required `transaction-id` to be non-null; §14.1 permits an **unknown** transaction | ours (the second one) |
| 3 | 0 / 17 | — | — |

The first two are not bugs in the fixtures. They are bugs in **the note**: a careful reader who
had only the prose would reject a conforming object. That sentence is now in
`NOTE-verifier-behaviour.md` ("…digests are byte strings on the wire, `transaction-id` may be null
in an error map…").

## Stage 2 — 3000 mutants, then two more defects in the *reference* surface

Deterministic campaign: 7 seeds × 5 operators (bit flip, byte replace, truncate, insert, delete),
seed 20261130, no network.

| round | mutants | admissions | surface disagreements | what the disagreement was |
|---|---|---|---|---|
| 1 | 3000 | **0** | 6 | the reference surface accepted `version`, `message` and `transaction-id` **without type-checking them** |
| 2 | 3000 | **0** | 1 | the reference accepted a **CBORTag-wrapped** `trustworthiness` map as a decided refusal |
| 3 | 3000 | **0** | **0** | — |

Round 2 is the one worth keeping: a tagged map is not a map of this shape, and the reference was
reading it as a decision. If that object had arrived from a hostile verifier, an RP following the
reference would have recorded `REFUSE_DECIDED` for bytes that are not the shape at all. Fixed by
requiring the fields to be what the shape says they are, in a fixed order so that `detail` strings
stay stable.

## What stays a limit

`tests/adversarial/_rt09-tampered.cbor` (381 bytes, same length as A1, one byte changed) is
decided `REFUSE_DECIDED` by both surfaces: **byte-level tampering inside a placeholder signature
is not detectable without cryptography**, and these fixtures deliberately carry placeholder
signatures (§18 of the draft warns about exactly this). It is listed as a limit, not counted as a
pass. A real deployment adds signature verification upstream and the outcome does not change;
that check is simply outside this bundle's scope.

## Reproduce

```bash
python tools/differential.py          # 17 objects, expect "BOTH SURFACES AGREE"
python tools/fuzz_mutate.py 3000      # expect "NO MUTANT PRODUCED AN ADMISSION"
```

Both run in CI. The mutation tally is written to `tests/fuzz_report.json` so the numbers in this
file can be re-derived rather than trusted.
