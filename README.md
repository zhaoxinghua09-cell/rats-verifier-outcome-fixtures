# RATS verifier-outcome fixtures: two failure wire shapes that must not be merged

Fixtures and a reference decision surface for a RATS Passport profile where the Verifier
does not affirm. Companion to a one-page comment on
`draft-elekula-rats-ai-model-admission-00` §9.3 (result status) and §14 (protocol errors).

**Claim under test.** An Relying Party must never infer a verdict from transport. Exactly two
wire shapes exist and they are disjoint: a signed Attestation Result whenever the Verifier
produced a signed result (status 1 / 2 / 3, where 3 is "not assessed" and is not a verdict), and a §14.1 protocol Error when it produced none.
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
| `cases/conforming/A1c`, `A2c`, `B1c` | **Appendix-B-conforming** twins | `REFUSE_DECIDED` / `NO_VERDICT_RETRY_LATER` / `NO_VERDICT_FATAL` | the three cases above fail the published CDDL on four types; these do not. `A2c` carries label 7 on status 3: §9.5 makes that digest an identifier of the AAS, not a claim that it was validated. See `CDDL-CONFORMANCE.md` |
| `tests/expected.json` | 5 adversarial objects | mixed status+error, string status, null digest, text-only approval, truncated bytes | each must be `MALFORMED` or no-verdict, never admission |
| `tests/adversarial/_rt10…_rt21` | 12 adversarial byte objects | missing evidence-digest; error code outside 1..21; unknown extra label; status 3 whose label 7 is 16 octets; mixed label spellings; empty map; status 4; affirming with failure codes; refusal without a reason; an unattributable numeric label; an error field with no error-code; an evidence-digest that is 16 octets, not the 32 §9.3 fixes | each is caught by a distinct rule — the mapping is in `tests/kill_matrix.json` |
`tests/paired.json` is the pairing that "paired tests" asks for: the same object as CBOR bytes and as its JSON reading view, each row carrying the decision it must produce, all seven pairs re-checked on every run.

| `tests/ear/` | 10 EAR claims-sets + `tests/ear_boundary.json` | affirming / warning 33 / contraindicated / incomplete 127 / none 0 / unknown 1 / out-of-range / self-contradictory / no-status / text-lies | what an EAR consumer lands on, via `tools/ear_map.py` |

Every case exists twice: as CBOR bytes (the wire form) and as a JSON view that pairs 1:1 with
those bytes. JSON is a reading aid, **not** an alternative encoding; the SHA-256 of the CBOR
bytes is recorded in `cases/MANIFEST.sha256`.

## Run it

```bash
pip install "cbor2==6.3.0"   # pinned; RUN-ME-FIRST.md carries the same pin
python tools/run_checks.py
```

Expected: `MANIFEST OK`, `3/3 fixtures match expected decisions`, `5/5 + 12/12 adversarial objects
handled`, `10/10 EAR mapping`, `text-invariance OK`, exit 0. Single case:

```bash
python tools/rp_decide.py cases/case-A1.cbor
python tools/ear_map.py tests/ear/contraindicated.json
```

The same two commands run in CI on Python 3.10/3.11/3.12 (`.github/workflows/checks.yml`),
so the badge is evidence rather than decoration.

`tools/rp_decide.py` is a reference decision function, not an implementation: it maps the two
wire shapes onto six explicitly distinct outcomes (`ADMIT`, `REFUSE_DECIDED`,
`NO_VERDICT_RETRY_LATER`, `NO_VERDICT_RETRYABLE`, `NO_VERDICT_FATAL`, `MALFORMED`).

If your deployment already emits EAR, you do not need to change format: `tools/ear_map.py`
maps an EAR claims-set onto the same buckets, including AR4SI's full code ranges and EAR's
`incomplete` (127) tier. See `EAR-MAPPING.md`; comparisons with the neighbouring work are in
`COMPETITORS.md`; the four predictable objections (and our answers) are in `OBJECTIONS.md`;
the scope and the security suppressions are argued in `THREAT-MODEL.md` (repository maintenance, not part of the technical proposal).

The one page is also a rendered artefact, not only a Markdown note: `one-pager.html` is the same
text laid out for A4, so a reader who wants to hand it to a colleague does not have to re-typeset
it (and the reviewer cannot be told "read the .md, it's roughly this"). `COMPETITORS.md` now lists
nineteen neighbours. Two are worth reading before ours: the RATS Working Group's own
`draft-ietf-rats-multi-verifier-01`, which settles the topology and deliberately says nothing about
the wire format (a complement, not a rival), and `veraison/ear#71`, where the reference
implementation reports that its parser does not know the `incomplete` tier at all — the seam,
acknowledged by the tooling that ships today.
The bytes are CMW-shaped, because the rule has to survive being wrapped
(`draft-ietf-rats-msg-wrap-21`).

## Disagreeing in writing

```bash
python tools/verify_submission.py tests/submissions/your-run.json
```

Seven fixed cases, one decision each, checked mechanically; `CONFORMANCE.md` has the template.
`tests/submissions/_selfcheck.json` is a self-check (matched 7/7, **not** outsider evidence);
`tests/submissions/_negative_control.json` is deliberately wrong and must be rejected (it is:
one mismatch printed, one omitted case reported missing, exit 1).

## Two surfaces, one rule (and what they found)

```bash
python tools/differential.py     # both implementations, same objects -> must agree
python tools/fuzz_mutate.py 3000 # deterministic byte mutation -> no mutant may admit
```

`tools/rp_decide.py` and `tools/rp_decide_spec.py` share no code: the second was written from
the rule to check that the fixtures are decidable by a reader, not only by the author. They
disagreed 5/17 on first contact and 6/3000 under mutation; **all seven were defects in our own
artefacts** (two of them in the note's prose, one a `CBORTag`-wrapped result read as a decision).
`FINDINGS.md` lists them before and after. The layer at which each object is rejected is in
`LAYERS.md` — the item `draft-sokolov-rats-aep-composition-05` asks every vector to state.

Two further guards, because an index and a reading view are also things that can lie:

```bash
python tools/encoding_parity.py   # JSON reading view == CBOR wire form == stated decision
python tools/build_registry.py    # regenerate cases/REGISTRY.json; run_checks verifies no drift
```

`cases/REGISTRY.json` is one machine-readable index of all 21 objects (path, bytes, sha256,
decision, layer, why). `tools/run_checks.py` rebuilds it and fails if any file's hash or size
no longer matches — so the index cannot describe a bundle that has moved.

And one question the vector count does not answer: **is every rule defended?**

```bash
python tools/kill_rules.py        # switch one rule off at a time; what escapes?
```

14 rules, each exercised by at least one object, **2 of them load-bearing against admission**
(remove the required-field rule and `_rt10` is admitted; remove the affirming-codes rule and
`_rt17` is admitted). This is also how a fixture was caught testing the wrong rule for three
versions — `_rt11`'s `version` was a string, so the type rule fired instead of the code-range
rule it was written for (`FINDINGS.md`, stage 3).

## What is deliberately not here

- No valid cryptographic signatures. Fixture signatures are placeholders and are **not**
  cryptographic test vectors (§18 of the draft warns about exactly this).
- No claim about model quality, safety or correctness.
- No claim that `measured` trustworthiness holds where §7.6/§7.7 are unmet; the fixtures carry
  that boundary explicitly instead of upgrading a value because a signature exists.
- No human-outsider receipt for this bundle. Review tiers are recorded in `TIERS.md`.

## Licence

Text: CC BY 4.0. Code (`tools/`): BSD-3-Clause. See `LICENSE`.


## Where this is being argued

The `127` reading and whether an interop comparison is wanted at all are now put to the implementation
whose parser hits this first: https://github.com/veraison/ear/issues/73 (refs #71, #72). If the answer
there is that `127` should be read as a contraindication, the change here is one line; the point of
asking in public is that the answer is recorded next to the code that has to live with it.

> Link checks here ask the GitHub API, not the HTML page. github.com refuses automated fetching
> (`robots.txt`) and times out from some networks; the API is what automation may verify. Reader-facing
> page links in this repository have been opened by hand. See `FINDINGS.md`, addendum of 2026-12-01.

## Evidence record, and what it borrows (2026-12-13)

`RESULTS.json` is one machine-readable record of a run, shaped to the MUST members of
[draft-watts-protocol-test-evidence-profile-00](https://www.ietf.org/archive/id/draft-watts-protocol-test-evidence-profile-00.html)
§4: `schema_version`, `record_id`, `subject`, `test_suite`, `implementation`, `environment`,
`run`, `cases`, `result_summary`, `provenance`, plus a `limitations` array. It is deterministic:
two runs on the same commit produce the same bytes, so `tools/emit_results.py --check` can be
run by anyone.

`FILE-MANIFEST.json` gives every tracked file its license, pinned commit, path and SHA-256 —
the practice C2PA conformance assets use for committed binaries ("source URL, pinned source
commit, license, and SHA-256 digest"). A digest-only list (`SHA256SUMS`) tells you the bytes are
unchanged; it does not tell you what you are allowed to do with them.

Borrowed deliberately, from four places:

| source | what we took |
|---|---|
| [web-platform-tests](https://github.com/web-platform-tests/wpt/blob/master/docs/writing-tests/making-a-testing-plan.md) | case ids that name the behaviour under test, so a failure is readable without opening the harness |
| [in-toto attestation bundles](https://github.com/in-toto/attestation/blob/main/spec/v1/bundle.md) | one artifact, one record; the record names what it covers instead of pointing at a pile of logs |
| [C2PA conformance assets](https://c2pa.wiki/specifications/) | per-file manifest entries with source, commit, license, digest |
| draft-watts §4 | the field set above, and the rule that missing values are not fabricated |

What this does **not** claim: no third-party replication covers this revision; the external-AI
review receipt is not in hand; one platform was measured. Those are named in `RESULTS.json`
`limitations[]` rather than left to a reader to discover.


## Same record, another format (2026-12-13)

`RESULTS.json` follows the shape of
[draft-watts-protocol-test-evidence-profile-00](https://www.ietf.org/archive/id/draft-watts-protocol-test-evidence-profile-00.html) §4.
The supply-chain world next to it speaks in-toto. Rather than claim "compatible", `tools/profile_map.py`
emits `RESULTS-in-toto.json` and prints what survives:

| draft-watts field | in-toto home | status |
|---|---|---|
| `subject.digest` | `statement.subject[0].digest.sha256` | kept |
| `environment` | `predicate.configuration[]` | kept |
| `run.status` | `predicate.result` | kept |
| `provenance.source_revision` | `predicate.configuration` | kept |
| `test_suite.digest`, `implementation.digest` | `predicate.configuration` | partial |
| `cases[]`, `result_summary`, `limitations` | predicate extension members | partial |
| `schema_version`, `record_id` | no home; the predicate type carries the version | dropped |
| `run.exit_code` | no home in test-result v0.1 | dropped |

The dropped rows are the point: a format that keeps only the verdict loses the exit code and the
record identity, and a consumer comparing two runs needs to know that before it compares them.

`tools/check_intoto.py` validates `RESULTS-in-toto.json` against the rules transcribed from
`spec/v1/statement.md` and `spec/v1/digest_set.md` (fetch 2026-12-13): exact `_type`, non-empty
`subject` with a DigestSet of supported algorithms in lowercase hex, an absolute `predicateType`,
and a test-result `result` of PASS/FAIL/WARN. A control that uppercases a digest is rejected.
