"""Build `tests/paired.json`: the CBOR wire form and the JSON reading view, paired.

draft-elekula's request was for "paired tests" — not just a fixture, but the same object in two
representations plus the decision it must produce. This file is the machine-readable version of
that: one row per object that has both forms, and `tools/encoding_parity.py` asserts the two
readings agree with each other and with the stated decision.

The pairing is *derived*, not typed: the three named cases pair by filename; the adversarial
objects that carry an inline reading view pair by position against the files sorted by name, and
the builder refuses to write anything unless that mapping matches the registry's decisions. A
reordering therefore fails loudly instead of silently mis-pairing.

python tools/build_paired.py   -> writes tests/paired.json
"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read_json_view, rp_decide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tests', 'paired.json')
INLINE = os.path.join(ROOT, 'tests', 'adversarial', '_inline.json')

NAMED = ('case-A1', 'case-A2', 'case-B1')


def main():
    reg = json.load(open(os.path.join(ROOT, 'cases', 'REGISTRY.json'), encoding='utf-8'))
    by_path = {o['path']: o for o in reg['objects']}
    pairs, problems = [], []

    for name in NAMED:
        cbor = 'cases/%s.cbor' % name
        if cbor not in by_path:
            problems.append('registry does not list ' + cbor)
            continue
        pairs.append({
            'id': name,
            'cbor': cbor,
            'cbor_sha256': by_path[cbor]['sha256'],
            'json': 'cases/%s.json' % name,
            'json_source': 'file',
            'decision': by_path[cbor]['decision'],
            'layer': by_path[cbor]['layer'],
        })

    inline = json.load(open(INLINE, encoding='utf-8'))
    adv = sorted(glob.glob(os.path.join(ROOT, 'tests', 'adversarial', '_rt*.cbor')))[:len(inline)]
    for entry, path in zip(inline, adv):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel not in by_path:
            problems.append('registry does not list ' + rel)
            continue
        if by_path[rel]['decision'] != entry['expected']:
            problems.append('%s: inline view says %s, registry says %s'
                            % (rel, entry['expected'], by_path[rel]['decision']))
            continue
        pairs.append({
            'id': entry['name'],
            'cbor': rel,
            'cbor_sha256': by_path[rel]['sha256'],
            'json': 'tests/adversarial/_inline.json#%d' % inline.index(entry),
            'json_source': 'inline',
            'decision': by_path[rel]['decision'],
            'layer': by_path[rel]['layer'],
        })

    # every pair must decide identically on both surfaces, now, on this machine
    for pair in pairs:
        wire_obj, _raw = rp_decide.load(os.path.join(ROOT, pair['cbor']))
        if pair['json_source'] == 'file':
            view, _doc = read_json_view.load(os.path.join(ROOT, pair['json']))
        else:
            idx = int(pair['json'].split('#')[1])
            view = read_json_view.convert(inline[idx]['body'])
        got_wire = rp_decide.decide(wire_obj)[0]
        got_view = rp_decide.decide(view)[0]
        if not (got_wire == got_view == pair['decision']):
            problems.append('%s: wire=%s view=%s stated=%s'
                            % (pair['id'], got_wire, got_view, pair['decision']))

    if problems:
        print('PAIRED BUILD FAILED')
        for x in problems:
            print(' -', x)
        return 1

    doc = {
        'generated_by': 'tools/build_paired.py',
        'note': ('One row per object that exists as both CBOR bytes and a JSON reading view, with '
                 'the decision it must produce on either surface. '
                 'tools/encoding_parity.py re-asserts it on every build.'),
        'pairs': pairs,
    }
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('paired.json written: %d pairs' % len(pairs))
    return 0


if __name__ == '__main__':
    sys.exit(main())
