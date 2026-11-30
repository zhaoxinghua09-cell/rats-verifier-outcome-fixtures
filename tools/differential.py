"""Run two independently written decision surfaces on the same objects.

Disagreement is the interesting output: it means a fixture is decidable only by reading
one implementation's intent, which is exactly what these fixtures exist to prevent.

python tools/differential.py   -> exit 0 only if every object gets the same decision
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp_decide, rp_decide_spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_inline():
    path = os.path.join(ROOT, 'tests', 'adversarial', '_inline.json')
    out = []
    for e in json.load(open(path, encoding='utf-8')):
        body = e['body']
        if e['labels'] == 'int':
            body = {int(k): v for k, v in body.items()}
        out.append((e['name'], body))
    return out


def objects():
    items = []
    for d in ('cases', os.path.join('tests', 'adversarial')):
        full = os.path.join(ROOT, d)
        for f in sorted(os.listdir(full)):
            if f.endswith('.cbor'):
                rel = d.replace('\\', '/') + '/' + f
                try:
                    obj = rp_decide.load(os.path.join(full, f))[0]
                except Exception as e:          # bytes that are not CBOR at all
                    obj = ('UNDECODABLE', type(e).__name__)
                items.append((rel, obj))
    items += load_inline()
    return items


def main():
    rows, bad = [], 0
    for name, obj in objects():
        a = rp_decide.decide(obj)
        b = rp_decide_spec.decide(obj)
        same = a[0] == b[0]
        bad += 0 if same else 1
        rows.append((name, a[0], b[0], 'agree' if same else 'DISAGREE'))
    w = max(len(r[0]) for r in rows)
    for name, a, b, verdict in rows:
        print(f"{name:<{w}}  ref={a:<22} spec={b:<22} {verdict}")
    print(f"\n{len(rows)} objects · {bad} disagreement(s)")
    if bad:
        print("DISAGREEMENT: a fixture depends on implementation intent, not on the rule")
        return 1
    print("BOTH SURFACES AGREE")
    return 0


if __name__ == '__main__':
    sys.exit(main())
