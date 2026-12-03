"""Which rules are load-bearing? Switch one off at a time and watch what escapes.

A fixture suite is often described by how many vectors it has. The question that matters is
different: for every rule the decision surface implements, is there at least one object that
needs that rule — and what would slip through if the rule were removed? This script answers
both, over the 13 registered objects plus the mutation seeds.

Output columns: objects whose decision changes when the rule is off, and objects that become
ADMIT. A rule whose removal admits something is load-bearing against admission; a rule whose
removal changes nothing is unused (and should be deleted or covered by a new object).

python tools/kill_rules.py   -> writes tests/kill_matrix.json, exit 1 if any rule is unused
"""
import json

def _write_if_changed(path, text):
    """Idempotent write: leave the file untouched when the regenerated text is identical.
    Without this, re-running a check rewrites tracked files (CRLF on Windows, LF on POSIX)
    and leaves the working tree dirty, which a third party reads as a failed run."""
    try:
        if open(path, encoding='utf-8').read() == text:
            return False
    except OSError:
        pass
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return True


import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp_decide, rp_decide_spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = ['R1-labels-mixed', 'R2-numeric-shape', 'R3-both-shapes', 'R4-neither-shape',
         'R5-unknown-fields', 'R6-required-absent', 'R7-field-type', 'R8-error-code-range',
         'R9-status-range', 'R10-affirming-codes', 'R11-refuse-needs-reason',
         'R12-refuse-needs-auth', 'R14-digest-length']


def objects():
    reg = json.load(open(os.path.join(ROOT, 'cases', 'REGISTRY.json'), encoding='utf-8'))
    out = []
    for e in reg['objects']:
        try:
            out.append((e['path'], rp_decide.load(os.path.join(ROOT, e['path']))[0]))
        except Exception:
            continue
    inline = json.load(open(os.path.join(ROOT, 'tests', 'adversarial', '_inline.json'), encoding='utf-8'))
    for e in inline:
        body = e['body']
        if e['labels'] == 'int':
            body = {int(k): v for k, v in body.items()}
        out.append((e['name'], body))
    return out


def main():
    objs = objects()
    base = {n: rp_decide_spec.decide(o) for n, o in objs}
    rows, unused = [], []
    for rule in RULES:
        changed, admitted = [], []
        for n, o in objs:
            try:
                d = rp_decide_spec.decide(o, disabled={rule})
            except Exception as e:
                d = 'CRASH:' + type(e).__name__
            if d != base[n]:
                changed.append(n)
            if d[0] == 'ADMIT' and base[n][0] != 'ADMIT':
                admitted.append(n)
        rows.append({'rule': rule, 'changes': len(changed), 'admits': len(admitted),
                     'admitted_objects': admitted, 'changed_objects': changed})
        if not changed:
            unused.append(rule)
    _write_if_changed(os.path.join(ROOT, 'tests', 'kill_matrix.json'),
                      json.dumps({'objects': len(objs), 'rules': rows}, ensure_ascii=False, indent=1) + '\n')
    print(f"{'rule':<26}{'objects changed':>16}{'would admit':>13}")
    for r in rows:
        mark = '' if r['changes'] else '  <-- UNUSED'
        print(f"{r['rule']:<26}{r['changes']:>16}{r['admits']:>13}{mark}")
    print(f"\n{len(objs)} objects · {sum(1 for r in rows if r['admits'])} rules whose removal admits something")
    if unused:
        print("UNUSED RULE(S): " + ', '.join(unused))
        return 1
    print("EVERY RULE IS EXERCISED BY AT LEAST ONE OBJECT")
    return 0


if __name__ == '__main__':
    sys.exit(main())

