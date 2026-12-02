"""Second, independent decision surface — written from the rule, not from rp_decide.py.

The point of having two is not redundancy: it is that a fixture must be decidable by
anyone who reads the rule, so "our implementation says so" is never the evidence.
This one is table-driven: a field spec per shape, a cross-field predicate list, a
precedence table. It shares no code, no helper and no label constant with rp_decide.py;
`tools/differential.py` runs both and reports any disagreement.

Decisions: ADMIT / REFUSE_DECIDED / NO_VERDICT_RETRY_LATER / NO_VERDICT_RETRYABLE /
NO_VERDICT_FATAL / MALFORMED.
"""
import json, sys

RESULT_FIELDS = {
    "status": ("int", True),
    "trustworthiness": ("map", True),
    "policy-id": ("str", True),
    "transaction-id": ("id", True),
    "appraisal-request-digest": ("hex", True),
    "evidence-digest": ("hex", True),
    "authorization-digest": ("hex-or-null", False),
    "admission-target": ("map", True),
    "epoch-status": ("int", True),
    "reason-codes": ("int-array", True),
    "verifier-evidence-time": ("int", True),
}
ERROR_FIELDS = {
    "version": ("int", False),
    "error-code": ("int", True),
    "transaction-id": ("id-or-null", False),
    "message": ("str", False),
    "retryable": ("bool", True),
}
R_LABEL = dict(enumerate(["status", "trustworthiness", "policy-id", "transaction-id",
                          "appraisal-request-digest", "evidence-digest", "authorization-digest",
                          "admission-target", "epoch-status", "reason-codes",
                          "verifier-evidence-time"], start=1))
E_LABEL = {1: "version", 2: "error-code", 3: "transaction-id", 4: "message", 5: "retryable"}
# labels 5..11 exist only in the result shape; label 5 in the error shape is a bool
RESULT_ONLY = {6, 7, 8, 9, 10, 11}


def _typed(rule, v):
    if rule == "int":
        return type(v) is int
    if rule == "str":
        return isinstance(v, str)
    if rule == "bool":
        return isinstance(v, bool)
    if rule == "map":
        return isinstance(v, dict)
    if rule == "id-or-null":
        # §14.1 allows the transaction to be unknown: the field may be present and null
        return v is None or _typed("id", v)
    if rule == "id":
        # identifiers travel as text or as a byte string, depending on the encoding
        return (isinstance(v, (bytes, bytearray)) and len(v) > 0) or \
               (isinstance(v, str) and v != "")
    if rule == "hex":
        # CBOR carries the digest as a byte string; the JSON view carries it as hex.
        if isinstance(v, (bytes, bytearray)):
            return len(v) > 0
        return isinstance(v, str) and v != "" and all(c in "0123456789abcdefABCDEF" for c in v)
    if rule == "hex-or-null":
        return v is None or _typed("hex", v)
    if rule == "int-array":
        return isinstance(v, list) and all(type(c) is int for c in v)
    return False


def decide(obj, disabled=()):
    """disabled: rule ids to switch off, so that tools/kill_rules.py can show which rules are load-bearing."""
    if not isinstance(obj, dict):
        return "MALFORMED", "L0 not a map"
    keys = set(obj)
    off = lambda name: name in disabled
    numeric = all(type(k) is int for k in keys)
    named = all(isinstance(k, str) for k in keys)
    if not (numeric or named) and not off("R1-labels-mixed"):
        return "MALFORMED", "L1 label spellings mixed in one object"
    if numeric:
        if 5 in keys and isinstance(obj[5], bool):
            shape = "error"
        elif keys & RESULT_ONLY:
            shape = "result"
        elif off("R2-numeric-shape"):
            shape = "result"
        else:
            return "MALFORMED", "L1 numeric labels cannot be attributed to a shape"
        obj = {({"result": R_LABEL, "error": E_LABEL}[shape]).get(k, k): v for k, v in obj.items()}
        keys = set(obj)
    else:
        if "status" in keys and "error-code" in keys and not off("R3-both-shapes"):
            return "MALFORMED", "L1 both shapes in one object"
        shape = "result" if "status" in keys else ("error" if "error-code" in keys else None)
        if shape is None and not off("R4-neither-shape"):
            return "MALFORMED", "L1 neither shape"
        elif shape is None:
            shape = "result"

    spec = RESULT_FIELDS if shape == "result" else ERROR_FIELDS
    unknown = sorted(str(k) for k in keys - set(spec))
    if unknown and not off("R5-unknown-fields"):
        return "MALFORMED", "L2 fields outside the shape: " + ", ".join(unknown)
    for name, (rule, required) in spec.items():
        if required and name not in keys and not off("R6-required-absent"):
            return "MALFORMED", f"L2 required field absent: {name}"
        if name in keys and not _typed(rule, obj[name]) and not off("R7-field-type"):
            return "MALFORMED", f"L2 wrong type: {name}"
    # §9.3 fixes the digests at 32 octets; a shorter byte string is a different claim
    if shape == "result" and not off("R14-digest-length"):
        for name in ("appraisal-request-digest", "evidence-digest", "authorization-digest"):
            v = obj.get(name)
            if isinstance(v, (bytes, bytearray)) and len(v) != 32:
                return "MALFORMED", f"L2 digest is not 32 octets: {name}"

    if shape == "error":
        code = obj.get("error-code")
        if not isinstance(code, int):
            return "MALFORMED", "L2 wrong type: error-code"
        if not 1 <= code <= 21 and not off("R8-error-code-range"):
            return "MALFORMED", "L3 error-code outside 1..21"
        return ("NO_VERDICT_RETRYABLE" if obj.get("retryable") is True else "NO_VERDICT_FATAL"), \
            f"L4 protocol error {code}"

    st, codes = obj.get("status"), obj.get("reason-codes")
    if st not in (1, 2, 3) and not off("R9-status-range"):
        return "MALFORMED", "L3 status outside 1/2/3"
    bad = [
        (st == 1 and codes != [] and not off("R10-affirming-codes"), "L3 affirming carries failure codes"),
        (st == 2 and codes == [] and not off("R11-refuse-needs-reason"), "L3 non-affirming carries no reason"),
        (st == 2 and obj.get("authorization-digest") is None and not off("R12-refuse-needs-auth"),
         "L3 non-affirming with no authorization digest"),
        # R13 (status 3 must not carry a digest) was removed in v7.6.0: section 9.5 makes the
        # digest an identifier of the AAS that was sent, so presence on status 3 is conforming.
    ]
    for hit, why in bad:
        if hit:
            return "MALFORMED", why
    return {1: ("ADMIT", "L4 affirming"),
            2: ("REFUSE_DECIDED", "L4 decided refusal"),
            3: ("NO_VERDICT_RETRY_LATER", "L4 not assessed")}.get(st, ("MALFORMED", "L3 unreadable status"))


if __name__ == "__main__":
    import cbor2
    # operator-supplied fixture path: the path is the interface, read-only, offline
    raw = open(sys.argv[1], "rb").read()  # NOSONAR
    o = cbor2.loads(raw) if sys.argv[1].endswith(".cbor") else json.loads(raw.decode())
    d, why = decide(o)
    print(json.dumps({"file": sys.argv[1], "decision": d, "detail": why, "impl": "spec"}, ensure_ascii=False))




