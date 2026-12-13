"""Validate RESULTS-in-toto.json against the normative rules in the in-toto v1 spec.

Not a JSON Schema (the repository publishes prose, not a schema): the checks below are
transcribed from spec/v1/statement.md and spec/v1/digest_set.md, fetched 2026-12-13 via the
GitHub contents API. The point is not "does it look right" but "would their reader accept it".

Rules implemented:
  * `_type` is exactly `https://in-toto.io/Statement/v1`
  * `subject` is a non-empty array; each entry has `name` (tstr) and `digest` (DigestSet)
  * DigestSet: non-empty object; keys are the spec's supported algorithm names; values are
    lowercase hex (the spec says "lowercase hex encoding")
  * `predicateType` is an absolute URI
  * `predicate` is an object; for the test-result predicate `result` is PASS/FAIL/WARN
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "RESULTS-in-toto.json")

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
ALGS = {
    "sha256", "sha224", "sha384", "sha512", "sha512_224", "sha512_256",
    "sha3_224", "sha3_256", "sha3_384", "sha3_512", "shake128", "shake256",
    "blake2b", "blake2s", "ripemd160", "sm3", "gost", "sha1", "md5", "dirHash",
}
HEX = re.compile(r"^[0-9a-f]+$")


def check(stmt):
    bad = []
    if stmt.get("_type") != STATEMENT_TYPE:
        bad.append("_type is %r, spec says %r" % (stmt.get("_type"), STATEMENT_TYPE))
    subj = stmt.get("subject")
    if not isinstance(subj, list) or not subj:
        bad.append("subject must be a non-empty array")
        subj = []
    for i, s in enumerate(subj):
        if not isinstance(s, dict):
            bad.append("subject[%d] is not an object" % i)
            continue
        if not isinstance(s.get("name"), str) or not s["name"]:
            bad.append("subject[%d].name must be a non-empty string" % i)
        d = s.get("digest")
        if not isinstance(d, dict) or not d:
            bad.append("subject[%d].digest must be a non-empty DigestSet" % i)
            continue
        for k, v in d.items():
            if k not in ALGS:
                bad.append("subject[%d].digest key %r is not a supported algorithm" % (i, k))
            if not isinstance(v, str) or not HEX.match(v or ""):
                bad.append("subject[%d].digest[%r] is not lowercase hex" % (i, k))
    pt = stmt.get("predicateType")
    if not isinstance(pt, str) or not re.match(r"^https?://", pt):
        bad.append("predicateType must be an absolute URI")
    pred = stmt.get("predicate")
    if not isinstance(pred, dict):
        bad.append("predicate must be an object")
    elif pt and pt.startswith("https://in-toto.io/attestation/test-result"):
        if pred.get("result") not in ("PASS", "FAIL", "WARN"):
            bad.append("test-result predicate needs result in PASS/FAIL/WARN")
    return bad


def main():
    stmt = json.load(open(PATH, encoding="utf-8"))
    bad = check(stmt)
    if bad:
        print("RESULTS-in-toto.json FAIL (%d)" % len(bad))
        for b in bad:
            print("  -", b)
        return 1
    print("RESULTS-in-toto.json OK (in-toto v1 rules: _type, subject/DigestSet, predicateType, predicate)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
