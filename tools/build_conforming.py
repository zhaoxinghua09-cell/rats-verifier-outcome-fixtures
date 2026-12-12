"""Build the CDDL-conforming twins in cases/conforming/.

The three headline fixtures (case-A1/A2/B1) were sent to the draft's author on 2026-12-01
before anyone linted them against Appendix B. Read literally, they fail on four points:
integer trustworthiness, a null authorization digest, epoch-status 0, and null instead of
an omitted transaction-id. Their bytes are not rewritten here — the author holds the exact
bytes that were sent, and silently replacing them would make his copy disagree with ours.

So the twins live beside them. Same story, published types:

  A1c  status 2, trustworthiness in text, 32-octet digests, epoch-status 3  -> REFUSE_DECIDED
  A2c  status 3, label 7 carrying the 32-octet AAS digest                  -> NO_VERDICT_RETRY_LATER
  B1c  protocol error 1, transaction-id omitted (not null)                 -> NO_VERDICT_FATAL

A2_omit_7 and A2_null_7 are kept and both rejected: omit violates the mandate, null
violates digest32. Those two residual facts are unaffected by the retraction below.

Retraction (2026-12-02, in the author's words): section 9.5 defines the authorization
digest as SHA-256 over the exact COSE_Sign1 AAS bytes, and section 9.1 carries that AAS in
the request, so the digest is computable whether or not validation completed. It identifies
the object; it does not attest that validation succeeded. Therefore status 3 + a correct
digest IS a conforming encoding, the "impossibility" claimed in v7.5.x was our own RP rule
(`rp_decide.py`), not the CDDL, and the proposed `? 7` repair is withdrawn.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cbor2, cddl_lint, rp_decide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cases", "conforming")

TXN = bytes(range(1, 33))                     # 32 octets: inside 16..32 and deterministic
DIG = lambda b: bytes([b]) * 32               # noqa: E731 - 32 octets, recognisable per label
# Appendix B admission-target: 1: digest32, ?2: digest32, 3: digest32, 4..6: tstr,
# 7: uint, 8..9: tstr. The earlier three text URIs violated the CDDL and the outer-only
# lint passed them (audit 2026-12-13, F-02); the identifiers are text, the digests are 32 octets.
TARGET = {
    1: DIG(0xA1),                 # model-digest
    2: DIG(0xA2),                 # package-digest (optional in the CDDL)
    3: DIG(0xA3),                 # runtime-digest
    4: "runtime-instance-1",      # runtime-instance
    5: "event-0001",              # event-id
    6: "epoch-7",                 # epoch-id
    7: 7,                         # epoch-counter (uint)
    8: "prod-inference",          # execution-domain
    9: "ai-model-admission/rp-1",  # audience
}

A1C = {
    1: 2,
    2: {1: "measured", 2: "measured", 3: "asserted", 4: "unmeasured", 5: "asserted"},
    3: "ai-model-admission/example-policy-1",
    4: TXN,
    5: DIG(0x11),
    6: DIG(0x22),
    7: DIG(0x33),
    8: TARGET,
    9: 3,
    10: [11, 15],
    11: 1764547200,
}

B1C = {
    1: 1,
    2: 1,                                     # malformed-message
    4: "malformed CBOR at byte 12",
    5: False,
}

A2_OMIT = {
    1: 3,
    2: {1: "asserted", 2: "asserted", 3: "unmeasured", 4: "unmeasured", 5: "unmeasured"},
    3: "ai-model-admission/example-policy-1",
    4: TXN,
    5: DIG(0x11), 6: DIG(0x22),
    8: TARGET, 9: 1, 10: [19], 11: 1764547200,
}

A2_NULL = dict(A2_OMIT)
A2_NULL[7] = None

A2C = dict(A2_OMIT)
A2C[7] = DIG(0x77)          # identifies the AAS that was sent; asserts no validation


def _view(v):
    """JSON reading view: bytes become hex, maps keep their labels as strings."""
    if isinstance(v, (bytes, bytearray)):
        return v.hex()
    if isinstance(v, dict):
        return {str(k): _view(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_view(x) for x in v]
    return v


def write(name, obj):
    p = os.path.join(OUT, name + ".cbor")
    data = cbor2.dumps(obj, canonical=True)
    try:
        if open(p, "rb").read() == data:
            pass
        else:
            open(p, "wb").write(data)  # NOSONAR - path built from ROOT and a fixed name, offline
    except OSError:
        open(p, "wb").write(data)  # NOSONAR
    view = {str(k): _view(v) for k, v in obj.items()}
    jp = os.path.join(OUT, name + ".json")
    jt = json.dumps(view, ensure_ascii=False, indent=1) + "\n"
    try:
        same = open(jp, encoding="utf-8").read() == jt
    except OSError:
        same = False
    if not same:
        open(jp, "w", encoding="utf-8", newline="\n").write(jt)  # NOSONAR
    return p, data


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for name, obj, expected in (("A1c", A1C, "REFUSE_DECIDED"),
                                ("A2c", A2C, "NO_VERDICT_RETRY_LATER"),
                                ("B1c", B1C, "NO_VERDICT_FATAL")):
        p, data = write(name, obj)
        ok, bad = cddl_lint.lint(obj)
        d, why = rp_decide.decide(obj)
        if not ok or d != expected:
            print(f"FAIL {name}: cddl={ok} {bad} decision={d} expected={expected}")
            return 1
        rows.append((name, d, hashlib.sha256(data).hexdigest()[:16], len(data)))
    for name, obj in (("A2-omit-7", A2_OMIT), ("A2-null-7", A2_NULL)):
        p, data = write(name.replace("-", "_"), obj)
        ok, bad = cddl_lint.lint(obj)
        rows.append((name, "CDDL-rejected: " + (bad[0].split("—")[0].strip() if bad else "?"), "", 0))
        if ok:
            print(f"FAIL {name}: expected a CDDL rejection and got a pass")
            return 1
    print("conforming twins built")
    for r in rows:
        print("  ", r[0], "|", r[1], "|", r[2], "|", r[3], "B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
