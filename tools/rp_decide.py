"""Reference RP decision surface for the two wire shapes.

Only two shapes may reach an RP:
  A) a signed Attestation Result (submodule labels 1..11) with status 1/2/3;
  B) a protocol Error map (section 14.1) - which asserts no appraisal at all.

Any object mixing the two, any string-typed status, any null authorization
digest on a decided result, is MALFORMED and must be rejected outright.

A status 3 result MAY carry a 32-octet authorization digest. Per section 9.5
that digest is SHA-256 over the AAS token bytes carried in the request: it
identifies the authorization object and asserts nothing about whether that
object was validated. The previous rule here - reject a digest on status 3 -
added a constraint the published text does not contain, and made a conforming
encoding look unencodable. See FINDINGS.md, 2026-12-02.

Decisions (never collapsed):
  ADMIT / REFUSE_DECIDED          -> an admission outcome exists
  NO_VERDICT_RETRY_LATER          -> status 3, no outcome
  NO_VERDICT_RETRYABLE / _FATAL   -> protocol error, no outcome
  MALFORMED                       -> rejected before any outcome

Exit codes: 0 = a decision was reached, 2 = MALFORMED, 1 = the file could not be read.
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
                   "appraisal-request-digest", "evidence-digest", "authorization-digest",
                   "admission-target",
                   "epoch-status", "reason-codes", "verifier-evidence-time"}


def load(path):
    # operator-supplied fixture path: the path is the interface, read-only, offline
    raw = open(path, "rb").read()  # NOSONAR
    if path.endswith(".cbor"):
        return cbor2.loads(raw), raw
    return json.loads(raw.decode("utf-8")), raw


def normalize(obj):
    """CBOR carries integer labels; the decision surface works on label names."""
    if not isinstance(obj, dict):
        return obj
    # A JSON reading view carries CBOR labels as decimal strings. Fold them back
    # before deciding, or the object looks like it has no status/error at all.
    if all(isinstance(k, str) and k.isdigit() for k in obj):
        obj = {int(k): v for k, v in obj.items()}
    if all(isinstance(k, str) for k in obj):
        return obj
    # the two shapes share label numbers 1..5; disambiguate on shape, not on label
    looks_like_error = (5 in obj and isinstance(obj.get(5), bool)
                        and set(obj) <= set(ERROR_LABELS))
    labels = ERROR_LABELS if looks_like_error else RESULT_LABELS
    return {labels.get(k, k): v for k, v in obj.items()}


def _is_id(v):
    """Identifiers travel as text or as a byte string, depending on the encoding."""
    return (isinstance(v, (bytes, bytearray)) and len(v) > 0) or (isinstance(v, str) and v != "")


def _is_digest(v):
    """§9.3 fixes the three digests at 32 octets: a shorter one is not that claim."""
    if isinstance(v, (bytes, bytearray)):
        return len(v) == 32
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdefABCDEF" for c in v)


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
        # the remaining §14.1 fields are optional but typed: an untyped field is an
        # object we cannot claim to have parsed, not a field we may ignore
        if "version" in obj and type(obj["version"]) is not int:
            return "MALFORMED", "version must be an integer"
        if "transaction-id" in obj and not (obj["transaction-id"] is None or _is_id(obj["transaction-id"])):
            return "MALFORMED", "transaction-id must be null or an identifier"
        if "message" in obj and not isinstance(obj["message"], str):
            return "MALFORMED", "message must be text"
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
        # typed fields: a wrapped or retyped value is a different object, not a field
        # whose type we may skip. Checked in a fixed order so details are stable.
        for name in ("policy-id",):
            if not isinstance(obj[name], str):
                return "MALFORMED", f"{name} must be text"
        for name in ("trustworthiness", "admission-target"):
            if not isinstance(obj[name], dict):
                return "MALFORMED", f"{name} must be a map"
        for name in ("appraisal-request-digest", "evidence-digest"):
            if not _is_digest(obj[name]):
                return "MALFORMED", f"{name} must be a non-empty digest"
        if not _is_id(obj["transaction-id"]):
            return "MALFORMED", "transaction-id must be an identifier"
        for name in ("epoch-status", "verifier-evidence-time"):
            if type(obj[name]) is not int:
                return "MALFORMED", f"{name} must be an integer"
        auth = obj.get("authorization-digest")
        # Appendix B types label 7 as digest32 with no "?": a null there is not a
        # weaker result, it is a different shape. Status 3 is the only place where
        # our surface keeps a tolerant read (A2 is retained as the bytes the author
        # holds, and is recorded as non-conforming in CDDL-CONFORMANCE.md).
        if st != 3 and (auth is None or not _is_digest(auth)):
            return "MALFORMED", "authorization-digest must be a digest for status 1 and 2"
        if auth is not None and not _is_digest(auth):
            return "MALFORMED", "authorization-digest must be null or a digest"
        if st == 1 and not 1 <= obj["epoch-status"] <= 5:
            # CDDL 9: 1..5. 0 is our legacy "unknown" and is non-conforming on a
            # result that claims an admission decision.
            return "MALFORMED", "affirming result with epoch-status outside 1..5"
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
        # st == 3: not assessed. A digest here identifies the AAS that was sent
        # (section 9.5), it does not claim the AAS was validated, so it is allowed.
        return "NO_VERDICT_RETRY_LATER", f"codes {codes}"
    return "MALFORMED", "neither a signed result nor a protocol error"


if __name__ == "__main__":
    obj, _ = load(sys.argv[1])
    d, why = decide(obj)
    print(json.dumps({"file": sys.argv[1], "decision": d, "detail": why}, ensure_ascii=False))
    # exit code carries the object verdict, so a caller does not have to parse stdout:
    # 0 = a decision was reached (ADMIT / REFUSE_DECIDED / NO_VERDICT_*), 2 = MALFORMED
    sys.exit(0 if d != "MALFORMED" else 2)
