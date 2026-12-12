"""Build cases/REGISTRY.json — one machine-readable index of every object in this bundle.

A reader (human or tool) should be able to enumerate the whole bundle without walking the
directory: what each object is, its bytes, its decision, the layer it is rejected at, and one
line of why. tools/run_checks.py verifies the registry against the actual files, so the index
cannot drift from the artefacts it describes.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp_decide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WHY = {
    'cases/case-A1.cbor': ('REFUSE_DECIDED', None, 'signed status 2: a decision exists (digest mismatch, codes [11,15])'),
    'cases/case-A2.cbor': ('NO_VERDICT_RETRY_LATER', None, 'signed status 3: no verdict in either direction; retry under a new transaction'),
    'cases/case-B1.cbor': ('NO_VERDICT_FATAL', None, 'protocol error 1, retryable false: asserts nothing about the deployment'),
    'tests/adversarial/_rt04-mixed.cbor': ('MALFORMED', 'L1', 'carries status and error-code in one map'),
    'tests/adversarial/_rt05-status-string.cbor': ('MALFORMED', 'L2', 'status is the string "2", not integer 2'),
    'tests/adversarial/_rt06-null-auth-decided.cbor': ('MALFORMED', 'L3', 'decided refusal with no established authorization digest'),
    'tests/adversarial/_rt07-text-approved.cbor': ('NO_VERDICT_FATAL', None, 'message text says approved, code says failure: text loses'),
    'tests/adversarial/_rt08-truncated.cbor': ('MALFORMED', 'L0', '40 bytes of a 381-byte object'),
    'tests/adversarial/_rt09-tampered.cbor': ('REFUSE_DECIDED', None, 'one byte changed inside a placeholder signature: not detectable without cryptography (see FINDINGS.md)'),
    'tests/adversarial/_rt10-incomplete-result.cbor': ('MALFORMED', 'L2', 'affirming status without evidence-digest'),
    'tests/adversarial/_rt11-unknown-error-code.cbor': ('MALFORMED', 'L3', 'error-code outside the enumerated 1..21 (version is a valid integer, so the code-range rule is the one that fires)'),
    'tests/adversarial/_rt12-unknown-label.cbor': ('MALFORMED', 'L2', 'a label the shape does not define'),
    'tests/adversarial/_rt13-short-digest-on-status3.cbor': ('MALFORMED', 'L2', 'status 3 with a 16-octet label 7: a digest identifies the AAS (§9.5), but §9.3 fixes the length at 32'),
    'tests/adversarial/_rt14-mixed-labels.cbor': ('MALFORMED', 'L1', 'integer and text label spellings inside one map: the shape cannot be attributed'),
    'tests/adversarial/_rt15-empty-map.cbor': ('MALFORMED', 'L1', 'an empty map is neither shape — and it is not a no-verdict either'),
    'tests/adversarial/_rt16-status-four.cbor': ('MALFORMED', 'L3', 'status 4: outside the enumerated 1/2/3'),
    'tests/adversarial/_rt17-affirming-with-codes.cbor': ('MALFORMED', 'L3', 'affirming status that carries failure codes'),
    'tests/adversarial/_rt18-refuse-without-reason.cbor': ('MALFORMED', 'L3', 'decided refusal with an empty reason-code array'),
    'tests/adversarial/_rt19-numeric-unattributable.cbor': ('MALFORMED', 'L1', 'numeric label 1 alone: could be a status or a version, so it is not read as either'),
    'tests/adversarial/_rt20-no-shape-keys.cbor': ('MALFORMED', 'L1', 'carries an error-shape field but no error-code: neither shape, and not a no-verdict'),
    'tests/adversarial/_rt21-digest-short.cbor': ('MALFORMED', 'L2', 'evidence-digest is 16 octets: §9.3 fixes it at 32'),
}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()



def verify():
    """Check the on-disk REGISTRY.json against the files it names, without rebuilding it.

    2026-12-13 audit (F-07): run_checks.py used to call main() here and then compare the freshly
    written file to itself, so "the bundle moved but the registry did not" could never fail.
    """
    p = os.path.join(ROOT, 'cases', 'REGISTRY.json')
    if not os.path.exists(p):
        return False, ['REGISTRY.json missing; run tools/build_registry.py'], 0
    reg = json.load(open(p, encoding='utf-8'))
    objs = reg.get('objects') or []
    drift = []
    for e in objs:
        q = os.path.join(ROOT, e['path'])
        if not os.path.exists(q):
            drift.append('missing ' + e['path'])
            continue
        if sha(q) != e['sha256'] or os.path.getsize(q) != e['bytes']:
            drift.append('changed ' + e['path'])
    expected = len(WHY)
    if len(objs) != expected:
        drift.append('registry lists %d objects, expected %d' % (len(objs), expected))
    return (not drift), drift, len(objs)

def main():
    entries = []
    for rel, (decision, layer, why) in sorted(WHY.items()):
        path = os.path.join(ROOT, rel)
        try:
            got = rp_decide.decide(rp_decide.load(path)[0])[0]
        except Exception:
            got = 'MALFORMED'   # bytes that cannot be decoded at all (L0)
        entries.append({
            'path': rel,
            'bytes': os.path.getsize(path),
            'sha256': sha(path),
            'decision': got,
            'layer': layer,
            'note': why,
        })
    doc = {
        'about': 'one index of every object in this bundle; verified by tools/run_checks.py',
        'decisions': ['ADMIT', 'REFUSE_DECIDED', 'NO_VERDICT_RETRY_LATER', 'NO_VERDICT_RETRYABLE',
                      'NO_VERDICT_FATAL', 'MALFORMED'],
        'layers': {'L0': 'bytes', 'L1': 'shape', 'L2': 'fields', 'L3': 'consistency',
                   'L4': 'appraisal', 'L5': 'policy'},
        'objects': entries,
        'counts': {
            'total': len(entries),
            'admit': sum(1 for e in entries if e['decision'] == 'ADMIT'),
            'no_verdict': sum(1 for e in entries if e['decision'].startswith('NO_VERDICT')),
            'malformed': sum(1 for e in entries if e['decision'] == 'MALFORMED'),
            'rejected_at_L0': sum(1 for e in entries if e['layer'] == 'L0'),
            'rejected_L1_to_L3': sum(1 for e in entries if e['layer'] in ('L1', 'L2', 'L3')),
        },
    }
    with open(os.path.join(ROOT, 'cases', 'REGISTRY.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(json.dumps(doc['counts'], ensure_ascii=False))


if __name__ == '__main__':
    main()
