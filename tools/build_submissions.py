"""Regenerate the self-check and negative-control submissions from the registry.

Keeping them in step with the object set by hand is how a checker silently stops covering
new cases; this script derives both from cases/REGISTRY.json instead.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp_decide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg = json.load(open(os.path.join(ROOT, 'cases', 'REGISTRY.json'), encoding='utf-8'))
rows = [{'file': e['path'], 'decision': rp_decide.decide(rp_decide.load(os.path.join(ROOT, e['path']))[0])[0]
         if e['layer'] != 'L0' else 'MALFORMED'} for e in reg['objects']]

self_doc = {
    'implementation': 'reference decision surface in this repository (self-check of the harness, NOT an outsider submission)',
    'date': '2026-11-30',
    'operator': 'maintainer',
    'method': 'python tools/rp_decide.py <file> for each case',
    'results': rows,
}
json.dump(self_doc, open(os.path.join(ROOT, 'tests', 'submissions', '_selfcheck.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

neg = json.loads(json.dumps(self_doc))
neg['implementation'] = 'deliberately wrong control'
neg['results'][0]['decision'] = 'ADMIT'      # A1 mis-scored as an admission
neg['results'].pop(1)                        # and A2 omitted entirely
json.dump(neg, open(os.path.join(ROOT, 'tests', 'submissions', '_negative_control.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'self-check {len(rows)} cases; negative control {len(neg["results"])} cases (one altered, one dropped)')
