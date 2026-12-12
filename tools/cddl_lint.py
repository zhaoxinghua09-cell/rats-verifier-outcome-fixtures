"""Lint objects against Appendix B of draft-elekula-rats-ai-model-admission-00.

Why this file exists (2026-12-01): the decision surface in rp_decide.py asks "is this a
result or an error, and what does it decide". It deliberately does not ask "does this
match the published CDDL" — and neither did any other check. The author of the draft
read our three headline fixtures and found three type violations that every one of our
18 checks had passed. He was right. A bundle whose purpose is to stop assumptions from
surviving has to lint the type system it claims to implement, not just the shape.

Constraints are transcribed from Appendix B, not paraphrased:

  result-submodule = {
    1: 1..3,                      ; status, integer
    2: { 1..5 => "measured" / "asserted" / "unmeasured" },
    3: tstr,
    4: transaction-id,            ; bstr .size (16..32)
    5: digest32, 6: digest32, 7: digest32,
    8: admission-target,
    9: 1..5,
    10: [* uint],
    11: epoch-time }
  protocol-error = { 1: 1, 2: 1..21, ? 3: transaction-id, 4: tstr, 5: bool }

Earlier versions read label 7 (authorization-digest) as incompatible with status 3. That
reading was withdrawn on 2026-12-02: label 7 is mandatory and fixed at 32 octets, and §9.5
defines it as SHA-256 over the AAS token bytes, which is computable whether or not validation
completed. Status 3 does not mean the AAS was absent. `cases/conforming/A2c.cbor` is the
conforming status-3 encoding; see CDDL-CONFORMANCE.md and FINDINGS.md.
"""
import json, os, sys, cbor2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = {"measured", "asserted", "unmeasured"}


def load(path):
    raw = open(path, "rb").read()  # NOSONAR - path is an operator-supplied CLI argument, read-only, offline (see THREAT-MODEL.md)
    if path.endswith(".cbor"):
        return cbor2.loads(raw)
    return json.loads(raw.decode("utf-8"))


def _is_txn(v):
    return isinstance(v, (bytes, bytearray)) and 16 <= len(v) <= 32


def _is32(v):
    return isinstance(v, (bytes, bytearray)) and len(v) == 32


def lint(obj):
    """Return (ok, [violations]). Each violation names the label and the published rule."""
    if not isinstance(obj, dict):
        return False, ["not a map"]
    bad = []
    if 1 in obj and isinstance(obj.get(2), dict) and not isinstance(obj.get(5), bool):
        # result submodule
        st = obj.get(1)
        if type(st) is not int or not 1 <= st <= 3:
            bad.append(f"label 1: status {st!r} — CDDL 1..3 integer")
        tw = obj.get(2)
        if not isinstance(tw, dict):
            bad.append("label 2: trustworthiness is not a map")
        else:
            for k, v in tw.items():
                if not (isinstance(k, int) and 1 <= k <= 5):
                    bad.append(f"label 2: key {k!r} — CDDL 1..5")
                if not (isinstance(v, str) and v in LEVELS):
                    bad.append(f"label 2.{k}: {v!r} — CDDL \"measured\"/\"asserted\"/\"unmeasured\"")
            missing = {1, 2, 3, 4, 5} - set(tw)
            if missing:
                bad.append(f"label 2: missing keys {sorted(missing)}")
        if not isinstance(obj.get(3), str):
            bad.append("label 3: policy-id is not tstr")
        if 4 in obj and not _is_txn(obj.get(4)):
            bad.append("label 4: transaction-id is not bstr .size(16..32)")
        for lb in (5, 6, 7):
            if lb not in obj:
                bad.append(f"label {lb}: missing — CDDL makes it mandatory")
            elif not _is32(obj.get(lb)):
                bad.append(f"label {lb}: {type(obj.get(lb)).__name__} "
                           f"{'len ' + str(len(obj.get(lb))) if hasattr(obj.get(lb), '__len__') and obj.get(lb) is not None else 'null'} "
                           f"— CDDL digest32")
        tgt = obj.get(8)
        if not isinstance(tgt, dict):
            bad.append("label 8: admission-target is not a map")
        else:
            # Appendix B: 1: digest32, ?2: digest32, 3: digest32, 4..6: tstr,
            # 7: uint, 8..9: tstr. Checking only "is a map" is how the twins
            # passed with three text values where the CDDL asks for digests
            # (found by the 2026-12-13 audit; the outer-only check was a false PASS).
            if set(tgt) - {1, 2, 3, 4, 5, 6, 7, 8, 9}:
                bad.append(f"label 8: unknown members {sorted(set(tgt) - {1,2,3,4,5,6,7,8,9})}")
            for lb, mandatory in ((1, True), (2, False), (3, True)):
                if lb not in tgt:
                    if mandatory:
                        bad.append(f"label 8.{lb}: missing — CDDL digest32")
                elif not _is32(tgt.get(lb)):
                    bad.append(f"label 8.{lb}: {type(tgt.get(lb)).__name__} — CDDL digest32")
            for lb in (4, 5, 6, 8, 9):
                v = tgt.get(lb)
                if not (isinstance(v, str) and v != ""):
                    bad.append(f"label 8.{lb}: {v!r} — CDDL non-empty tstr")
            if type(tgt.get(7)) is not int:
                bad.append(f"label 8.7: {tgt.get(7)!r} — CDDL uint")
        es = obj.get(9)
        if type(es) is not int or not 1 <= es <= 5:
            bad.append(f"label 9: epoch-status {es!r} — CDDL 1..5")
        codes = obj.get(10)
        if not isinstance(codes, list) or not all(type(c) is int for c in codes):
            bad.append("label 10: reason-codes is not [* uint]")
        if type(obj.get(11)) is not int:
            bad.append("label 11: verifier-evidence-time is not int")
        return (not bad), bad
    if 5 in obj and isinstance(obj.get(5), bool):
        # protocol error
        if obj.get(1) != 1:
            bad.append(f"label 1: version {obj.get(1)!r} — CDDL 1")
        ec = obj.get(2)
        if type(ec) is not int or not 1 <= ec <= 21:
            bad.append(f"label 2: error-code {ec!r} — CDDL 1..21")
        if 3 in obj and not _is_txn(obj.get(3)):
            bad.append("label 3: transaction-id present but not bstr .size(16..32) "
                       "(CDDL has ? 3 — omit it, do not send null)")
        if not isinstance(obj.get(4), str):
            bad.append("label 4: message is not tstr")
        return (not bad), bad
    return False, ["neither shape: cannot be linted against Appendix B"]


def main():
    targets = sys.argv[1:]
    if not targets:
        d = os.path.join(ROOT, "cases", "conforming")
        targets = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".cbor"))
    ok_n = bad_n = 0
    for p in targets:
        ok, bad = lint(load(p))
        print(f"{'PASS' if ok else 'FAIL'}  {os.path.relpath(p, ROOT)}")
        for b in bad:
            print("      -", b)
        ok_n += ok
        bad_n += not ok
    print(f"\nCDDL lint: {ok_n} conforming, {bad_n} rejected")
    return 0 if bad_n == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
