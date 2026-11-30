# The four objections, answered before they are raised

Red-team pass on the note and the fixtures: every objection we could construct, with the answer
we are prepared to defend. If an answer below is weak, that is where the next revision goes.

## 1. "EAR already has `incomplete`. You are re-inventing it."

Half right, and it is the strongest objection. EAR (`draft-ietf-rats-ear-06`) has five tiers,
`incomplete` = 127, a worst-claim rule, and an explicit ban on deciding from `*_details` text. We
do not restate any of that.

The gap is one layer down. EAR answers *"what does the claims-set say?"* It does not answer
*"was there a claims-set at all?"* A conforming EAR with `ear_status: incomplete` is still a
**signed result** — and a signed result that asserts nothing travels the same path, and lands in
the same log line, as a signed result that affirms. The distinction this note argues for is
between *bytes that carry a decision* and *bytes that carry none*, independent of the vocabulary
inside them. An implementation may satisfy EAR completely and still answer a timeout with
"no objection", which is the failure we are trying to make untestable.

Testable difference: our `_rt10` (affirming but missing `evidence-digest`) is a well-formed enough
EAR-shaped map that an EAR-only reader would score, and it must be rejected. `tests/ear/` and
`tools/ear_map.py` exist so that nothing here has to be asserted twice.

## 2. "A protocol error is a transport concern; §11.6 already says HTTP status carries no appraisal meaning."

Agreed — and that is why the argument does not depend on HTTP. The claim is about the **payload**:
when there is no appraisal to report, the payload must say so in a shape that cannot be mistaken
for an appraisal. HTTP 500 with a signed result is the same defect as HTTP 200 with an unsigned
error map; both exist in the wild. §11.6 governs the status line, §14.1 governs the error map;
neither currently states that the two payload shapes are mutually exclusive.

## 3. "This is scope creep on a draft about AI model admission."

The note proposes **one sentence**, not a section, and it changes no protocol, no field, no status
meaning. It is placed in this draft because this draft is where two failure shapes already coexist
(§9.3 result, §14.1 error) and where RPs are told to fail closed; that is exactly the seam where
the rule has to be explicit. The same sentence is reusable by `pqc-attestation` and by any profile
that inherits §14.1.

## 4. "Prose is enough. Everyone knows what a failure means."

Prose is what produced the survivorship bias in the first place: an evidence trail that records
only successes cannot show that its gates ever fired
(`draft-mih-scitt-agent-action-capsule-00`). Three things change once the rule is byte-level:

- it can be **tested** by a third party without reading our intent — see `CONFORMANCE.md`;
- a deliberately wrong implementation can be shown to **fail** the same tests, so "we handle
  failures" stops being an assertion (our negative control admits all nine attacks);
- disagreement becomes **localised**: a reviewer can point at one fixture and say "this object
  should have been rejected", instead of arguing about a paragraph.

## 5. (Raised in our own review) "Your extra-field rule conflicts with COSE countersignature practice."

Valid, and we narrowed the rule because of it. For data appended **outside** the signature, discard
the appended object and keep the verdict — the position in `draft-dogru-cedulon-core-04`. For a
field **inside** the signed map, reject the object: adding a field to a signed map produces
different bytes, so "extra field" and "a different object than the one signed" are the same thing.
`_rt12` tests only the second case, and the note states the distinction.

## 6. "Who verified this? Your repository has no outsider receipt."

Correct, and it is stated rather than papered over. Tiers are in `TIERS.md`; machine-independent
runs are labelled as such and never counted as third-party. `CONFORMANCE.md` exists so that an
outsider run produces a machine-checkable artefact instead of a paragraph of thanks.
