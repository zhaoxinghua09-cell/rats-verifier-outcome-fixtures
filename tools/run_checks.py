"""Offline check for this fixture bundle. No network, no credentials.

python tools/run_checks.py   ->  exit 0 only if every check passes
"""
import hashlib, json, os, sys
import cbor2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import rp_decide

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

fails = []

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
ok = 0
for c in exp['fixtures']:
    obj, _ = rp_decide.load(os.path.join(ROOT, 'cases', c['file']))
    got, why = rp_decide.decide(obj)
    if got != c['expected']:
        fails.append(f"{c['file']}: expected {c['expected']}, got {got} ({why})")
    else:
        ok += 1
print(f"fixtures {ok}/{len(exp['fixtures'])} match expected decisions")

# 3. adversarial objects
adv = [
    ("mixed status+error", {"status": 2, "error-code": 15, "reason-codes": [15], "retryable": False}, "MALFORMED"),
    ("string status", {"status": "2", "reason-codes": [15]}, "MALFORMED"),
    ("decided refusal, null authorization digest",
     {"status": 2, "reason-codes": [11, 15], "authorization-digest": None, "policy-id": "p",
      "transaction-id": "00", "trustworthiness": {}, "admission-target": {}, "epoch-status": 1,
      "evidence-digest": "00", "appraisal-request-digest": "00", "verifier-evidence-time": 1}, "MALFORMED"),
    ("text says approved, code says failed",
     {1: 1, 2: 15, 4: "appraisal approved by verifier", 5: False}, "NO_VERDICT_FATAL"),
]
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

if fails:
    print("\nFAIL:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nALL CHECKS PASS")
