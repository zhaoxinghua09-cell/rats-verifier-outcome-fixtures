# Review tiers for this bundle (no claim inflation)

| Tier | Applies to | Receipt |
|---|---|---|
| **Self / same-operator dry run** | red-team suite, fixture generation, board build | `out/redteam_20261130.json` (operator = author) |
| **Machine-independent** | anonymous enumeration of public repos; re-running checks after a clean clone from a second machine | `out/s7_anonymous_20261130.json`, `out/s7_hf_mirror_20261130.json` |
| **External AI (independent compute, not a person)** | blind decision test on five objects (answers withheld) → 5/5 agreement; adversarial review → 5 defects, 3 adopted | SiliconFlow DeepSeek-V3, receipt sha256 `a459d322…`, model `deepseek-ai/DeepSeek-V3` |
| **Human outsider** | *not obtained for this bundle* | — |

Notes that must travel with any citation of this bundle:

- A machine-independent run is **not** a human outsider. A second machine with no credentials establishes "no hidden local state", not "an unrelated party".
- The external AI is an independent compute provider, not a party with no relationship to the author.
- The uc30 vector pack *does* have a human-outsider run (Titan Capital Forensics, 2026-11-30, 12/12, manifest 48/48). That receipt covers the vector pack, **not** these RATS fixtures.
