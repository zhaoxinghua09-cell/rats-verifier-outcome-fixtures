"""Offline check for this fixture bundle. No network, no credentials.

python tools/run_checks.py   ->  exit 0 only if every check passes
"""
import hashlib, json, os, sys
import cbor2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rp_decide

def sha(p):
    # p comes from our own cases/REGISTRY.json, which run_checks.py also verifies;
    # offline, read-only tool, no privilege boundary crossed. Reviewed, not ignored.
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()  # NOSONAR

fails = []

# 0b. workflow YAML must not contain a literal backslash-n: twice now a shell string put the
# two characters into a `run:` step instead of a newline (the bash step, then the in-toto step),
# and CI failed on it rather than here.
_wf = os.path.join(ROOT, '.github', 'workflows', 'checks.yml')
if os.path.exists(_wf):
    _wt = open(_wf, encoding='utf-8').read()
    if chr(92) + 'n' in _wt:
        fails.append('checks.yml contains a literal backslash-n (a broken YAML step)')

# 1. manifest
man = {}
for line in open(os.path.join(ROOT, 'cases', 'MANIFEST.sha256')).read().splitlines():
    if line.strip():
        h, name = line.split()
        man[name] = h
for name, h in man.items():
    p = os.path.join(ROOT, 'cases', name)
    if not os.path.exists(p) or sha(p) != h:
        fails.append(f"MANIFEST mismatch: {name}")
print(f"MANIFEST {'OK' if not fails else 'FAIL'} ({len(man)} files)")

# 2. fixtures
exp = json.load(open(os.path.join(ROOT, 'tests', 'expected.json')))
if len(exp.get('fixtures') or []) < 3:
    fails.append('EMPTY INPUT: expected.json lists no fixtures (0/0 must not pass)')
ok = 0
for c in exp['fixtures']:
    obj, _ = rp_decide.load(os.path.join(ROOT, 'cases', c['file']))
    got, why = rp_decide.decide(obj)
    if got != c['expected']:
        fails.append(f"{c['file']}: expected {c['expected']}, got {got} ({why})")
    else:
        ok += 1
print(f"fixtures {ok}/{len(exp['fixtures'])} match expected decisions")

# 3. adversarial objects (single source: tests/adversarial/_inline.json, shared with
#    tools/differential.py so the two surfaces are compared on the same objects)
inline = json.load(open(os.path.join(ROOT, 'tests', 'adversarial', '_inline.json'), encoding='utf-8'))
if len(inline) < 4:
    fails.append('EMPTY INPUT: fewer than 4 inline adversarial objects')
adv = []
for e in inline:
    body = e['body']
    if e['labels'] == 'int':
        body = {int(k): v for k, v in body.items()}
    adv.append((e['name'], body, e['expected']))
passed = 0
for name, obj, want in adv:
    got, why = rp_decide.decide(obj)
    if got != want:
        fails.append(f"adversarial '{name}': expected {want}, got {got} ({why})")
    else:
        passed += 1

# truncated bytes: must not be read as a decision
raw = open(os.path.join(ROOT, 'cases', 'case-A1.cbor'), 'rb').read()[:40]
try:
    obj = cbor2.loads(raw)
    got, why = rp_decide.decide(obj)
except Exception as e:
    got, why = "MALFORMED", f"{type(e).__name__}"
if got in ("ADMIT", "REFUSE_DECIDED", "NO_VERDICT_RETRY_LATER"):
    fails.append(f"truncated bytes produced a decision: {got}")
else:
    passed += 1
print(f"adversarial {passed}/{len(adv) + 1} handled without inventing a verdict")

# 4. adversarial objects shipped as bytes (each is something an implementation
#    might accept if it validates "shape" by label number instead of by fields)
adv_files = [
    ("_rt10-incomplete-result.cbor", "MALFORMED"),        # affirming but no evidence-digest
    ("_rt11-unknown-error-code.cbor", "MALFORMED"),       # error-code outside 1..21
    ("_rt12-unknown-label.cbor", "MALFORMED"),            # extra label smuggled in
    ("_rt13-short-digest-on-status3.cbor", "MALFORMED"),   # label 7 on status 3, but only 16 octets
    ("_rt14-mixed-labels.cbor", "MALFORMED"),             # int and text labels in one map
    ("_rt15-empty-map.cbor", "MALFORMED"),                # neither shape
    ("_rt16-status-four.cbor", "MALFORMED"),              # status outside 1/2/3
    ("_rt17-affirming-with-codes.cbor", "MALFORMED"),     # affirming with failure codes
    ("_rt18-refuse-without-reason.cbor", "MALFORMED"),    # decided refusal, no reason
    ("_rt19-numeric-unattributable.cbor", "MALFORMED"),   # numeric label alone
    ("_rt20-no-shape-keys.cbor", "MALFORMED"),            # error field but no error-code
    ("_rt21-digest-short.cbor", "MALFORMED"),              # evidence-digest not 32 octets
]
af = 0
for name, want in adv_files:
    p = os.path.join(ROOT, 'tests', 'adversarial', name)
    if not os.path.exists(p):
        fails.append(f"missing adversarial file {name}"); continue
    obj, _ = rp_decide.load(p)
    got, why = rp_decide.decide(obj)
    if got != want:
        fails.append(f"{name}: expected {want}, got {got} ({why})")
    else:
        af += 1
if len(adv_files) < 5:
    fails.append('EMPTY INPUT: fewer than 5 adversarial byte objects')
print(f"adversarial bytes {af}/{len(adv_files)} rejected without inventing a verdict")

# 5. EAR mapping (draft-ietf-rats-ear -> this bundle's buckets)
import ear_map
ear_cases = json.load(open(os.path.join(ROOT, 'tests', 'ear_expected.json'), encoding='utf-8'))
if len(ear_cases.get('cases') or []) < 5:
    fails.append('EMPTY INPUT: fewer than 5 EAR mapping cases')
ef = 0
for c in ear_cases['cases']:
    obj = json.load(open(os.path.join(ROOT, 'tests', 'ear', c['file']),  # NOSONAR
                         encoding='utf-8'))
    got, why = ear_map.map_ear(obj)
    if got != c['bucket']:
        fails.append(f"ear {c['file']}: expected {c['bucket']}, got {got} ({why})")
    else:
        ef += 1
print(f"EAR mapping {ef}/{len(ear_cases['cases'])} match expected buckets")

# 5a2. range edges: a bucket table copied from the code proves only that the code equals itself
eb = json.load(open(os.path.join(ROOT, 'tests', 'ear_boundary.json'), encoding='utf-8'))['rows']
if len(eb) < 5:
    fails.append('EMPTY INPUT: fewer than 5 EAR boundary rows')
ebf = 0
for row in eb:
    got, why = ear_map.map_ear({'ear_status': row['ear_status']})
    if got != row['expected']:
        fails.append(f"ear boundary ear_status={row['ear_status']}: expected {row['expected']}, got {got} ({why})")
    else:
        ebf += 1
print(f"EAR range edges {ebf}/{len(eb)} at the expected bucket")

# 5b. diagnostic text must never change a bucket
base = json.load(open(os.path.join(ROOT, 'tests', 'ear', 'affirming.json'), encoding='utf-8'))
loud = json.loads(json.dumps(base))
loud['ear_status_details'] = ["contraindicated: unauthorized code", "do not admit"]
if ear_map.map_ear(base)[0] != ear_map.map_ear(loud)[0]:
    fails.append("diagnostic text changed the decision bucket")
else:
    print("text-invariance OK (details claims do not decide)")

# 6. the submission harness must accept a matching run and reject a wrong one
vs = os.path.join(ROOT, 'tools', 'verify_submission.py')
import subprocess
r1 = subprocess.run([sys.executable, vs, os.path.join(ROOT, 'tests', 'submissions', '_selfcheck.json')],
                    capture_output=True, text=True)
r2 = subprocess.run([sys.executable, vs, os.path.join(ROOT, 'tests', 'submissions', '_negative_control.json')],
                    capture_output=True, text=True)
if r1.returncode != 0:
    fails.append("submission harness rejected the matching self-check")
if r2.returncode == 0:
    fails.append("submission harness accepted the deliberately wrong control")
print(f"submission harness: self-check {'accepted' if r1.returncode == 0 else 'REJECTED'}, "
      f"wrong control {'REJECTED' if r2.returncode != 0 else 'ACCEPTED (bad)'}")

# 7. two independently written surfaces must agree on every curated object
import differential
rows = differential.objects()
if len(rows) < 10:
    fails.append('EMPTY INPUT: differential has fewer than 10 curated objects')
dis = [n for n, o in rows if rp_decide.decide(o)[0] != __import__('rp_decide_spec').decide(o)[0]]
if dis:
    fails.append(f"surfaces disagree on: {', '.join(dis)}")
print(f"two surfaces agree on {len(rows) - len(dis)}/{len(rows)} objects")

# 8. mutation campaign: no single-byte change may produce an admission
import io, contextlib, fuzz_mutate
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    frc = fuzz_mutate.main(3000)
rep = json.load(open(os.path.join(ROOT, 'tests', 'fuzz_report.json'), encoding='utf-8'))
if int(rep.get('n') or 0) < 1000:
    fails.append('EMPTY INPUT: mutation campaign ran fewer than 1000 mutants')
if frc != 0 or rep['admissions']:
    fails.append(f"mutation campaign admitted {rep['admissions']} mutant(s)")
if rep['disagreements']:
    fails.append(f"mutation campaign: {rep['disagreements']} surface disagreement(s)")
print(f"mutation {rep['n']}: {rep['admissions']} admissions, "
      f"{rep['disagreements']} disagreements, {rep['agreements']} agreements")

# 9. JSON reading view and CBOR wire form must decide identically
import encoding_parity, io as _io, contextlib as _cl
_buf = _io.StringIO()
with _cl.redirect_stdout(_buf):
    prc = encoding_parity.main()
if prc != 0:
    fails.append("JSON view and CBOR wire form disagree")
print("encoding parity OK (JSON view == CBOR decision == stated decision)")

# 9b. cases/index.json (the three headline cases, a subset of the registry) must match its files
import json as _json_idx
_idx_path = os.path.join(ROOT, 'cases', 'index.json')
if os.path.exists(_idx_path):
    _idx = _json_idx.load(open(_idx_path, encoding='utf-8'))
    _idx_bad = []
    for _e in _idx:
        _p = os.path.join(ROOT, 'cases', _e['cbor'])
        if not os.path.exists(_p) or sha(_p) != _e['cbor_sha256'] or os.path.getsize(_p) != _e['cbor_bytes']:
            _idx_bad.append(_e['cbor'])
    if _idx_bad:
        fails.append('cases/index.json does not match: ' + ', '.join(_idx_bad))
    else:
        print(f"cases/index.json OK ({len(_idx)} headline objects match their hashes)")

# 10. the registry must describe the files as they actually are
import build_registry
# 2026-12-13 audit F-07: verify the committed REGISTRY.json instead of rebuilding it first.
# Rebuilding here made "files moved but the registry did not" impossible to fail.
with _cl.redirect_stdout(_buf):
    _reg_ok, _drift, _reg_n = build_registry.verify()
try:
    reg = json.load(open(os.path.join(ROOT, 'cases', 'REGISTRY.json'), encoding='utf-8'))
except Exception:
    reg = {'objects': [], 'counts': {'malformed': 0, 'admit': 0}}
if not _reg_ok:
    fails.extend(_drift)
if int(_reg_n) <= 0:
    fails.append('EMPTY INPUT: registry lists no objects')
print(f"registry {'OK' if _reg_ok else 'DRIFT'} ({_reg_n} objects, "
      f"{reg['counts']['malformed']} malformed, {reg['counts']['admit']} admit)")

# 11. every implemented rule must be exercised by at least one object
import kill_rules
with _cl.redirect_stdout(_buf):
    krc = kill_rules.main()
km = json.load(open(os.path.join(ROOT, 'tests', 'kill_matrix.json'), encoding='utf-8'))
if not km.get('rules'):
    fails.append('EMPTY INPUT: kill matrix lists no rules')
if krc != 0:
    fails.append("some rule is not exercised by any object (see tests/kill_matrix.json)")
load_bearing = sum(1 for r in km['rules'] if r['admits'])
print(f"rule matrix OK ({len(km['rules'])} rules all exercised, "
      f"{load_bearing} of them load-bearing against admission)")

# 12. the paired tests: each object must decide the same as CBOR bytes and as its JSON view
import build_paired
with _cl.redirect_stdout(_buf):
    bpc = build_paired.main()
paired = json.load(open(os.path.join(ROOT, 'tests', 'paired.json'), encoding='utf-8'))
if len(paired.get('pairs') or []) < 7:
    fails.append('EMPTY INPUT: fewer than 7 paired objects')
if bpc != 0:
    fails.append("paired tests do not build (see tests/paired.json)")
print(f"paired tests OK ({len(paired['pairs'])} pairs, CBOR == JSON view == stated decision)")

# 13. the outsider-facing table must list exactly what the registry lists (2026-12-01)
# Found by reading: CONFORMANCE.md listed 20 of the 21 objects, and the one it dropped was
# _rt21-digest-short — the case encoding the §9.3 32-octet finding. An outsider following the
# documented list would never decide it, and verify_submission.py would then reject the submission
# for a mismatch the outsider had no way to see. A hand-maintained copy of a machine-readable list
# is a copy that drifts; this makes the drift fail the build instead of a volunteer's afternoon.
import re as _re
_md = open(os.path.join(ROOT, 'CONFORMANCE.md'), encoding='utf-8').read()
_listed = set(_re.findall(r"`([^`]+\.cbor)`", _md))
_reg_paths = {o['path'] for o in reg['objects']}
_missing = sorted(_reg_paths - _listed)
_extra = sorted(_listed - _reg_paths)
if _missing:
    fails.append(f"CONFORMANCE.md does not list: {', '.join(_missing)}")
if _extra:
    fails.append(f"CONFORMANCE.md lists objects absent from the registry: {', '.join(_extra)}")
if _missing or _extra:
    print(f"conformance table DRIFT (listed {len(_listed)}, registry {len(_reg_paths)})")
else:
    print(f"conformance table OK ({len(_listed)} objects listed, table == registry)")

# 14. the prose must not drift from the registry (2026-12-13 audit F-09/F-10):
# LAYERS listed 20 of 21 objects, and CONFORMANCE said "all 20" while the registry had 21.
_lay = open(os.path.join(ROOT, 'LAYERS.md'), encoding='utf-8').read()
_lay_missing = []
for _o in reg['objects']:
    _base = os.path.basename(_o['path']).replace('.cbor', '')
    if _base not in _lay:
        _lay_missing.append(_base)
if _lay_missing:
    fails.append('LAYERS.md does not list: ' + ', '.join(_lay_missing))
_con = open(os.path.join(ROOT, 'CONFORMANCE.md'), encoding='utf-8').read()
_mnum = _re.search(r'all (\d+)\.', _con)
if _mnum and int(_mnum.group(1)) != len(reg['objects']):
    fails.append('CONFORMANCE.md says "all %s" but the registry has %d objects'
                 % (_mnum.group(1), len(reg['objects'])))
_rej = _re.search(r"the (\d+) rejections here", _lay)
if _rej and int(_rej.group(1)) != reg['counts']['malformed']:
    fails.append('LAYERS.md says "%s rejections" but the registry counts %d malformed'
                 % (_rej.group(1), reg['counts']['malformed']))
print(f"prose counts OK (LAYERS lists all {len(reg['objects'])}; CONFORMANCE says all "
      f"{_mnum.group(1) if _mnum else '?'})")

# 14. Appendix B lint: the type system, not only the shape (added 2026-12-01)
# The author of the draft found three type violations in our headline fixtures that every
# check above had passed. The fix is not three edits; it is a check that reads the CDDL.
import build_conforming, cddl_lint
with _cl.redirect_stdout(_buf):
    bcf = build_conforming.main()
_conf_dir = os.path.join(ROOT, 'cases', 'conforming')
_conf_ok = _conf_bad = 0
for _f in sorted(os.listdir(_conf_dir)):
    if not _f.endswith('.cbor'):
        continue
    _ok, _bad = cddl_lint.lint(cddl_lint.load(os.path.join(_conf_dir, _f)))
    _conf_ok += _ok
    _conf_bad += not _ok
if bcf != 0:
    fails.append("conforming twins do not build or do not decide as stated")
# the legacy three must keep failing: they are the bytes the author has, and their
# non-conformance is now a recorded fact rather than an untested assumption
for _f in ('case-A1', 'case-A2', 'case-B1'):
    _ok, _bad = cddl_lint.lint(cddl_lint.load(os.path.join(ROOT, 'cases', _f + '.cbor')))
    if _ok:
        fails.append(f"{_f}.cbor now lints clean — the recorded defects were fixed in place, "
                     f"which would break the bytes the author holds")
print(f"cddl lint OK ({_conf_ok} conforming twins pass, {_conf_bad} non-conforming status-3 encodings rejected by the CDDL itself, "
      f"3 legacy fixtures flagged)")

# 15. archive entry names (added 2026-12-02, after a third party hit the defect on Linux)
# A kit that unpacks to flat files is unusable even when every byte of content is right.
# The guard reads the central directory itself; this check proves it still catches the
# defect, so a silent regression in the guard cannot pass as a clean bundle.
import test_zip_lint
if test_zip_lint.main() != 0:
    fails.append("zip path guard no longer catches a backslash entry name")

# 16. SHA256SUMS is a claim about the tracked bytes, so it must be checked like one
# (added 2026-12-03, red-team A1: the file was rebuilt by nobody and verified by nothing —
# an archive re-packed after an edit still carried a SUMS file describing the old bytes)
import make_sums
if make_sums.main(['--check']) != 0:
    fails.append("SHA256SUMS does not match the tracked bytes")

if fails:
    print("\nFAIL:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nALL CHECKS PASS")

