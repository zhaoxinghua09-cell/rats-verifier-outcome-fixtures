"""Encoding parity: the JSON reading view and the CBOR wire form must decide identically.

A fixture that decides one way on the wire and another way in the JSON view is worse than
no fixture: the outsider reads the JSON, disagrees, and is right. This test exists because
the two representations carry different conventions (decimal-string labels, byte strings as
{"__bytes_hex__": ...}) and both are easy to mis-read.

python tools/encoding_parity.py   -> exit 1 on any divergence
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp_decide, rp_decide_spec, read_json_view

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    rows, bad = [], 0
    for js in sorted(f for f in os.listdir(os.path.join(ROOT, 'cases')) if f.endswith('.json') and f.startswith('case-')):
        doc_path = os.path.join(ROOT, 'cases', js)
        cbor_path = doc_path[:-5] + '.cbor'
        view, doc = read_json_view.load(doc_path)
        wire, _ = rp_decide.load(cbor_path)
        a, b = rp_decide.decide(view)[0], rp_decide.decide(wire)[0]
        c = rp_decide_spec.decide(view)[0]
        stated = doc.get('expected_decision')
        same = (a == b == c == stated)
        bad += 0 if same else 1
        rows.append((js, stated, a, b, c, 'parity' if same else 'DIVERGES'))
    # The conforming twins are bare label maps, not payload_json_view documents.
    # They still have a CBOR twin and must decide the same way on both surfaces.
    conf_dir = os.path.join(ROOT, 'cases', 'conforming')
    if os.path.isdir(conf_dir):
        for js in sorted(f for f in os.listdir(conf_dir) if f.endswith('.json')):
            doc_path = os.path.join(conf_dir, js)
            cbor_path = doc_path[:-5] + '.cbor'
            if not os.path.exists(cbor_path):
                continue
            view, _ = read_json_view.load(doc_path)
            wire, _ = rp_decide.load(cbor_path)
            a, b = rp_decide.decide(view)[0], rp_decide.decide(wire)[0]
            same = (a == b)
            bad += 0 if same else 1
            rows.append((js, 'conforming', a, b, a, 'parity' if same else 'DIVERGES'))
    w = max(len(r[0]) for r in rows)
    for js, stated, a, b, c, v in rows:
        print(f"{js:<{w}}  stated={stated:<22} json-ref={a:<22} cbor-ref={b:<22} json-spec={c:<22} {v}")
    print(f"\n{len(rows)} cases · {bad} divergence(s)")
    if bad:
        print("PARITY BROKEN: the reading view and the wire form do not agree")
        return 1
    print("JSON VIEW AND CBOR WIRE FORM AGREE, AND AGREE WITH THE STATED DECISION")
    return 0


if __name__ == '__main__':
    sys.exit(main())
