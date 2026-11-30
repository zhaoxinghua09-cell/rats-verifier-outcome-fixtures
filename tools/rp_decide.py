"""Reference RP decision surface for the two wire shapes.

Only two shapes may reach an RP:
  A) a signed Attestation Result (submodule labels 1..11) with status 1/2/3;
  B) a protocol Error map (section 14.1) - which asserts no appraisal at all.

Any object mixing the two, any string-typed status, any null authorization
digest on a decided result, is MALFORMED and must be rejected outright.

Decisions (never collapsed):
  ADMIT / REFUSE_DECIDED          -> an admission outcome exists
  NO_VERDICT_RETRY_LATER          -> status 3, no outcome
  NO_VERDICT_RETRYABLE / _FATAL   -> protocol error, no outcome
  MALFORMED                       -> rejected before any outcome
"""
import json, sys, cbor2

RESULT_LABELS = {1: "status", 2: "trustworthiness", 3: "policy-id", 4: "transaction-id",
                 5: "appraisal-request-digest", 6: "evidence-digest", 7: "authorization-digest",
                 8: "admission-target", 9: "epoch-status", 10: "reason-codes",
                 11: "verifier-evidence-time"}
ERROR_LABELS = {1: "version", 2: "error-code", 3: "transaction-id", 4: "message", 5: "retryable"}
# A signed result is only a result if the fields that make it one are all present.
# Missing one of these is not "a weaker result", it is bytes that are not this shape.
REQUIRED_RESULT = {"status", "trustworthiness", "policy-id", "transaction-id",
                   "appraisal-request-digest", "evidence-digest", "admission-target",
                   "epoch-status", "reason-codes", "verifier-evidence-time"}


def load(path):
    raw = open(path, "rb").read()
    if path.endswith(".cbor"):
        return cbor2.loads(raw), raw
    return json.loads(raw.decode("utf-8")), raw


def normalize(obj):
    """CBOR carries integer labels; the decision surface works on label names."""
    if not isinstance(obj, dict):
        return obj
    if all(isinstance(k, str) for k in obj):
        return obj
    # the two shapes share label numbers 1..5; disambiguate on shape, not on label
    looks_like_error = (5 in obj and isinstance(obj.get(5), bool)
                        and set(obj) <= set(ERROR_LABELS))
    labels = ERROR_LABELS if looks_like_error else RESULT_LABELS
    return {labels.get(k, k): v for k, v in obj.items()}


def decide(obj_in):
    """Return (decision, detail). Pure function; no I/O, no text parsing."""
    obj = normalize(obj_in)
    if not isinstance(obj, dict):
        return "MALFORMED", "not a map"
    has_err = "error-code" in obj
    has_status = "status" in obj
    if has_err and has_status:
        return "MALFORMED", "mixes error-code and status: the two shapes are not disjoint"
    if has_err:
        if set(obj) - set(ERROR_LABELS.values()):
            return "MALFORMED", "error object carries fields outside section 14.1"
        if not isinstance(obj["error-code"], int) or not isinstance(obj["retryable"], bool):
            return "MALFORMED", "error-code/retryable wrong type"
        if not 1 <= obj["error-code"] <= 21:
            return "MALFORMED", f"error-code {obj['error-code']} is outside the enumerated 1..21"
        return ("NO_VERDICT_RETRYABLE" if obj["retryable"] else "NO_VERDICT_FATAL"), f"error-code {obj['error-code']}"
    if has_status:
        if set(obj) - set(RESULT_LABELS.values()):
            return "MALFORMED", "result object carries fields outside section 9.3"
        missing = REQUIRED_RESULT - set(obj)
        if missing:
            return "MALFORMED", "result is incomplete, missing: " + ", ".join(sorted(missing))
        st = obj["status"]
        if type(st) is not int or st not in (1, 2, 3):
            return "MALFORMED", f"status must be integer 1/2/3, got {st!r}"
        codes = obj.get("reason-codes")
        if not isinstance(codes, list) or not all(type(c) is int for c in codes):
            return "MALFORMED", "reason-codes must be an integer array"
        if st == 1:
            if codes:
                return "MALFORMED", "affirming status with failure codes is inconsistent"
            return "ADMIT", "affirming (local policy still applies)"
        if st == 2:
            if not codes:
                return "MALFORMED", "non-affirming without a reason code"
            if obj.get("authorization-digest") is None:
                return "MALFORMED", "non-affirming result must not have an unestablished authorization digest"
            return "REFUSE_DECIDED", f"codes {codes}"
        # st == 3
        if obj.get("authorization-digest") not in (None,):
            return "MALFORMED", "not-assessed result must not carry an authorization digest"
        return "NO_VERDICT_RETRY_LATER", f"codes {codes}"
    return "MALFORMED", "neither a signed result nor a protocol error"


if __name__ == "__main__":
    obj, _ = load(sys.argv[1])
    d, why = decide(obj)
    print(json.dumps({"file": sys.argv[1], "decision": d, "detail": why}, ensure_ascii=False))
