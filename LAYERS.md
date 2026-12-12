# Where each object is rejected (the layer, not just the verdict)

`draft-sokolov-rats-aep-composition-05` requires each vector to identify "the exact input bytes,
the expected layer of rejection, the expected EAR fields and the expected application decision".
This file supplies the third item. Layers, from earliest to latest:

| layer | name | rejection means |
|---|---|---|
| L0 | bytes | the input is not a decodable object (truncated, not CBOR, empty) |
| L1 | shape | decodable, but it is neither shape — or both at once |
| L2 | fields | one shape, but a field is absent, unknown, or of the wrong type |
| L3 | consistency | fields present and typed, but the combination is self-contradictory |
| L4 | appraisal | the object is well-formed; its meaning is read (affirm / refuse / no verdict) |
| L5 | policy | RP-side admission policy, outside this bundle |

| object | expected decision | layer | what fires first |
|---|---|---|---|
| `cases/case-A1` | `REFUSE_DECIDED` | — (accepted) | well-formed; read at L4 |
| `cases/case-A2` | `NO_VERDICT_RETRY_LATER` | — (accepted) | well-formed; read at L4 |
| `cases/case-B1` | `NO_VERDICT_FATAL` | — (accepted) | well-formed; read at L4 |
| `_rt04-mixed` | `MALFORMED` | **L1** | carries `status` and `error-code` in one map |
| `_rt05-status-string` | `MALFORMED` | **L2** | `status` is the string `"2"`, not integer 2 |
| `_rt06-null-auth-decided` | `MALFORMED` | **L3** | decided refusal with no established authorization digest |
| `_rt07-text-approved` | `NO_VERDICT_FATAL` | — (accepted) | text says "approved", code says failure: text loses |
| `_rt08-truncated` | `MALFORMED` | **L0** | 40 bytes of a 381-byte object: not decodable |
| `_rt09-tampered` | `REFUSE_DECIDED` | **not detected** | placeholder signatures — see `FINDINGS.md` |
| `_rt10-incomplete-result` | `MALFORMED` | **L2** | affirming status without `evidence-digest` |
| `_rt11-unknown-error-code` | `MALFORMED` | **L3** | `error-code` outside the enumerated 1..21 |
| `_rt12-unknown-label` | `MALFORMED` | **L2** | a label the shape does not define |
| `_rt13-short-digest-on-status3` | `MALFORMED` | **L2** | status 3 with a 16-octet label 7: presence is legal, length is not |
| `_rt14-mixed-labels` | `MALFORMED` | **L1** | integer and text label spellings inside one map |
| `_rt15-empty-map` | `MALFORMED` | **L1** | an empty map is neither shape — and not a no-verdict |
| `_rt16-status-four` | `MALFORMED` | **L3** | status 4, outside the enumerated 1/2/3 |
| `_rt17-affirming-with-codes` | `MALFORMED` | **L3** | affirming status carrying failure codes |
| `_rt18-refuse-without-reason` | `MALFORMED` | **L3** | decided refusal with an empty reason array |
| `_rt19-numeric-unattributable` | `MALFORMED` | **L1** | numeric label 1 alone: status or version, so neither |
| `_rt20-no-shape-keys` | `MALFORMED` | **L1** | an error-shape field with no error-code |
| `_rt21-digest-short` | `MALFORMED` | **L2** | `evidence-digest` is 16 octets: §9.3 fixes it at 32 |

Two things this table makes visible that a verdict alone does not:

1. **Only one object fails at L0.** Truncation is not the interesting attack — a hostile or broken
   producer produces *decodable, well-typed, self-consistent* objects with the wrong meaning. Of
   the fifteen rejections here, **fourteen** happen at L1–L3 and one at L0 (`cases/REGISTRY.json`
   counts them, so the sentence cannot drift).
2. **Layer order is a testable property.** If an implementation rejects `_rt04` at L2 (as a
   missing field) instead of L1 (as a mixed shape), it will still print "MALFORMED" — the decision
   matches while the diagnosis is wrong. `tools/rp_decide_spec.py` prefixes its `detail` with the
   layer (`L1 both shapes in one object`), and `tools/differential.py` compares decisions, so a
   wrong layer shows up as agreement with a different reason: readable, not silent.
