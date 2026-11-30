# Where this sits against the best existing work (2026-11-30)

Compared on one question only: *when the Verifier does not affirm, what reaches the Relying Party, and can an outsider test it?*

| # | Baseline | What it does well | What it leaves open for this question | Read |
|---|---|---|---|---|
| 1 | **EAR / AR4SI** (`draft-ietf-rats-ear-02`/`-04`, Project Veraison) | Has a real status vocabulary inside the signed result: `affirming` (2), `warning` (32), `contraindicated` (96), `none` (0); trustworthiness vector makes `asserted` vs `measured` explicit | EAR lives entirely *inside* a result. It says nothing about the boundary between "a signed result exists" and "a protocol failure produced none", and nothing about what the RP must retain to defend a decision later | 2026-11-30 |
| 2 | **AEP × RATS composition** (`draft-sokolov-rats-aep-composition-05`, Zenodo artifacts) | Best-in-class reproducibility: driver script, decoded EARs, submitted tokens, independent re-verifier, three platform outcomes demonstrated on swtpm | Fixtures are about platform outcomes (attested / contested / expired), not about the two *failure wire shapes*; no RP decision function, so "what must an RP do" stays prose | 2026-11-30 |
| 3 | **AI-agent EAT profile** (`draft-messous-eat-ai-00`) | Defines AI-artifact EAT claims (model parameters, training-data provenance, inference policy) | Claims only; no error-shape analysis, no fixtures | 2026-11-30 |
| 4 | **ISTO Standards Tracker** (DNS Research Foundation) | Automated topic scanning across ITU-T/IETF with `engage` / `monitor` / `track` risk scoring | No evidence tier: a proposal and a reproducible artifact score the same; no byte-level conformance test requirement | 2026-11-30 |
| 5 | **This bundle** | Disjointness stated as a testable rule; byte-accurate CBOR fixtures paired 1:1 with JSON views and SHA-256; executable RP decision surface with six distinct outcomes; nine adversarial paths, one of which is a deliberately naive control that really fails | Scope is deliberately one sentence of text plus fixtures — it does not implement a Verifier, and it carries no human-outsider receipt | — |

## What is actually better here, in measurable terms

1. **Failure cases get byte-level fixtures.** Baseline 1 and 2 publish *outcome* values; neither publishes a fixture whose whole purpose is a non-affirming or protocol-failure message. Here each failure shape is encoded twice (CBOR + JSON view) with the CBOR digest pinned, so two implementations can compare bytes, not prose.
2. **The RP decision is executable, not implied.** Six outcomes, mutually exclusive, with a reference function and a naive control that returns `ADMIT` for all nine attacks — the collapse this note warns about is demonstrated, not asserted.
3. **Claim tiers are separate.** `TIERS.md` records machine-independent review, external-AI blind test and the absence of a human-outsider receipt for this bundle. Baseline 2's artifacts carry a real independent re-verification; this bundle does not claim one.
4. **The textual ask is one sentence.** EAR already supports the vocabulary; what is missing is the mutual-exclusivity constraint between result and error, and the rejection of anything fitting neither.

## What is not better, and is not claimed

- No implementation of a Verifier, no cryptographic signatures, no TPM experiment: baseline 2 does that and this bundle does not.
- No new status vocabulary: EAR's is used as the reference mapping rather than replaced.
- No human outsider: a fixture bundle cannot manufacture one.
