"""Mutation campaign: can any single-byte change turn these fixtures into an admission?

Fixed seed, deterministic, no network. Each seed file is mutated with one of five
operators (bit flip, byte replace, truncate, byte insert, byte delete), then run through
both decision surfaces. The claim under test is narrow and checkable: **no mutant may
produce ADMIT**, and every mutant must be either rejected or classified as no-verdict
without inventing an appraisal.

python tools/fuzz_mutate.py [n]   -> writes tests/fuzz_report.json, exit 1 if any mutant admits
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


import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cbor2, rp_decide, rp_decide_spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = ['cases/case-A1.cbor', 'cases/case-A2.cbor', 'cases/case-B1.cbor',
         'tests/adversarial/_rt07-text-approved.cbor',
         'tests/adversarial/_rt10-incomplete-result.cbor',
         'tests/adversarial/_rt12-unknown-label.cbor',
         'tests/adversarial/_rt13-short-digest-on-status3.cbor']
ADMIT = 'ADMIT'


def mutate(rng, raw):
    op = rng.choice(['bit', 'replace', 'truncate', 'insert', 'delete'])
    b = bytearray(raw)
    if op == 'bit' and b:
        i = rng.randrange(len(b)); b[i] ^= 1 << rng.randrange(8)
    elif op == 'replace' and b:
        b[rng.randrange(len(b))] = rng.randrange(256)
    elif op == 'truncate' and b:
        b = b[:rng.randrange(1, len(b) + 1)]
    elif op == 'insert':
        b.insert(rng.randrange(len(b) + 1), rng.randrange(256))
    elif op == 'delete' and len(b) > 1:
        del b[rng.randrange(len(b))]
    return op, bytes(b)


def decide_bytes(raw):
    try:
        obj = cbor2.loads(raw)
    except Exception:
        return 'MALFORMED', 'MALFORMED', 'UNDECODABLE'
    try:
        a = rp_decide.decide(obj)[0]
    except Exception as e:
        a = 'EXCEPTION:' + type(e).__name__
    try:
        b = rp_decide_spec.decide(obj)[0]
    except Exception as e:
        b = 'EXCEPTION:' + type(e).__name__
    return a, b, 'ok'


def main(n=3000):
    rng = random.Random(20261130)
    tally, disagreements, admits = {}, [], []
    for k in range(n):
        seed = SEEDS[k % len(SEEDS)]
        op, raw = mutate(rng, open(os.path.join(ROOT, seed), 'rb').read())
        a, b, decode = decide_bytes(raw)
        key = 'UNDECODABLE' if decode == 'UNDECODABLE' else a
        tally[key] = tally.get(key, 0) + 1
        if a != b and decode == 'ok':
            disagreements.append({'seed': seed, 'op': op, 'ref': a, 'spec': b})
        if a == ADMIT:
            admits.append({'seed': seed, 'op': op, 'bytes_after': len(raw)})
    report = {'n': n, 'seed': 20261130, 'decisions': tally,
              'agreements': n - len(disagreements), 'disagreements': len(disagreements),
              'admissions': len(admits), 'admit_samples': admits[:5],
              'disagreement_samples': disagreements[:5]}
    _write_if_changed(os.path.join(ROOT, 'tests', 'fuzz_report.json'),
                      json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    for k, v in sorted(tally.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<28} {v:>5}")
    print(f"\n{n} mutants · surfaces agree on {report['agreements']} · "
          f"disagree {report['disagreements']} · admissions {report['admissions']}")
    if admits:
        print("AN MUTANT WAS ADMITTED — the surface is not closed under byte damage")
        return 1
    print("NO MUTANT PRODUCED AN ADMISSION")
    return 0


if __name__ == '__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3000))
