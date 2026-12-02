# How an outsider submits a run (and how we read it)

Most "please test this" requests produce a paragraph of thanks. This bundle tries to produce an
artefact instead: a submission file that either matches the fixed expectations or does not, checked
by code you can read in `tools/verify_submission.py`.

## What to run

```bash
git clone https://github.com/zhaoxinghua09-cell/rats-verifier-outcome-fixtures
cd rats-verifier-outcome-fixtures
pip install cbor2
python tools/run_checks.py          # sanity: the reference surface passes its own set
```

Then, with **your own** parser, produce a decision for every object below:

The fixed set is **every object in `cases/REGISTRY.json` (21 cases)**; the registry is the
source of truth and this table is a copy of it:

| object | expected decision |
|---|---|
| `cases/case-A1.cbor` | `REFUSE_DECIDED` |
| `cases/case-A2.cbor` | `NO_VERDICT_RETRY_LATER` |
| `cases/case-B1.cbor` | `NO_VERDICT_FATAL` |
| `tests/adversarial/_rt04-mixed.cbor` | `MALFORMED` |
| `tests/adversarial/_rt05-status-string.cbor` | `MALFORMED` |
| `tests/adversarial/_rt06-null-auth-decided.cbor` | `MALFORMED` |
| `tests/adversarial/_rt07-text-approved.cbor` | `NO_VERDICT_FATAL` |
| `tests/adversarial/_rt08-truncated.cbor` | `MALFORMED` |
| `tests/adversarial/_rt09-tampered.cbor` | `REFUSE_DECIDED` |
| `tests/adversarial/_rt10-incomplete-result.cbor` | `MALFORMED` |
| `tests/adversarial/_rt11-unknown-error-code.cbor` | `MALFORMED` |
| `tests/adversarial/_rt12-unknown-label.cbor` | `MALFORMED` |
| `tests/adversarial/_rt13-short-digest-on-status3.cbor` | `MALFORMED` |
| `tests/adversarial/_rt14-mixed-labels.cbor` | `MALFORMED` |
| `tests/adversarial/_rt15-empty-map.cbor` | `MALFORMED` |
| `tests/adversarial/_rt16-status-four.cbor` | `MALFORMED` |
| `tests/adversarial/_rt17-affirming-with-codes.cbor` | `MALFORMED` |
| `tests/adversarial/_rt18-refuse-without-reason.cbor` | `MALFORMED` |
| `tests/adversarial/_rt19-numeric-unattributable.cbor` | `MALFORMED` |
| `tests/adversarial/_rt20-no-shape-keys.cbor` | `MALFORMED` |
| `tests/adversarial/_rt21-digest-short.cbor` | `MALFORMED` |

Decision vocabulary (six values, defined in `README.md`): `ADMIT`, `REFUSE_DECIDED`,
`NO_VERDICT_RETRY_LATER`, `NO_VERDICT_RETRYABLE`, `NO_VERDICT_FATAL`, `MALFORMED`.
If your implementation has different names, map them explicitly in your submission's `method`
field — the point is that *you* state the mapping, not that you adopt our spelling.

## What to write

```json
{
 "implementation": "your code, version, commit",
 "date": "YYYY-MM-DD",
 "operator": "who ran it (a person, an organisation, or a CI run)",
 "method": "how you decided each case, one line",
 "results": [
  {"file": "cases/case-A1.cbor", "decision": "REFUSE_DECIDED"}
 ]
}
```

## What we do with it

```bash
python tools/verify_submission.py your-submission.json
```

- `SUBMISSION ACCEPTED` — your decisions agree with ours on all 20. It says your implementation
  agrees; it does not certify your implementation.
- `SUBMISSION REJECTED` — mismatches are printed one by one, with both values. This is usually
  more useful than acceptance: a mismatch localises the disagreement to one object.
- Omitted cases count as missing, never as passes. Extra rows are printed and ignored.

## Honest accounting of who has done this

- Maintainer self-check: `tests/submissions/_selfcheck.json` (label: self-check, not an outsider).
- Machine-independent runs: performed on a different machine with no credentials, labelled
  `MACHINE-INDEPENDENT` in `TIERS.md`; they do not become outsider evidence by repetition.
- **No third-party submission exists yet.** Until one arrives, no text in this repository may
  describe the bundle as externally verified. That sentence is the gate this file is meant to
  unlock.

