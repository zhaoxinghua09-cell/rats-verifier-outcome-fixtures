# Mapping EAR onto this bundle's decisions

`tools/ear_map.py` takes an EAR claims-set (JSON view) and returns one of this bundle's
buckets. It exists so an EAR implementation can be checked against this surface without
changing its own format.

## Tiers are ranges, not four numbers

AR4SI enumerates whole ranges ([draft-ietf-rats-ar4si-11 §2.3.2](https://www.ietf.org/archive/id/draft-ietf-rats-ar4si-11.html)); the boundaries are unchanged from `-10`, re-read on 2026-11-30:

| Code space | Tier |
|---|---|
| `0` | none |
| `1` | unknown elements (the Verifier could not evaluate) |
| `-1` | verifier malfunction |
| `2..31`, `-32..-2` | affirming (standard / non-standard reason) |
| `32..95`, `-96..-33` | warning |
| `96..127`, `-128..-97` | contraindicated (AR4SI-11 prose) — see the note below on `127` |
| `127` | incomplete — the label EAR-07 §3.2 adopts: `ar4si.trustworthiness-tier-incomplete-label = ar4si.JC<"incomplete", 127>` |

Note that AR4SI-11 writes `96..127` for contraindication (§2.3.2) **and** labels `incomplete` as `127` in its own §3.2 CDDL. The two readings share the byte; the row above resolves it the EAR way and says so. An RP that follows only AR4SI-11's prose would read `127` as the worst contraindication, and that is a legitimate reading of that document — which is exactly why the next section exists rather than a silent choice in code.

An implementation that compares only against `2 / 32 / 96 / 0` will mis-handle `33`,
`99` and `127`. Our adversarial case `_rt13` and the EAR case `warning.json` (value `33`)
exist for exactly that bug.

## The mapping

| EAR state | Bucket | Why |
|---|---|---|
| `affirming` (2..31), no worse claim in the vector | `ADMIT` | The Verifier made an affirmative decision; local RP policy still applies. |
| `warning` (32..95) | `WARN_DECIDED` | Decided, but not affirmative. Whether that is admissible is RP policy, not ours. |
| `contraindicated` (96..126) | `REFUSE_DECIDED` | Decided refusal. |
| `incomplete` (127) | `NO_VERDICT_RETRY_LATER` | The appraisal could not be completed; no outcome exists to act on. |
| `none` (0), or no `ear_status` at all | `NO_VERDICT_RETRY_LATER` | No claim was made. Not a pass, not a refusal. |
| value `1`, out-of-range code, unknown tier name | `NO_VERDICT_RETRY_LATER` | EAR requires treating unknown values as "could not determine". Never inferred upward. |
| `-1` (verifier malfunction) anywhere in the vector | `NO_VERDICT_FATAL` | A broken Verifier is not a retryable transport problem. |
| `ear_status` of higher trust than the worst vector claim | `MALFORMED` | Violates EAR's own worst-claim rule; the claims-set contradicts itself. |

## Two rules that are implemented, not promised

1. **Text never decides.** `ear_status_details` and `ear_trustworthiness_vector_details` are
   read for nothing. EAR says an RP "MUST NOT base automated decisions on it"; `run_checks.py`
   proves it by flipping the details text of an affirming token to "contraindicated: do not admit"
   and asserting the bucket does not move (`text-invariance OK`).
   This mirrors the same rule on the other wire shape: a `message` string in a protocol error
   never turns a failure into an approval.
2. **Unknown is never inferred.** Only registered codes map to an admitting bucket. `1`,
   `200`, `"affirmingish"` all land in a no-verdict bucket with the reason recorded.

## Usage

```bash
python tools/ear_map.py tests/ear/contraindicated.json
# {"file": "tests/ear/contraindicated.json", "bucket": "REFUSE_DECIDED",
#  "detail": "contraindicated tier: an appraisal outcome exists"}
```

The ten reference claims-sets and their expected buckets are in `tests/ear/` and
`tests/ear_expected.json`, and are part of `python tools/run_checks.py`.

## Range edges, checked one at a time

`tests/ear_boundary.json` holds 18 single-value vectors: both ends of every AR4SI range
(−128, −97, −96, −33, −32, −2, −1, 0, 1, 2, 31, 32, 95, 96, 126, 127, 128). The expected
bucket for each was written from the published text, not copied out of `ear_map.py`, and
`tools/run_checks.py` re-runs them every build. The first run found a real defect: `ear_status = −1`
(a Verifier malfunction) fell through the tier table into "unhandled tier" and came out as
`NO_VERDICT_RETRY_LATER`, i.e. the one value that says *the Verifier itself broke* was being
classified as *try again later*. It is now `NO_VERDICT_FATAL`.

## Two byte values are overloaded, and AR4SI-11 does not settle them

| value | draft-ietf-rats-ar4si-11 | draft-ietf-rats-ear-07 | this bundle |
|---|---|---|---|
| 127 | three answers inside one document: §2.3.2 puts it in the contraindicated range `96..127` and gives `Incomplete` the value `1`; §2.3.4 lists it as "Generic contraindicated reason"; §3.2 CDDL defines `trustworthiness-tier-incomplete-label = JC<"incomplete", 127>` | the `incomplete` label, `JC<"incomplete", 127>` in §3.2 | incomplete → `NO_VERDICT_RETRY_LATER` |
| 1 | "unknown elements", a *none*-tier value | in §3.2 the tier table puts `incomplete` at 127; the `ear_components_bound` CDDL comment says "the affirming (2), contraindicated (96) and **incomplete (1)** tiers" and codes 1 as `could-not-determine` | not inferred → `NO_VERDICT_RETRY_LATER` |

Neither choice is free: an RP that follows AR4SI reads 127 as the worst contraindication, an EAR
reader reads it as "no appraisal completed". We take the EAR reading *because the claims-set is an
EAR*, and we say so instead of leaving it to whoever reads the code. The value-`1` discrepancy is not only inside EAR-07 (tier table
vs the `ear_components_bound` comment): AR4SI-11 §2.3.2 assigns `Incomplete` the value `1` outright and gives `127` to
contraindication, while its §3.2 CDDL labels `incomplete` as `127`. Recorded here as an
observation for the WG, not as something we resolved — we only fix our own side of it,
`ear_status = 1` never being promoted into affirmation.

For byte 1 the practical consequence is the one already stated in `ear_map.py`: an unrecognised
or unknown value is never promoted into affirmation, whatever tier name a local table would give it.

## Revision drift, stated rather than hidden

This bundle cited `draft-ietf-rats-ear-06` until 2026-11-30, when a datatracker query for RATS documents
updated since 1 October showed `-07` published on 2026-11-27. The values this bundle depends on were
re-read in `-07` before the citation was moved: `ar4si.trustworthiness-tier-incomplete-label =
ar4si.JC<"incomplete", 127>` (unchanged), "A Relying Party MUST NOT base automated decisions on it"
for the details claims (unchanged), and the `ear_components_bound` comment still reads "affirming (2),
contraindicated (96) and incomplete (1) tiers" while coding 1 as `could-not-determine` (unchanged).
A revision that silently moved one of those would have invalidated every EAR vector here, so the
check is re-run rather than assumed: `tests/ear_boundary.json` reads the tiers by value, not by
revision number, and `tools/run_checks.py` re-asserts all 18 edges on every build.

The same drill was run for AR4SI on 2026-11-30: the citation moved from `-10` to
`draft-ietf-rats-ar4si-11` (published 2026-10-30) after re-reading §2.3.2, §2.3.4 and §3.2.
The range boundaries did **not** move (`2..31`, `-2..-32`, `32..95`, `-33..-96`, `96..127`,
`-97..-128`, `0`, `1`, `-1`), so the range edges keep their expected buckets (the one addition is `99`, singled out below). What
`-11` did add is the self-contradiction on `127` documented above, which strengthens the
case for stating the resolution instead of leaving it in code.
