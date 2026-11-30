"""Map an EAR (draft-ietf-rats-ear) claims-set onto this bundle's decision buckets.

Why this exists
---------------
EAR/AR4SI answers "what tier does the Verifier assert". This bundle answers
"what may the RP do with the bytes it received". They are different questions,
so the mapping must be explicit rather than implied. Two rules are enforced:

  1. `*_details` text is never read. EAR says an RP MUST NOT base automated
     decisions on it; here that is implemented, not promised.
  2. A tier is never inferred from an unrecognised code. EAR requires
     "could-not-determine" for values the receiver does not know; unknown
     values therefore fall into a no-verdict bucket, never into ADMIT.

Buckets (the same six the wire-shape surface uses, plus one policy bucket):
  ADMIT / REFUSE_DECIDED / WARN_DECIDED / NO_VERDICT_RETRY_LATER
  NO_VERDICT_RETRYABLE / NO_VERDICT_FATAL / MALFORMED

WARN_DECIDED means "the Verifier decided, but not affirmative": the RP policy
decides whether that is admissible. This bundle does not decide it for you.
"""
import json, sys

NONE, AFFIRMING, WARNING, CONTRAINDICATED, INCOMPLETE = 0, 2, 32, 96, 127
LABEL_ORDER = {"none": 0, "affirming": 2, "warning": 32, "contraindicated": 96, "incomplete": 127}


def _tier(v, what):
    """Normalise a tier that may arrive as the registered integer or the string.

    AR4SI enumerates whole ranges, not just the four headline values:
      2..31 affirming, -32..-2 affirming (non-standard reason)
      32..95 warning, -96..-33 warning
      96..126 contraindicated, -128..-97 contraindicated
      127 incomplete (EAR), 0 none, 1 unknown, -1 verifier malfunction
    """
    if isinstance(v, str):
        if v.lower() in LABEL_ORDER:
            return LABEL_ORDER[v.lower()], None
        return None, f"{what}: unknown tier name {v!r} - must not be inferred"
    if type(v) is int:
        if v == 0:
            return NONE, None
        if v == 1:
            return None, f"{what}: value 1 (unknown elements) - must not be inferred"
        if v == -1:
            return -1, None
        if v == 127:
            return INCOMPLETE, None
        if 2 <= v <= 31 or -32 <= v <= -2:
            return AFFIRMING, None
        if 32 <= v <= 95 or -96 <= v <= -33:
            return WARNING, None
        if 96 <= v <= 126 or -128 <= v <= -97:
            return CONTRAINDICATED, None
        return None, f"{what}: {v} is outside the AR4SI code space (-128..127)"
    return None, f"{what}: tier is {type(v).__name__}, not integer or name"


def map_ear(claims):
    """Return (bucket, detail). Detail is for humans/logs only."""
    if not isinstance(claims, dict):
        return "MALFORMED", "not a claims-set map"
    status_raw = claims.get("ear_status", claims.get("ear-status"))
    vec = claims.get("ear_trustworthiness_vector", claims.get("ear-trustworthiness-vector"))
    if "ear_status_details" in claims:
        pass  # deliberately ignored: text never decides

    if status_raw is None:
        # EAR allows a composite token whose overall status is only derivable
        # from submods; absent overall status is "no claim", not an affirmation.
        return "NO_VERDICT_RETRY_LATER", "no ear_status: no overall claim to act on"

    tier, err = _tier(status_raw, "ear_status")
    if err:
        return "NO_VERDICT_RETRY_LATER", err

    worst = tier
    if tier < 0:
        # -1 (and the rest of the negative space outside the four tiers) is a
        # Verifier malfunction: not "no claim", and not something a retry quietly
        # turns into a pass. It is the one value that must reach the fatal bucket.
        return "NO_VERDICT_FATAL", f"ear_status {status_raw}: verifier malfunction"
    if vec is not None:
        if not isinstance(vec, dict):
            return "MALFORMED", "trustworthiness vector is not a map"
        for cat, claim in vec.items():
            ct, cerr = _tier(claim, f"vector[{cat}]")
            if cerr:
                # An unappraisable category is the 'incomplete' case, not a pass.
                return "NO_VERDICT_RETRY_LATER", cerr
            if ct < 0:
                return "NO_VERDICT_FATAL", f"vector[{cat}] = {claim}: verifier malfunction"
            worst = max(worst, ct)
        if worst > tier:
            # EAR: ear_status MUST be of no higher trust than the worst claim.
            return "MALFORMED", (f"ear_status {tier} outranks worst vector claim {worst}: "
                                 "the claims-set contradicts its own worst-claim rule")

    if worst == CONTRAINDICATED:
        return "REFUSE_DECIDED", "contraindicated tier: an appraisal outcome exists"
    if worst == WARNING:
        return "WARN_DECIDED", "warning tier: decided but not affirmative - RP policy"
    if worst == INCOMPLETE:
        return "NO_VERDICT_RETRY_LATER", "incomplete tier: appraisal could not be completed"
    if worst == AFFIRMING:
        return "ADMIT", "affirming tier (local policy still applies)"
    if worst == NONE:
        return "NO_VERDICT_RETRY_LATER", "none tier: no claim made"
    return "NO_VERDICT_RETRY_LATER", f"unhandled tier {worst}"


if __name__ == "__main__":
    # operator-supplied claims-set path: the path is the interface
    obj = json.load(open(sys.argv[1], encoding="utf-8"))  # NOSONAR
    b, why = map_ear(obj)
    print(json.dumps({"file": sys.argv[1], "bucket": b, "detail": why}, ensure_ascii=False))
