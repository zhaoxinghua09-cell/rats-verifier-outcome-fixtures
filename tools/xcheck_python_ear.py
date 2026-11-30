#!/usr/bin/env python3
"""Run a second, unrelated implementation's tier mapper and print what it does.

Nothing here is our code. The subject is `veraison/python-ear` (the same organisation that
maintains the Go package in issue #73, different language, different authors' habits). Its
`src/trust_tier.py` maps an integer or a name to a tier, and it is the reading a Python-based
relying party would get.

    python tools/xcheck_python_ear.py /path/to/python-ear      # prints the table, exit 0
    python tools/xcheck_python_ear.py                          # explains what it needs, exit 2

This is deliberately not part of run_checks.py: it needs a checkout we do not ship, and a check
that silently skips would be the sort of decoration this repository argues against.
"""
import json, os, subprocess, sys, tempfile, textwrap

PROBE = textwrap.dedent('''
    import json, sys
    sys.path.insert(0, ".")
    from src.trust_tier import to_trust_tier, TRUST_TIER_TO_STRING
    rows = {}
    for v in [0, 1, 2, 31, 32, 95, 96, 99, 126, 127, -1]:
        t = to_trust_tier(v)
        rows[str(v)] = {"value": t.value, "name": TRUST_TIER_TO_STRING.get(t, None)}
    for s in ["none", "affirming", "warning", "contraindicated", "incomplete"]:
        t = to_trust_tier(s)
        rows["str:" + s] = {"value": t.value, "name": TRUST_TIER_TO_STRING.get(t, None)}
    print(json.dumps(rows, sort_keys=True))
''')

EXPECTED_DIVERGENCE = {127: 0, 99: 0, 126: 0, 1: 0, 31: 0, 95: 0, -1: 0}


def main(argv):
    if len(argv) < 2:
        print("needs the path to a veraison/python-ear checkout (the directory holding src/)")
        print("  git clone https://github.com/veraison/python-ear /tmp/python-ear")
        return 2
    root = os.path.abspath(argv[1])
    if not os.path.isdir(os.path.join(root, "src")):
        print(f"no src/ under {root}")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run([sys.executable, "-c", PROBE], cwd=root, capture_output=True, text=True)
        if proc.returncode != 0:
            print("the other implementation failed to run:")
            print(proc.stderr.strip()[:800])
            return 1
        rows = json.loads(proc.stdout)

    print(f"{'input':>12}  {'their tier':>10}  {'their name':>14}  ours")
    diverging = 0
    for key in sorted(rows, key=lambda k: (k.startswith("str:"), k)):
        got = rows[key]
        ours = {"0": "NO_VERDICT_RETRY_LATER", "1": "NO_VERDICT_RETRY_LATER", "2": "ADMIT",
                "31": "ADMIT", "32": "WARN_DECIDED", "95": "WARN_DECIDED", "96": "REFUSE_DECIDED",
                "99": "REFUSE_DECIDED", "126": "REFUSE_DECIDED", "127": "NO_VERDICT_RETRY_LATER",
                "-1": "NO_VERDICT_FATAL", "str:incomplete": "(name not known to them)"}.get(key, "-")
        mark = ""
        if not key.startswith("str:") and int(key) in EXPECTED_DIVERGENCE and got["value"] == 0:
            mark = "  <-- silently 'none'"
            diverging += 1
        print(f"{key:>12}  {got['value']:>10}  {str(got['name']):>14}  {ours}{mark}")

    print(f"\n{diverging} of the inputs this repository tests are silently mapped to 'none' by that "
          "implementation. 'none' is not an error there; it is a valid tier.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
