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

## Stage 3 — the rule matrix: seven rules had no object at all

`tools/kill_rules.py` switches off one rule at a time and asks two questions: does any object's
diagnosis change, and does any object become `ADMIT`?

| round | rules exercised | what it meant |
|---|---|---|
| 1 | 6 / 13 | **seven rules were implemented but untested.** The suite described 13 objects; it defended six rules |
| 2 | 12 / 13 | after adding six objects, one remained: `R4` (neither shape) was never reached, because an empty map is attributed *numerically* (it has no labels at all), not by `R4` — so a seventh object (`_rt20`, an error-shape field with no `error-code`) was needed |
| 3 | **13 / 13** | every rule is exercised; **two** are load-bearing against admission |

The second finding of this stage was in an object, not a rule: `_rt11-unknown-error-code.cbor`
carried `version` as the **string** `"1"`, so it was rejected by the *type* rule and the
error-code range rule it was written to test never fired. It had been passing for three versions
for the wrong reason. Regenerated with an integer version; the matrix now shows it killing
`R8`.

Load-bearing rules (removing them admits an object that should not be admitted): `R6` required
field absent (would admit `_rt10`), and `R10` affirming-with-codes (would admit `_rt17`). Both
are precisely the rules whose absence a naive implementation would exhibit — the "affirming
without the evidence digest" and "affirming despite failure codes" collapses this bundle exists
to make visible.

## What stays a limit

`tests/adversarial/_rt09-tampered.cbor` (381 bytes, same length as A1, one byte changed) is
decided `REFUSE_DECIDED` by both surfaces: **byte-level tampering inside a placeholder signature
is not detectable without cryptography**, and these fixtures deliberately carry placeholder
signatures (§18 of the draft warns about exactly this). It is listed as a limit, not counted as a
pass. A real deployment adds signature verification upstream and the outcome does not change;
that check is simply outside this bundle's scope.

## Reproduce

```bash
python tools/differential.py          # 24 objects, expect "BOTH SURFACES AGREE"
python tools/fuzz_mutate.py 3000      # expect "NO MUTANT PRODUCED AN ADMISSION"
python tools/kill_rules.py            # expect "EVERY RULE IS EXERCISED"
```

Both run in CI. The mutation tally is written to `tests/fuzz_report.json` so the numbers in this
file can be re-derived rather than trusted.

## Stage 4 — reading the draft again, and the range edges

Round 7 stopped adding coverage and went back to the two documents word by word. Three defects
came out of the text, one out of the range table, one out of our own check suite.

| what | where | what it says | what we had |
|---|---|---|---|
| digests are 32 octets | §9.3 of `draft-elekula-rats-ai-model-admission-00`, all three digests | `bstr; 32 octets` | only checked *non-empty*, so a 16-octet digest passed as a valid claim |
| half the collapse is already forbidden | §14.3 | "A server MUST NOT return HTTP 200 with an unsigned error in place of a required signed Attestation Result or Status Statement" | the note implied the draft says nothing, which understates it — the ask is now narrowed to the two shapes being mutually exclusive, plus the no-bytes case |
| `ear_status = −1` | AR4SI §2.3.2, "a verifier malfunction occurred" | — | mapped to "try again later", i.e. the Verifier breaking looked like a temporary condition |
| 127 is two different things | AR4SI 96–127 vs EAR §3.2 `incomplete = 127` | — | silently resolved to EAR; now written down as a resolution, with the AR4SI reading stated |
| the object count was typed by hand | `tools/run_checks.py` | `!= 20` next to the message "expected 13" | the number was maintained by editing it; a check whose expectation is a literal is a check that goes stale — the count is now derived from the registry source |

What the range edges bought: `tests/ear_boundary.json` (18 vectors) is the first place in this
bundle where a number is checked at both ends of its range instead of in the middle. It caught
`−1` on the first run.

## Stage 5 — the neighbour sweep, and a contradiction inside AR4SI-11

Before sending anything else, the two sources were re-swept on 2026-11-30 rather than trusted from
the previous round: datatracker for `draft-ietf-rats-*` updated since 2026-11-15 (six documents,
newest `ear-07` on 2026-11-27 — nothing newer), and the Veraison tracker for the word "incomplete".

| what | where | consequence |
|---|---|---|
| AR4SI moved to rev 11 | `draft-ietf-rats-ar4si-11`, 2026-10-30 | citations moved `-10` -> `-11`; the range boundaries were re-read and did **not** move, so the 17 boundary vectors keep their buckets |
| `127` has three answers in one document | AR4SI-11 §2.3.2 (`Incomplete` = **1**, contraindication = `96..127`), §2.3.4 ("127: Generic contraindicated reason"), §3.2 CDDL (`incomplete-label = JC<"incomplete", 127>`) | the overlap is not a reading we imposed; the resolution in `EAR-MAPPING.md` is now stated against a source that contradicts itself |
| the shipped tooling does not know `incomplete` | `veraison/ear#71`, opened 2026-11-23, still open | "New incomplete tier (127), taken from AR4SI-11. (not known by the current rev04 parser)" — the reference parser treats it as unparseable, and the thread proposes no wire-level outcome object. This is the gap, stated by someone else |

The honest reading of that last row: it is not a competitor to beat, it is the demand this bundle
answers. What the sweep did **not** produce: any new RATS document after `ear-07`, or any work
anywhere that ships bytes for the "no outcome" case.

## Stage 6 — the reference implementation, read rather than run (2026-12-01)

Every earlier stage tested *this* bundle. This one reads the implementation most likely to meet an
EAR-07 result first, because a bundle that only argues with itself is a closed loop.

What was read: `trusttier.go` (tier table and its error path), `attestation_result.go` (profile
constant), `trustclaim.go` (`Tier()` and `IsIncomplete()`), plus the tests that pin those behaviours
(`trusttier_test.go:46-48, 254`, `trustclaim_test.go:113-120`).

What it changed here: nothing in the code — the three findings are recorded in `COMPETITORS.md` §18 and
put to the authors as [veraison/ear#73](https://github.com/veraison/ear/issues/73). The point of
reading first was to ask a question that could be answered by looking at a file, instead of opening a
thread about something the code already settles.

What it did *not* establish: that a given EAR-07 byte string is rejected at runtime. No Go toolchain on
this machine, so the claim stays at "the code path returns an error for values outside the five", which
is what line 72 does. Running it is the next step, and it belongs to someone who can build the module.

### What we tried, and where it stopped

An attempt to turn "read" into "run", kept in the record because a failed attempt that is not written
down becomes a claim that was never tested:

1. A portable Go toolchain was fetched (`go1.23.10`, windows/amd64) and runs — `go version` answered.
2. `go build ./...` inside the module stops before compiling a line:
   `go: downloading go1.26.10 (windows/amd64)` then
   `dial tcp 142.251.33.209:443: ... proxy.golang.org` timeout. The module's own `go 1.26.10` directive
   makes the toolchain fetch mandatory, and this network has no module-proxy access.
3. The fallback — compile `trusttier.go` alone in GOPATH mode — needs `fxamacker/cbor/v2`, `veraison/go-cose`
   and `huandu/xstrings` because the file carries `MarshalCBOR`; `proxy.golang.org` is unreachable and the
   hand-vendoring step did not complete.

So the tier-table finding stays a reading of `trusttier.go:59-72`, not an execution. What *is* executable
evidence from this session: the build refusal above, which is a fact about outsiders building the
reference implementation on a network without proxy access, and is worth knowing before anyone promises
an interop run in a locked-down environment.

## Stage 7 — the first *executed* second implementation (2026-12-01)

Every earlier attempt to use someone else's code failed at the build step (Stage 6). This one did not,
because the second implementation is Python and this machine has Python.

Subject: `veraison/python-ear`, `src/trust_tier.py`, run unmodified through `tools/xcheck_python_ear.py`.
It knows four tiers — none, affirming, warning, contraindicated — and maps anything else to `none`
(`to_trust_tier` uses `dict.get(value, TRUST_TIER_NONE)`), for both the integer and the string form.

| input | their tier | our decision |
|---|---|---|
| `127` incomplete | `0` none | `NO_VERDICT_RETRY_LATER` |
| `99` crypto validation failed | `0` none | `REFUSE_DECIDED` |
| `126` contraindicated interior | `0` none | `REFUSE_DECIDED` |
| `1` unknown elements | `0` none | `NO_VERDICT_RETRY_LATER` |
| `-1` verifier malfunction | `0` none | `NO_VERDICT_FATAL` |
| `31`, `95` interval ends | `0` none | `ADMIT` / `WARN_DECIDED` |
| `0`, `2`, `32`, `96` | unchanged | matches |

Seven of the eleven inputs this repository tests come back as `none`. That is not a defect report: a
construction library may legitimately not care. What it does establish is that "the tooling already
handles this" is false in a way that leaves no trace — no exception, no log line, just a tier that
means "no claim". An RP built on the Python package would read an unfinished appraisal as silence.

Why this matters more than the Go reading: the Go package errors loudly (`not a valid TrustTier value`),
which a developer notices; the Python package answers quietly, which a relying party does not. Between
the two, the quiet one is the dangerous one, and it took an execution rather than a reading to see it.

Addendum — the other two implementations, read rather than run (no Rust or C toolchain on this machine):
`rust-ear` errors on `127` (`Unexpected TrustTier value: 127`), `c-ear` has only the four names and errors on
anything else. So the count is three refuse and one absorb.

And one negative result worth keeping: `rust-ear` represents the tier as `Option<TrustTier>`, so "no claim"
is a state of its own rather than `none`. Of the four, it is the only one that could express what the three
shapes in this bundle express, and it does so by accident of Rust idiom rather than by design. Credit where
it is due — it is an ally on that one point.

Caveat recorded rather than glossed: the two checkouts were not downloaded. The read came through the GitHub
contents API, which returns the current file verbatim, so the quotes are exact; but "read at a distance" is
what it is, and it is labelled as such in the comparison table.

Addendum — what a link check may claim (2026-12-01)

The bench used to fetch competitor pages over HTML. On this host `https://github.com/veraison/ear/issues/71`
times out at the TCP level while `https://api.github.com/repos/veraison/ear/issues/71` returns 200 in the
same minute; separately, github.com refuses automated fetching outright (`robots.txt`). Two different facts,
and the bench was reporting them as one.

The corrected position: an automated check may only assert that the **API** answer is live, because that is
what automation is permitted to ask. Reader-facing HTML is verified by opening it, not by asserting a
heartbeat. Saying "all competitor links return 200" when one of them was never fetched would be the same
species of error this repository is built to avoid — a claim that outruns its evidence.

So the preset now asks the API, and the distinction is written down instead of hidden behind a retry count.

Closing note on coverage (2026-12-01): the comparison above is not "a sample of implementations". A
repository search for `ar4si` returns two results, one of which is the draft's own home; a search for the
distinguishing phrase returns none. Four ports, all four examined, one executed. If a fifth appears, the
sentence in §20 becomes false and the search that shows it takes ten seconds.

### Addendum, same day: the anonymous checks ran out of their own budget

The two "is this visible to a stranger" checks hit `403` an hour later, with
`X-RateLimit-Remaining: 0` and `X-RateLimit-Limit: 60`. The same three URLs answered `200` with a
token in the same minute, so nothing was gone: the check had spent the budget of the very audience it
was asking about — sixty anonymous calls an hour, and this bundle had been doing outsider re-runs all
morning.

This is the link-check lesson in its second costume. The first costume was `github.com` HTML being
unreachable while `api.github.com` was fine, and the conclusion was "a check may only assert what
automation is allowed to ask". The second is subtler: **a check may only assert within the budget its
audience is granted, and must say so when it cannot.** A 403 with `remaining: 0` is not a verdict on
the resource; it is a verdict on our own appetite.

So: run the anonymous checks before the bulk API work, not after it, and read `X-RateLimit-Remaining`
before reading the status code. As of the same afternoon it is no longer only prose: `bench.http_verdict()` returns BLOCKED
for a 403 whose `X-RateLimit-Remaining` is 0 (or which carries `Retry-After`), with the reason
on the line, and the bench's `tools/test_http_ratelimit.py` pins six cases in both directions —
including a negative control that expects 403 and must still pass. Written here rather than
pushed into the bench repo, whose worktree carries unrelated uncommitted changes; sweeping them
up to make my two files travel is the same habit this bundle criticises. The original note stays
because the
receipt has to carry the caveat, not just the green.



## 2026-12-02 — the first outsider run, and a defect it found in a neighbour

For the first time someone we have never met ran a kit of ours on his own machine, offline, and
reported back. It was not this bundle: a twenty-vector UIBC receipt kit, kit v0.3.0. He ran
`verify_vectors.py` and `run_negative_control.py` and got 20/20 plus the negative control passing,
and he gave us the vector digest he ran so the claim is checkable rather than assertable. He also
tried a third-party implementation (proofbundle, `c8fabf2c`) and reported the honest outcome: that
project has no reader for the profile, so the full vector test was not measurable. He wrote "this is
not a pass for proofbundle", which is the sentence we would have had to write ourselves if he had
not.

The defect he found was ours and it was in the packaging, not the content: the archive stored entry
names with backslashes, so on Linux `vectors\vectors.json` extracts as a flat file and the runner
dies on FileNotFoundError. He worked around it with a byte-identical copy and still reported the
result.

Two consequences, both recorded here because the same mistake is easy to make again:

1. General CDDL tooling already existed and our lint was not new capability; likewise, a check we
   build after being told about a defect is not evidence we would have caught it. The guard below
   exists because an outsider looked, not because we were thorough.
2. A linter built on `zipfile.namelist()` is blind to this exact defect: CPython normalises `\` to
   `/` on both read and write, so the first version of our guard reported zero violations against a
   file that contained two. The guard that ships here reads the raw central-directory and local
   header name bytes, and its negative control is a synthetic archive whose bytes we patched so
   Python cannot launder them — it must FAIL. It does.

Checked with that guard: this bundle's archive, the 0.6.0 and 0.7.0 conformance archives, and the
0.3.0 core archive. All four carry zero backslash entries. So the defect was one build, not a habit
— and we only know that because we looked, not because we assumed.

## The guard, shipped rather than described (2026-12-02, v7.5.8)

Being told about a defect and then writing a check for it is not the same as preventing it, so the
guard is now part of the bundle instead of a file in a working directory:

```bash
python tools/zip_path_lint.py dist/*.zip       # 0 clean, 1 FAIL, 3 BLOCKED (unreadable is not clean)
python tools/zip_path_lint.py --rewrite x.zip  # writes x-posix.zip, entry names only
python tools/test_zip_lint.py                  # builds the defect on purpose, requires FAIL
```

`run_checks.py` calls the self-test, so a regression in the guard fails the suite rather than
silently passing a broken archive. The self-test's negative control is a byte-patched archive —
same-length name swap, so offsets and CRCs stay valid and Python cannot normalise the defect away.

One more thing came out of shipping it: `build_package.py` compared its hand-written include list
with the directory and immediately named five modules on disk that were not in the archive
(`build_package`, `build_submissions`, `negctl`, `xcheck_python_ear`, `xcheck_sentence`). All five
are build-time or network-bound dev tools, now listed as such. The rule stays, with the default
being "a new module must ship" — this list has drifted twice and the third time is not going to be
caught by memory.

## The status-3 claim, refuted by the draft's author (2026-12-02, v7.6.0)

For one day this bundle asserted that status 3 has no conforming encoding, and asked for `? 7`.
Kayode Elekula answered on the RATS list and in mail: label 7 is `SHA-256` over the exact
`COSE_Sign1` AAS token bytes (§9.5), and the AAS travels in the Appraisal Request (§9.1), so the
digest is computable whether or not validation completed. It identifies the object; it does not
attest success. Status 3 is "could not complete appraisal", not "had nothing to identify".

He was right on all of it, including the part that indicted us: `cddl_lint.py` accepted a status 3
with a digest while `rp_decide.py` rejected it. The claim was ours, the invented constraint was
ours, and both had been published. What changed in v7.6.0:

- `rp_decide.py` no longer rejects a digest on status 3; the constraint is gone, not softened.
- `cases/conforming/A2c.cbor` is the encoding that was said to be impossible: lint PASS, decision
  `NO_VERDICT_RETRY_LATER`. It is a positive test, so the retraction cannot silently reverse.
- `_rt13` is re-cut as *status 3 with a 16-octet label 7*: presence is legal, length is not. The
  rule that catches it is `digest32`, which is in the text.
- `CDDL-CONFORMANCE.md` carries the withdrawal in place, and the `? 7` proposal is withdrawn from
  the bundle, the mail and the RATS list post.

The error is of the same family as the four recorded earlier: a reading of the text was promoted
to the text, and our own two tools were never run against each other. This time the refutation
came from outside, in public, one day after we published. The countermeasure that would have
caught it is cheap and is now part of the suite: build one case per rule and decide it with both
surfaces; any disagreement between lint and decision is a finding, not a detail.

## F-1204-01 — step 5 asked for a value the compressor owns (2026-12-04)

Reported by an unrelated runner (Lars Kersten Kroehl, lars@moltrust.ch, 2026-12-03 23:37 CST),
who ran the outsider kit on Linux / Python 3.13.18 / cbor2 6.3.0 / zlib 1.3.

What he got: exit codes 0, 0, 2, 1 for steps 1-4 (all as expected), `run_all` 6/6 matched,
the shipped package 91 entries / 96,299 B / `d7cdb3bb…` confirmed. His rebuild, however,
was `f29ce402…` at 95,794 B instead of `d7cdb3bb…` at 96,299 B.

Why: 91 entries, **all CRCs equal**, timestamps, external attributes and creator/extractor
versions equal; only the deflate output differed (84,164 B vs 84,669 B; 71 of 91 entries
smaller on his machine). The reference value in step 5 was therefore valid only next to the
machine that built the package. That is a defect in this kit's specification, not an error
in his execution.

Fix (not yet shipped):
1. Publish an entry-list digest computed over name, CRC, uncompressed size, mtime and
   external attributes — independent of the compressor.
2. Keep the container sha256 as informational, labelled with the zlib version that produced it.
3. Offer a `ZIP_STORED` build whose container hash does travel across machines.
4. `receipt_template.json`: add `zlib_version`, and accept "container differs / entry list and
   CRCs equal" as a pass for step 5.

Demonstration on the published asset (`rats-v7.6.1-outsider-kit.zip`,
`8a89e129…371a`, 102,672 B), author's own run, 2026-12-04:

- inner package: 91 entries, 96,299 B, `d7cdb3bb…` (matches the release)
- entry-list digest: **`4cde4bf7ba11644c2a1093c77e78622f3c84b6fcb24eb87e7230cff0a8e5e4ba`**
- after a `ZIP_STORED` rebuild: 91 entries, 210,335 B, container
  `6e5eb63a…ac7fc53`, **same digest**

Recompute it yourself, no dependency:

```
python - <<'PY'
import zipfile, hashlib, sys
z = zipfile.ZipFile(sys.argv[1] if len(sys.argv) > 1 else "rats-verifier-outcome-v7.6.1.zip")
rows = sorted(f"{i.filename}\t{i.CRC & 0xFFFFFFFF:08x}\t{i.file_size}\t"
              f"{i.date_time[0]:04d}-{i.date_time[1]:02d}-{i.date_time[2]:02d}T"
              f"{i.date_time[3]:02d}:{i.date_time[4]:02d}:{i.date_time[5]:02d}\t{i.external_attr:08x}"
              for i in z.infolist())
print(hashlib.sha256(("\n".join(rows) + "\n").encode()).hexdigest())
PY
```

Scope: this does not make a `ZIP_DEFLATED` container hash portable, and it turns no gate
green. One unrelated runner's report is evidence, not a signature.
