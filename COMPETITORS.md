# Where this sits among the neighbouring work

Written 2026-11-30; revised after reading the current texts (links checked anonymously on
2026-11-30); source audit of the reference implementation added 2026-12-01.

The honest short version, revised after reading items 13–15: **we are not the first to ask for
negative test vectors, and we are not the first to state the rule.** `draft-sokolov-rats-aep-composition-05`
asks for vectors, `draft-elekula-rats-pqc-attestation-00` makes them a profile requirement, and
`draft-stafordtituss-agentic-mandate-evidence-01` states our principle almost verbatim at another
seam ("a lost response is read as a failure"; "never treats missing evidence as success"). What
none of the nineteen do is ship the *bytes* plus a *runnable* decision surface plus a *layer* per
case — the answer to the one question an RP actually has: "may I act on what I just received, or
do I have to say I don't know yet?"

Being later than the principle is an advantage for us: a claim that three unrelated groups have
independently converged is stronger than one we invented alone.

| # | Work | What it does | What it does not do (our gap) |
|---|------|--------------|-------------------------------|
| 1 | [draft-ietf-rats-ear-07](https://datatracker.ietf.org/doc/draft-ietf-rats-ear/07/) (2026-11-27) + [draft-ietf-rats-ar4si-11](https://www.ietf.org/archive/id/draft-ietf-rats-ar4si-11.html) (2026-10-30) | Defines a claims-set whose `ear_status` is one of **five** tiers — `none` 0, `affirming` 2, `warning` 32, `contraindicated` 96, **`incomplete` 127** — and requires `ear_status` to be of no higher trust than the worst claim in the vector. Forbids automated decisions on `*_details` text. AR4SI-11 keeps the same ranges but does not settle what `127` is: §2.3.2 gives `Incomplete` the value **1** and hands `96..127` to contraindication, §2.3.4 lists `127` as the "Generic contraindicated reason", and the §3.2 CDDL still defines `trustworthiness-tier-incomplete-label = JC<"incomplete", 127>`. That contradiction is inside the source document, not our reading of it. | EAR describes *what a result contains*. It never says *when a result must not be emitted at all*. No rule separating "a signed result" from "a protocol error", no byte fixtures, no executable RP function — and no ruling on the `127` overlap. |
| 2 | [draft-sokolov-rats-aep-composition-05](https://www.ietf.org/archive/id/draft-sokolov-rats-aep-composition-05.html) (2026-08-18) | States that "the composition has two outputs that must not be collapsed" (EAR vs application decision) and publishes a V1–V6 vector list requiring each vector to identify **the exact input bytes, the expected layer of rejection, the expected EAR fields and the expected application decision** — "a single boolean 'valid' result is insufficient". | Its axis is AEP/action composition; its V4/V5/V6 are "specified here and are not claims about that run"; the vectors are a table, not shippable bytes. No RP-side decision function. |
| 3 | [draft-elekula-rats-pqc-attestation-00](https://datatracker.ietf.org/doc/html/draft-elekula-rats-pqc-attestation-00) (2026-11; same author as the draft this bundle answers) | Requires ten internal statuses to stay distinct (transport failure, malformed encoding, unsupported algorithm, size-limit rejection, invalid signature, untrusted signer, stale artifact, session-context mismatch, failed appraisal, authorization denial) and says "failure to obtain or validate a required attestation artifact MUST NOT be interpreted as successful attestation". Profiles SHOULD ship negative vectors: malformed encodings, unsupported algorithms, invalid signatures, stale values, cross-session substitution, role confusion, oversized objects, provenance failures. | A normative *demand*, not a delivery. Nothing to run, nothing byte-exact. This bundle is one concrete delivery of that demand at the outcome layer. |
| 4 | [Project Veraison](https://www.veraison-project.org/book/overview.html) — `veraison/ear`, `c-ear`, `rust-ear` | Real open-source Verifier stack producing EAR, with libraries for encoding/decoding/verifying. | Per [draft-ietf-rats-ear-02 §6.1](https://datatracker.ietf.org/doc/html/draft-ietf-rats-ear-02): the Go package is alpha and **"only the JWT serialization is implemented"**; C and Rust are pre-alpha. CBOR-side conformance is thin — which is why our fixtures are CBOR-first. |
| 5 | [draft-messous-eat-ai-00](https://www.ietf.org/archive/id/draft-messous-eat-ai-00.txt) | Puts AI-model attributes into EAT. | Defines the carrying position only. Silent on what to send when you cannot decide. |
| 6 | [draft-ietf-rats-verifiable-proof-of-environment-00](https://datatracker.ietf.org/doc/html/draft-ietf-rats-verifiable-proof-of-environment-00) | Lets the result be EAR, an X.509 extension, or "any other encoding that satisfies the RP's policy", and relies on a CRITICAL extension to force fail-closed. | Documents the fragmentation problem rather than solving it: three encodings, no shared rule for the non-decision case. |
| 7 | [draft-tsyrulnikov-rats-attested-inference-receipt-02](https://www.ietf.org/archive/id/draft-tsyrulnikov-rats-attested-inference-receipt-02.txt) | AIR receipts; carefully separates an "AIR Receipt Validator" from the RATS Verifier role. | Its existence is evidence that role confusion is real. Our discipline at this layer covers roles *and* wire shapes. |
| 8 | ISTO Standards Tracker (DNS Research Foundation) | engage / monitor / track participation ledger. | No evidence grading: it cannot answer "who verified this, and how". |
| 9 | [draft-ietf-rats-msg-wrap-21](https://www.ietf.org/archive/id/draft-ietf-rats-msg-wrap-21.txt) (CMW) | A self-describing wrapper (array and CBOR-tag forms, `collection`, `tunnel`, X.509 extension, media type) so an RP need not parse the underlying attestation technology; "protocol designers can avoid the need to update protocol specifications". | CMW is the *carrier* our two shapes would ride in. It answers typing across protocol boundaries and says nothing about the case where the Verifier has no conceptual message to put in the wrapper — an empty collection, or an absent one, is not distinguished from success. Our fixtures are CMW-shaped for exactly this reason: the rule must survive being wrapped. |
| 10 | [draft-mih-scitt-agent-action-capsule-00](https://www.ietf.org/archive/id/draft-mih-scitt-agent-action-capsule-00.txt) | A capsule per verdict, recorded "for refusals, blocks, errors, and timeouts — not only for executed effects", with a five-state lifecycle (`planned`/`dispatched`/`confirmed`/`failed`/`reverted`) and the rule that `confirmed` without a `response_digest` is a verification failure. | Outside RATS, and it is the strongest *precedent* for our position: "an evidence trail that records only successes is survivorship-biased and cannot prove its gates ever fired". It governs an action log's own states, not the RATS result/error seam; our contribution is that sentence applied to the Verifier→RP payload. |
| 11 | [draft-correctover-ccs-07](https://www.ietf.org/archive/id/draft-correctover-ccs-07.txt) | Fail-closed intake with structured errors (`INTAKE_MALFORMED`, `INTAKE_MISSING_FIELD`, `INTAKE_OVERFLOW`, `INTAKE_TIMEOUT`, `INTAKE_VERSION_UNSUPPORTED`) and per-code retry semantics (`retry_after`); "if intake fails for ANY reason, the system MUST NOT produce a receipt". | Same principle, different seam (tool invocation intake). Notably it *does* publish codes plus retry semantics — evidence that byte-level failure vocabulary is becoming normal, which weakens the "prose is enough" defence. |
| 12 | [draft-dogru-cedulon-core-04](https://www.ietf.org/archive/id/draft-dogru-cedulon-core-04.txt) | "What is rejected is the countersignature, not the receipt: the verdict on the untouched issuer receipt MUST NOT change because an unattributable object was attached." | The boundary case that made us narrow our own extra-field rule: appended-outside-the-signature → discard the object, keep the verdict; inside the signed map → different bytes, reject. See `OBJECTIONS.md` §5. |
| 13 | [draft-stafordtituss-agentic-mandate-evidence-01](https://www.ietf.org/archive/id/draft-stafordtituss-agentic-mandate-evidence-01.txt) (2026-11-23) | Three outcomes `preserved / violated / unresolved`; names the exact failure we are made of — "a gateway refusal is later read as an executed action, or a lost response is read as a failure"; requires "'nothing was executed' and 'the outcome is unknown'" to be "distinguishable from each other and from an executed action"; "it never treats missing evidence as success"; "a refusal by a gateway is therefore recorded as a 'not executed' statement signed by the gateway, never as an absence of records." | **The closest published statement of our principle, in a different working group (agent delegation).** Difference in kind, not wording: it governs call/effect records with an evaluation procedure over them; it ships no byte fixtures and no runnable decision surface; its three outcomes are legal states, whereas our six decisions are the *actions* an RP may take (including retryability). It is the best evidence that the principle is arriving independently — and it makes "prose is enough" harder to defend, not easier. |
| 14 | [AWS Nitro Enclaves attestation document](https://docs.aws.amazon.com/enclaves/latest/user/verify-root.html) + [validation walkthrough](https://aws.amazon.com/blogs/compute/validating-attestation-documents-produced-by-aws-nitro-enclaves/) | Document is CBOR + COSE_Sign1; documented validation is decode → extract → verify chain → verify signature, and the blog separates **syntactic / semantic / cryptographic** validation, noting that a validated CA signature "is just the beginning". | Our **L0–L3 layers are the same idea applied to an outcome object** rather than to an attestation document — that is the useful thing AWS gives us: a hyperscaler stating that shape, meaning and cryptography are three different questions. What AWS does not give: any defined **failure wire shape**. Each consumer writes its own `ok` boolean, which is the collapse this bundle exists to make testable. |
| 15 | [two-key-concept](https://gitlab.com/insomniac-vibelabs-group/two-key-concept) (public governance prototype) | "A missing, malformed, errored, or timed-out ballot does not count as yes"; "an abstention is not a yes"; a judge that cannot be attributed abstains. | Same rule at yet another seam (multi-judge AI approval). Cited as precedent for "abstention ≠ yes", not as a competitor: it has no attestation payload, no fixtures, no decision bytes. |
| 16 | [draft-ietf-rats-multi-verifier-01](https://datatracker.ietf.org/doc/html/draft-ietf-rats-multi-verifier-01) (2026-10-30, WG draft; co-author H. Labiod) | Defines how several Verifiers coordinate — hierarchical (Lead / Component), cascaded and hybrid topologies — for one Attester's full trustworthiness | The abstract is explicit that it is *"neutral with regard to specific wire formats, encoding, transport mechanisms, or processing details"*, and the document contains no occurrence of "disagree", "no result", "absent", "silence", "quorum" or "threshold" | **Complement, not rival**: ours is the bytes-level answer to the question this draft deliberately leaves open. Honest framing: multi-verifier gives the topology, this bundle gives the outcome encoding at one of its nodes. Claiming to supersede it would be wrong |
| 17 | [veraison/ear#71](https://github.com/veraison/ear/issues/71) (opened 2026-11-23, still open on 2026-11-30) — "Support for IETF RATS EAR rev06 and AR4SI rev11" | The reference Go implementation says of itself that it "only supports the outdated rev04 of EAR and rev10 of AR4SI"; a contributor's fork adds rev06/rev11 and asks how to land it. The issue's own change list names the gap this bundle is built around: "New incomplete tier (127), taken from AR4SI-11. (not known by the current rev04 parser)" — i.e. the established tooling's answer to `incomplete` today is *a parse failure*, not a defined outcome. | This is the strongest evidence that the seam is real and presently unanswered **in the tooling people actually ship**: not a disagreement about a rule, but an acknowledged hole in the reference parser, with no wire-level outcome object proposed anywhere in the thread. We differ only in that we already read `-07` and AR4SI-11, and had to make an explicit call on `127` (`EAR-MAPPING.md`). What we do not claim: that this fork is wrong, or that we are ahead of the WG. The WG drafts are the authority; the implementation is simply behind them. |
| 18 | [`veraison/ear` @ `main`](https://github.com/veraison/ear) — source audit, 2026-12-01 | The reference Go implementation. Read, not run: the tier table, the profile constant, and how a verifier-malfunction claim becomes a tier. | Three divergences from what a reader of the drafts would expect, documented below with file and line. This is the implementation most likely to receive an EAR-07 result first, so its readings are the ones worth arguing with — which is why the question was opened as [#73](https://github.com/veraison/ear/issues/73) instead of being asserted here. |
| 19 | [`veraison/python-ear`](https://github.com/veraison/python-ear) — executed, 2026-12-01 | The Python implementation of EAR from the same organisation as #18, different language and different authors' habits. `src/trust_tier.py` turns an integer or a name into a tier, and it knows four tiers, not five. | Run, not read: `tools/xcheck_python_ear.py <checkout>` imports their `to_trust_tier` and prints the table. Seven of the eleven values this repository tests come back as tier `0` / `none` — including `127` (incomplete), `99` (crypto validation failed) and `-1` (verifier malfunction). `none` is a *valid* tier there, so nothing raises: a "not finished" result reaches a Python relying party as "no claim", which is the silent collapse this bundle exists to remove. Their authors may well call that out of scope for a construction library; the effect at the receiving end is what matters, and it is now a transcript instead of an opinion. |

## Precedent outside this problem space (read, not merely cited)

Three of the four additions above are not RATS work, and that is the point: the norm "record the
non-decisions, not just the successes" is independently arriving in SCITT action capsules, in
tool-intake error vocabularies, and in receipt/countersignature handling. None of them ships
byte fixtures for the Verifier→RP outcome seam, which is the narrow strip this bundle occupies.


## What this bundle claims

1. **Shape-level disjointness, as a rule.** Two wire shapes and only two: a signed result with
   status 1/2/3, or a §14.1 protocol error that asserts no appraisal. Anything else is malformed,
   not "a weaker result".
2. **The bytes.** Three CBOR fixtures (381 / 347 / 37 bytes) plus seventeen adversarial objects,
   each with the decision it must produce — and a **rule matrix** showing that each of the 13
   implemented rules is exercised by at least one object, with the two whose removal would admit
   something named explicitly.
3. **A runnable surface.** `tools/rp_decide.py` returns six decisions; the deliberately broken
   control returns ADMIT for all nine, which is how we know the negative control really fails.
4. **An explicit bridge to EAR.** `tools/ear_map.py` maps an EAR claims-set onto the same
   decisions — including the AR4SI *ranges* (2–31 affirming, 32–95 warning, 96–126
   contraindicated) and the EAR `incomplete` tier (127) — so an EAR implementer can test
   their output against this surface without adopting it.
5. **A way for an outsider to disagree in writing.** `CONFORMANCE.md` defines a seven-case
   submission and `tools/verify_submission.py` accepts or rejects it mechanically; the
   deliberately wrong control submission is rejected with the mismatch printed. We have no
   third-party submission yet, and the repository says so rather than implying one.
6. **The layer, not just the verdict** (`LAYERS.md`), which item ③ asks every vector to state —
   and **two independently written surfaces** plus a 3000-mutant campaign that found seven
   defects in our own artefacts (`FINDINGS.md`). A single implementation agreeing with itself
   was never the evidence.
7. **A machine-readable index** (`cases/REGISTRY.json`): path, bytes, sha256, decision, layer and
   one line of why for all 21 objects, regenerated and re-verified on every run so it cannot
   drift from the files it describes — plus **encoding parity**: the JSON reading view and the CBOR
   wire form must decide identically (`tools/encoding_parity.py`).

## What this bundle does not claim

- It does not replace EAR and proposes no new result format. If your deployment emits EAR,
  keep emitting EAR; run `ear_map.py` to see what this surface would do with it.
- It does not implement a Verifier, sign anything, or include a TPM experiment. Evidence
  tier and its limits are in `TIERS.md`.
- No human outsider has re-run this bundle yet. Machine-independent runs are logged as such,
  never as third-party verification.

## One more thing the multi-verifier draft forced me to say out loud

A Lead Verifier under §5.1.1 must combine Component Verifier outcomes, and EAR already says such a combination takes the tier of *lowest* trust. That is a combination rule over *tiers*, not over *bytes received* — a component that timed out contributes no tier at all. That hole is the one this bundle fills: a no-verdict is a stated outcome, never an inferred one.

## What the reference implementation actually does at this boundary

Read from `veraison/ear` @ `main` on 2026-12-01 (source download, no Go toolchain here, so these are
code readings rather than executions — the distinction matters and is not glossed). Three findings,
all actionable by their authors and none of them an accusation:

**1. Only five integers are tiers at all.** `trusttier.go:59-72` maps `0`, `2`, `32`, `96`, `127`, and
`TrustTierFromInt` returns `not a valid TrustTier value: %d` for anything else. AR4SI-11 defines
*intervals* (2..31 affirming, 32..95 warning, 96..127 contraindicated), and §2.3.4 gives interior
values meaning — `99: Cryptographic validation of the Evidence has failed`, for instance. To this
parser an EAR carrying `99`, `126` or `97` is a parse error. Our 18 range-edge vectors specify what an RP should do with exactly those values — `99` now has its
own vector (`REFUSE_DECIDED`), so the disagreement is executable rather than textual: the same number
decides "refuse" here and "cannot parse" there.

**2. `127` is accepted, and the profile name still says rev04.** `trusttier.go:38` defines
`TrustTierIncomplete = TrustTier{127}`, while `attestation_result.go:24` still advertises
`EatProfile = "tag:ietf.org,2026:rats/ear#04"`. So a rev04-named result may carry the AR4SI-11
incomplete tier, and nothing in the profile check distinguishes the two revisions. #71 said the
current rev04 parser does not know `127`; on `main` it now does, which narrows the open question to
the one that cannot be answered by code: what `127` *means* when AR4SI hands the same value to
contraindication.

**3. A verifier malfunction becomes "incomplete".** `trustclaim.go:38` defines
`VerifierMalfunctionClaim = TrustClaim(-1)`; `TrustClaim.Tier()` (`trustclaim.go:439-449`) returns
`TrustTierIncomplete` for it, and `IsIncomplete()` says "incomplete = [-1] U [1]"
(`trustclaim.go:480-481`). Our surface deliberately does the opposite, and it is the one change that
came out of testing rather than reading: `ear_status = -1` means *the verifier itself broke*, so it
decides `NO_VERDICT_FATAL` (do not retry, do not admit), while `1` and `127` mean *not finished yet*
and decide `NO_VERDICT_RETRY_LATER` (`tests/ear_boundary.json`, vector `-1`). Folding them together
reproduces the collapse this bundle exists to remove: "the verifier is broken" read as "try again
later". Whether the reference implementation should keep that fold is its authors' call; that it
exists is documented here so nobody discovers it as a surprise during interop.


### §18b — all four implementations of the same document (2026-12-01)

The organisation maintains four: `ear` (Go), `rust-ear`, `python-ear`, `c-ear`. One was executed here
(Python), three were read at source level because this machine has no Rust or C toolchain (and the
download of the two checkouts needed a confirmation that was not given, so no local copy was made;
the sources below were read through the GitHub contents API).

| | tiers known | `127` | `99` / `1` / `31` | absence of the claim | `-1` |
|---|---|---|---|---|---|
| `ear` (Go) | 5 — adds `Incomplete{127}` | maps to Incomplete | hard error `not a valid TrustTier value: %d` | separate `Optional`-style handling at the claim level | folded into `IsIncomplete()` (`# incomplete = [-1] U [1]`) |
| `rust-ear` | 4 | error `Unexpected TrustTier value: 127` | same error | `Option<TrustTier>`, i.e. absence is its own state, distinct from `None` | error |
| `python-ear` | 4 | **silent `none`** | **silent `none`** | no state for it; `none` does double duty | **silent `none`** |
| `c-ear` | 4, by name only | unknown name → error | unknown name → error (no integer path at all) | no state for it | error |

Three of the four refuse `127`; one accepts it and gives it the meaning the Go package chose; one of the
four — the Python one — refuses nothing and absorbs everything into `none`.

Two things follow that no single implementation shows:

1. **The document has one value that four code bases read in four different ways** (map it, error, silent
   `none`, error). That is the strongest argument available that the value's meaning is genuinely open, and
   it is stronger than any of us saying so.
2. **`rust-ear`'s `Option<TrustTier>` is the only construct in the four that can say "there is no claim"
   without borrowing the `none` tier** — which is exactly the distinction this bundle's three shapes keep
   apart. It is a partial ally, and worth naming as one rather than as a competitor.


### §20 — how many implementations exist at all (2026-12-01)

A survey is only "complete" if it can say what it looked at. So: a GitHub repository search for `ar4si`
returns **two** repositories — `veraison/ear` and the working group's own draft repository
`ietf-rats-wg/draft-ietf-rats-ar4si`. A search for `"attestation results" trust tier incomplete` returns
**zero**. The four `veraison` language ports are the whole population of public code that reads this
document's tiers, and this bundle has now compared all four.

That is a claim with a date and a method attached, which is the only kind this repository makes: it will
be false the day someone publishes a fifth implementation, and the way to check is one search, not a
citation to us.

### §21 — does anyone lint this CDDL? Two general tools, zero validators for the result surface (2026-12-01)

The author found four type violations in our fixtures that eighteen checks had passed. The obvious
question is whether the gap is ours alone. Counting what exists, rather than asking around:

| search | result |
|---|---|
| repos matching `ar4si` | **2** — `veraison/ear`, `ietf-rats-wg/draft-ietf-rats-ar4si` |
| repos matching `attestation result fixtures` | **1**, and it is a football-courier-race repo (stars 0) — **0 relevant** |
| repos matching `rats conformance` | **0** |
| repos matching `cddl lint` | **2** — general CDDL tooling (`Sakura-Industries-LLC/CBORK`, a "CDDL tooling for linting, compiling, rendering") |
| GitHub code search `"result-submodule" language:Python` | **0** |

Two conclusions, and the second one is the uncomfortable one.

1. Nobody ships a validator for the *result* submodule of this document. The only Python on GitHub
   containing `result-submodule` is what we wrote today. The gap is not ours; it is structural — the
   profile is new, the fixtures are newer, and the checks were built around the shape, not the types.

2. General CDDL tooling **already exists**, and a reader with `CBORK` could have linted this surface on
   the first day. We did not; we hand-wrote `tools/cddl_lint.py` from Appendix B. So the honest
   statement is not "no one could" — it is **"no one had, and the capability was sitting there"**. The
   check we shipped is a first instance, not a new capability, and this paragraph is why the README
   does not call it one.

Also worth stating, because it is the same lesson twice: the *author* did by hand what a tool could do
in a second, and he did it because he read the bytes. A general linter would have caught it in CI and
never told us that a human had looked. The value of his letter is not the four findings; it is that
someone outside the bundle read the bundle.




## 22. Adjacent prior art found by reading the SCITT list, 2026-12-01

draft-laurie-scitt-tmif-profile-00 arrived on the SCITT list this morning (Laurent Lemonnier,
06:59 +0800; list traffic, not addressed to us — recorded, not answered). It matters because it
publishes, as a *registration schema*, the idea this bundle has been arguing as a test: that a claim
vouched for by one party is only self-asserted, and that corroboration must come from an
independent party with a mechanically comparable result.

Links: https://datatracker.ietf.org/doc/draft-laurie-scitt-tmif-profile/ ·
https://www.ietf.org/archive/id/draft-laurie-scitt-tmif-profile-00.txt

What it already says, in its own words — §3.3: downstream consumers "can require k independent
scitt-independent-rebuild Transparent Statements with match-confirmed == true before promoting a
component's claim from *self-asserted* to *mechanically verified*", and match-confirmed == false
is "structured, logged cryptographic evidence" of a discrepancy. §6 is an informative bridge into
RATS, mapping SCITT properties into a five-dimension transparency-vector-map inside a CoRIM
conditional endorsement.

Difference in kind, stated plainly so no one has to be defensive about it:

| | that draft | this bundle |
|---|---|---|
| unit | a signed statement registered on an append-only log | a byte-level fixture set for one result submodule |
| corroboration | k independent rebuild/replay statements, log-anchored | a second implementation written from the prose, sharing no code |
| result | match-confirmed true/false | six RP decisions over CBOR, plus a lint against the published CDDL |
| what it does not do | ship runnable fixtures or a decision surface for a verifier outcome | anchor anything to a transparency log |

So: the *principle* of independent corroboration is now published, in a bigger working group, with a
schema. Our contribution is the smallest instance of it — fixtures small enough that a stranger can
re-run them in a minute — and the claim in §21 stays as it is: not first, and not a new capability.
Anyone who reads only §21 and concludes we invented "corroborate independently" should read this
section next.

One open thread worth noting for the ledger, not for action: their §6 consumes RATS endorsements;
nothing in it consumes a verifier *outcome*, which is precisely the surface this bundle lives on.
That is a gap, not a claim of priority.


---

## Adjacent surfaces this table did not cover (added 2026-12-04)

The items above all sit on the RATS/SCITT seam: attestation results, evidence composition, mandate
evidence. Seven adjacent surfaces ask the same question in a different vocabulary - binding, roles,
statutory logging, artifact provenance. Links were fetched anonymously on 2026-12-04; quotes below are the
pages' own words, taken from the retrieved HTML, not paraphrased.

Reading them changes what can honestly be claimed: on each of these seven **we are behind**. That is
written here so that a reader who only skims the nineteen rows above does not take "nineteen" for "all".

| # | Work | What it does | Where we are behind | Page's words (verbatim) |
|---|------|--------------|----------------------|-------------------------|
| 20 | C2PA 2.2 (content credentials) | Cryptographic binding of a manifest to the asset bytes, checked by any validator | Our bundle ships a digest *beside* the zip. A third party verifies the summary we handed over, not the bytes they hold. | "Hard binding One or more cryptographic hashes that uniquely identifies either the entire asset or a portion thereof." |
| 21 | W3C Verifiable Credentials 2.0 | A three-party ecosystem - issuer, holder, verifier - as a Recommendation | Our verdict records have exactly one reader: the checker we ship. A stranger must install our environment before they can read one. | "This specification describes the extensible data model for verifiable credentials , how they can be secured from tampering, and a three-party ecosystem for the exchange of these credentials that is composed of issuers , holders , and verifiers ." |
| 22 | Regulation (EU) 2024/1689, Article 12 | Automatic recording of events over the *lifetime* of a high-risk system, as a legal obligation | We judge one delivered record set. There is no lifetime, no stream, and no obligation behind our record. | "High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system." |
| 23 | SLSA v1.0 provenance | Provenance a consumer can use to verify the artifact was built as expected | Our provenance is `unsigned, single operator`: a machine and a command, not a person and not a level. | "For higher SLSA levels and more resilient integrity guarantees, provenance requirements are stricter and need a deeper, more technical understanding of the predicate." |
| 24 | IBM AssetOpsBench #734 | This is an issue *we* opened, not someone else's capability. Listed only because it shows the seam is unoccupied - not that we lead. | If it stays an open issue with no second voice, it is a proposal, not a contribution. | "Each recommendation carries an evidence record: the data it read, the checks it ran, and a verdict whose scope names exactly what was checked." |

Note on #22: the EUR-Lex page for this Regulation answered this machine with HTTP 202 and an empty body,
so the quote is taken from `artificialintelligenceact.eu/article/12/` (HTTP 200, readable text). The
official EUR-Lex page was not readable from here at check time; that is stated rather than glossed over.

### What this changes for our claim

- Three things stay: a verdict whose `scope` names exactly what was checked; a three-valued outcome in
  which missing evidence is `cannot-determine`, never `pass`; a correction recorded as a new record
  rather than an edit.
- Four things are withdrawn or pre-empted: byte-level binding (C2PA), a third-party verifier ecosystem
  (VC 2.0), lifetime recording under an obligation (EU AI Act), and signed provenance (SLSA). We have
  fields, names and a command - not a signature, not a level, not a lifetime.
- Nothing here makes "we are first" true. The earlier statement in this file still holds: we are late to
  the principle, and our contribution is the smallest runnable instance of it.
| 25 | IETF RFC 9943 (SCITT architecture) | A universal architecture for single-issuer signed statement transparency, with extensibility across transparency services and alignment to auditing procedures | We have no transparency service and no registry: our records live in a folder next to the bundle. Nothing we ship interoperates with another issuer's transparency service. | "Traceability in supply chains is a growing security concern. While Verifiable Data Structures (VDSs) have addressed specific issues, such as equivocation over digital certificates, they lack a universal architecture for all supply chains. This document defines such an architecture for single-issuer signed statement transparency." |
| 26 | Sigstore Rekor | An append-only ledger with consistency auditing, so that entries are never mutated or removed once logged | Our set has no log, no inclusion proof, no monitor. A reader cannot prove that the record they hold is the record we published and that no earlier one vanished. | "Auditors can monitor the log for consistency, meaning that the log remains append-only and entries are never mutated or removed." |
| 27 | in-toto | End-to-end integrity of a software product from initiation to end-user installation, verified by the consumer | We cover one delivered record set. There is no chain of steps across a lifecycle, and no consumer-side verification of how our bundle came to exist. | "in-toto is designed to ensure the integrity of a software product from initiation to end-user installation." |

Note on #25: the SCITT draft was published as **RFC 9943** (Standards Track); the quote is from the
RFC abstract at `datatracker.ietf.org/doc/rfc9943/` (HTTP 200). Note on #26: quotes are from
`docs.sigstore.dev/logging/overview/` (HTTP 200), the public instance's own documentation.

### Update to what this changes for our claim (added 2026-12-04)

- The three survivals above still stand; nothing in #25-#27 touches them.
- Three more things are withdrawn: a transparency service (SCITT), an auditable append-only log
  (Rekor), and lifecycle chain verification (in-toto). These are not gaps of naming - they are missing
  capabilities, and the honest reading is that we sit one level below all three.
- What remains ours is narrower than it was yesterday: a verdict whose scope names what was checked,
  `cannot-determine` instead of `pass`, and corrections appended rather than edited. Those three hold
  locally; none of them is verifiable by a stranger without our code.
