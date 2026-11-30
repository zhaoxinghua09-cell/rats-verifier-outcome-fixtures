# Mapping EAR onto this bundle's decisions

`tools/ear_map.py` takes an EAR claims-set (JSON view) and returns one of this bundle's
buckets. It exists so an EAR implementation can be checked against this surface without
changing its own format.

## Tiers are ranges, not four numbers

AR4SI enumerates whole ranges ([draft-ietf-rats-ar4si-10 §3.2](https://www.ietf.org/archive/id/draft-ietf-rats-ar4si-10.html)):

| Code space | Tier |
|---|---|
| `0` | none |
| `1` | unknown elements (the Verifier could not evaluate) |
| `-1` | verifier malfunction |
| `2..31`, `-32..-2` | affirming (standard / non-standard reason) |
| `32..95`, `-96..-33` | warning |
| `96..126`, `-128..-97` | contraindicated |
| `127` | incomplete — added by [draft-ietf-rats-ear-06](https://datatracker.ietf.org/doc/draft-ietf-rats-ear/06/) |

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
