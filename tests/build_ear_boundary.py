"""Boundary vectors for tools/ear_map.py.

Every AR4SI range edge gets a vector, plus the two values that the two documents
assign differently (1 and 127). Expected buckets are written out by hand from the
published text, not copied from the implementation -- a table copied from the code
proves only that the code equals itself.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ear_map

EDGES = [
    (-128, 'REFUSE_DECIDED', 'contraindicated, non-standard, last of range'),
    (-97, 'REFUSE_DECIDED', 'contraindicated, non-standard, first of range'),
    (-96, 'WARN_DECIDED', 'warning, non-standard, last of range'),
    (-33, 'WARN_DECIDED', 'warning, non-standard, first of range'),
    (-32, 'ADMIT', 'affirming, non-standard, last of range'),
    (-2, 'ADMIT', 'affirming, non-standard, first of range'),
    (-1, 'NO_VERDICT_FATAL', 'verifier malfunction'),
    (0, 'NO_VERDICT_RETRY_LATER', 'none: RP must treat as no claim'),
    (1, 'NO_VERDICT_RETRY_LATER', 'unknown elements: must not be inferred'),
    (2, 'ADMIT', 'affirming, first of range'),
    (31, 'ADMIT', 'affirming, last of range'),
    (32, 'WARN_DECIDED', 'warning, first of range'),
    (95, 'WARN_DECIDED', 'warning, last of range'),
    (96, 'REFUSE_DECIDED', 'contraindicated, first of range'),
    (99, 'REFUSE_DECIDED', 'AR4SI names this one: cryptographic validation of the Evidence failed; the reference parser rejects the value outright (veraison/ear trusttier.go:59-72)'),
    (126, 'REFUSE_DECIDED', 'AR4SI contraindicated, second to last'),
    (127, 'NO_VERDICT_RETRY_LATER', 'overloaded: AR4SI calls 127 contraindicated, EAR calls 127 incomplete (taken as incomplete)'),
    (128, 'NO_VERDICT_RETRY_LATER', 'outside the signed 8-bit code space'),
]

def main():
    rows, bad = [], []
    for value, want, why in EDGES:
        got, detail = ear_map.map_ear({'ear_status': value})
        rows.append({'ear_status': value, 'expected': want, 'got': got, 'why': why})
        if got != want:
            bad.append(f"ear_status {value}: expected {want}, got {got} ({detail})")
    # the same edges must behave identically when the tier arrives as a name
    for value, want, _ in EDGES:
        if value not in (0, 2, 32, 96, 127, 1, -1):
            continue
        name = {0: 'none', 2: 'affirming', 32: 'warning', 96: 'contraindicated', 127: 'incomplete'}.get(value)
        if not name:
            continue
        got, detail = ear_map.map_ear({'ear_status': name})
        if got != want:
            bad.append(f"ear_status name {name!r}: expected {want}, got {got} ({detail})")
    out = os.path.join(ROOT, 'tests', 'ear_boundary.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'about': 'AR4SI range edges and the two overloaded values', 'rows': rows}, f,
                  ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'{len(rows)} boundary vectors written')
    for b in bad:
        print('MISMATCH ' + b)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
