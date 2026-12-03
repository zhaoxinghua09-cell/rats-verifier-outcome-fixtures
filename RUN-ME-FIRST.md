# Run me first

Three commands. Nothing here touches the network, and nothing needs anything beyond Python 3.10+
and one wheel.

```bash
python -m pip install --only-binary :all: "cbor2==6.3.0"   # the only dependency
python tools/run_checks.py                                  # the whole suite
python tools/encoding_parity.py                              # the JSON view vs the CBOR bytes
```

Expected output of `python tools/run_checks.py`, last lines:

```
registry OK (21 objects, 16 malformed, 0 admit)
rule matrix OK (14 rules all exercised, 2 of them load-bearing against admission)
paired tests OK (7 pairs, CBOR == JSON view == stated decision)
conformance table OK (21 objects listed, table == registry)
cddl lint OK (2 conforming twins pass, 2 status-3 encodings rejected by the CDDL itself, 3 legacy fixtures flagged)

ALL CHECKS PASS
```

One of those checks is newer than the rest and exists because of a specific letter: the
draft's author read three of our fixtures against Appendix B and found four type violations
that all our other checks had passed. `CDDL-CONFORMANCE.md` is the response; `tools/cddl_lint.py`
is the check.

## What is in here, and what each file answers

| file | the question it answers |
|---|---|
| `cases/case-A1.cbor` | what does a *decided refusal* look like on the wire? (381 bytes, status 2) |
| `cases/case-A2.cbor` | what does *no verdict* look like? (347 bytes, status 3) |
| `cases/case-B1.cbor` | what does a *protocol error that asserts nothing* look like? (37 bytes, code 1) |
| `cases/conforming/` | the same three stories with Appendix-B types, plus the two encodings of status 3 that the CDDL itself rejects |
| `cases/*.json` | the same objects, readable without a CBOR tool; conventions are documented and tested |
| `tests/paired.json` | the same object in both forms with the decision it must produce — seven pairs |
| `STRUCTURES-json-cbor.md` | field by field: which label, which type, which is required, and why |
| `NOTE-verifier-behaviour.md` | the behaviour, in prose, one page |
| `EAR-MAPPING.md` | if you emit EAR, what this surface does with it (including the `127` question) |
| `CONFORMANCE.md` | how to disagree in writing: a seven-case submission and a mechanical checker |
| `THREAT-MODEL.md` | what this code is, what it is not, and which static-analysis findings were accepted and why |
| `cases/REGISTRY.json` | 21 objects with size, SHA-256, expected decision, layer and one line of why |

## Check a fixture yourself, without trusting our registry

```bash
python tools/rp_decide.py cases/case-A1.cbor     # prints the decision and the reason
sha256sum cases/case-A1.cbor                     # compare with cases/MANIFEST.sha256
```

If you get a different decision, that is the interesting case: open an issue with the object, the
decision you expected, and the rule you think applies. `CONFORMANCE.md` describes the format we
will accept, and `tools/verify_submission.py` will tell you whether your submission is
well-formed before you send it.
