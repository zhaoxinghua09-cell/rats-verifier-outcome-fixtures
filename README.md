# RATS verifier-outcome fixtures: two failure wire shapes that must not be merged

Fixtures and a reference decision surface for a RATS Passport profile where the Verifier
does not affirm. Companion to a one-page comment on
`draft-elekula-rats-ai-model-admission-00` §9.3 (result status) and §14 (protocol errors).

**Claim under test.** An Relying Party must never infer a verdict from transport. Exactly two
wire shapes exist and they are disjoint: a signed Attestation Result whenever the Verifier
reached a decision (status 1 / 2 / 3), and a §14.1 protocol Error when it produced none.
Status 2 is a decided refusal, status 3 is no verdict, diagnostic text never decides, and
anything fitting neither shape is rejected before an outcome is recorded.

This is an individual comment, not a WG position, and it does not propose changing the draft's
protocol or scope — only one sentence on mutual exclusivity.

## Cases

| case | shape | expectation | what it pins down |
|---|---|---|---|
| `cases/case-A1` | signed result, `status 2` | `REFUSE_DECIDED` | non-affirming is a decision, not a silence |
| `cases/case-A2` | signed result, `status 3` | `NO_VERDICT_RETRY_LATER` | not-assessed is no verdict either way |
| `cases/case-B1` | protocol error, code 1 | `NO_VERDICT_FATAL` | a protocol error asserts nothing about the deployment |
| `tests/expected.json` | 5 adversarial objects | mixed status+error, string status, null digest, text-only approval, truncated bytes | each must be `MALFORMED` or no-verdict, never admission |

Every case exists twice: as CBOR bytes (the wire form) and as a JSON view that pairs 1:1 with
those bytes. JSON is a reading aid, **not** an alternative encoding; the SHA-256 of the CBOR
bytes is recorded in `cases/MANIFEST.sha256`.

## Run it

```bash
pip install cbor2
python tools/run_checks.py
```

Expected: `MANIFEST OK`, `3/3 fixtures match expected decisions`, `5/5 adversarial objects
handled`, exit 0. Single case:

```bash
python tools/rp_decide.py cases/case-A1.cbor
```

`tools/rp_decide.py` is a reference decision function, not an implementation: it maps the two
wire shapes onto six explicitly distinct outcomes (`ADMIT`, `REFUSE_DECIDED`,
`NO_VERDICT_RETRY_LATER`, `NO_VERDICT_RETRYABLE`, `NO_VERDICT_FATAL`, `MALFORMED`).

## What is deliberately not here

- No valid cryptographic signatures. Fixture signatures are placeholders and are **not**
  cryptographic test vectors (§18 of the draft warns about exactly this).
- No claim about model quality, safety or correctness.
- No claim that `measured` trustworthiness holds where §7.6/§7.7 are unmet; the fixtures carry
  that boundary explicitly instead of upgrading a value because a signature exists.
- No human-outsider receipt for this bundle. Review tiers are recorded in `TIERS.md`.

## Licence

Text: CC BY 4.0. Code (`tools/`): BSD-3-Clause. See `LICENSE`.
