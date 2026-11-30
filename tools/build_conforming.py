"""Build the CDDL-conforming twins in cases/conforming/, and demonstrate the status-3 gap.

The three headline fixtures (case-A1/A2/B1) were sent to the draft's author on 2026-12-01
before anyone linted them against Appendix B. Read literally, they fail on four points:
integer trustworthiness, a null authorization digest, epoch-status 0, and null instead of
an omitted transaction-id. Their bytes are not rewritten here — the author holds the exact
bytes that were sent, and silently replacing them would make his copy disagree with ours.

So the twins live beside them. Same story, published types:

  A1c  status 2, trustworthiness in text, 32-octet digests, epoch-status 3  -> REFUSE_DECIDED
  B1c  protocol error 1, transaction-id omitted (not null)                 -> NO_VERDICT_FATAL
  A2   status 3 ... two encodings, both rejected by tooling, which is the point (see below)

The status-3 gap: label 7 (authorization-digest) is mandatory digest32, and status 3 means
the Verifier could not establish authorization. A 32-octet digest asserting an
authorization that was not established is a false claim; omitting it violates the CDDL.
There is no conforming encoding of "not assessed" in -00. This is not our fixture's defect;
it is a defect the fixture made visible, and the tool prints the proof instead of asking
the reader to take it on trust.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cbor2, cddl_lint, rp_decide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cases", "conforming")

TXN = bytes(range(1, 33))                     # 32 octets: inside 16..32 and deterministic
DIG = lambda b: bytes([b]) * 32               # noqa: E731 - 32 octets, recognisable per label
TARGET = {1: "ai://model/example-7b", 2: "runtime://gpu-pool-a", 3: "domain://prod-inference"}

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


def write(name, obj):
    p = os.path.join(OUT, name + ".cbor")
    data = cbor2.dumps(obj, canonical=True)
    open(p, "wb").write(data)  # NOSONAR - path built from ROOT and a fixed name, offline
    view = {str(k): (v.hex() if isinstance(v, bytes) else v) for k, v in obj.items()}
    open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8",
         # NOSONAR - destination is OUT plus a fixed name, offline
         ).write(json.dumps(view, ensure_ascii=False, indent=1) + "\n")
    return p, data


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for name, obj, expected in (("A1c", A1C, "REFUSE_DECIDED"), ("B1c", B1C, "NO_VERDICT_FATAL")):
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
