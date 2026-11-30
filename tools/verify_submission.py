"""Check a third party's conformance submission against this bundle's expectations.

A submission is deliberately dumb: a JSON file listing, for each fixture we ship,
the decision *your* implementation produced. No signatures, no trust in the
submitter needed — the expectation is fixed here and the mismatches are printed.

Usage:
    python tools/verify_submission.py tests/submissions/<file>.json
Exit 0 only if every listed case matches; exit 1 on any mismatch or omission.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

# The expectation set: every shipped case that has a fixed correct answer.
def expected():
    exp = json.load(open(os.path.join(ROOT, 'tests', 'expected.json'), encoding='utf-8'))
    out = {}
    for c in exp['fixtures']:
        out['cases/' + c['file']] = c['expected']
    for name, want in [('_rt10-incomplete-result.cbor', 'MALFORMED'),
                       ('_rt11-unknown-error-code.cbor', 'MALFORMED'),
                       ('_rt12-unknown-label.cbor', 'MALFORMED'),
                       ('_rt13-zero-digest-on-status3.cbor', 'MALFORMED')]:
        out['tests/adversarial/' + name] = want
    return out


def main(path):
    sub = json.load(open(path, encoding='utf-8'))
    exp = expected()
    got = {}
    for r in sub.get('results', []):
        f = r.get('file', '').replace('\\', '/').lstrip('./')
        got[f] = str(r.get('decision', '')).strip()

    ok, bad, missing, extra = [], [], [], []
    for f, want in sorted(exp.items()):
        if f not in got:
            missing.append(f)
        elif got[f] == want:
            ok.append(f)
        else:
            bad.append((f, want, got[f]))
    for f in got:
        if f not in exp:
            extra.append(f)

    print(f"submission: {sub.get('implementation', '(unnamed)')} · {sub.get('date', '(no date)')} "
          f"· operator {sub.get('operator', '(unnamed)')}")
    print(f"matched {len(ok)}/{len(exp)}")
    for f, w, g in bad:
        print(f"  MISMATCH {f}: expected {w}, got {g!r}")
    for f in missing:
        print(f"  MISSING  {f}")
    for f in extra:
        print(f"  IGNORED  {f} (not part of the expectation set)")
    if bad or missing:
        print("\nSUBMISSION REJECTED")
        return 1
    print("\nSUBMISSION ACCEPTED (this says your implementation agrees; it does not certify it)")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
