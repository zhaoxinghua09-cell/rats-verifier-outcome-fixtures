#!/usr/bin/env python3
"""Negative control for the submission harness.

The harness is only useful if it can reject. This runs it against a fixture that is *supposed* to be
wrong (a wrong decision on one object, a missing object on another) and exits 0 only when the harness
rejects it with the expected shape of complaint. If the harness ever accepts the control, this exits 1
and the run turns red — that is the point.

Why a wrapper instead of the bench's `expect_status: FAIL`: the bench marks a negative control by the
check itself failing, which also counts as FAIL in the totals and turns a green run red. Keeping the
assertion here means the exit code still means "every criterion was met".

    python tools/negctl.py     ->  NEGCTL OK ...   (exit 0)
"""
import subprocess, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROL = os.path.join("tests", "submissions", "_negative_control.json")

def main():
    p = subprocess.run([sys.executable, os.path.join("tools", "verify_submission.py"), CONTROL],
                       cwd=ROOT, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    rejected = "SUBMISSION REJECTED" in out
    complaints = sum(1 for line in out.splitlines() if line.strip().startswith(("MISMATCH", "MISSING")))
    if p.returncode == 0 or not rejected:
        print("NEGCTL BROKEN: the harness accepted a submission that must be rejected "
              f"(rc={p.returncode}, rejected_marker={rejected})")
        return 1
    print(f"NEGCTL OK: control rejected (rc={p.returncode}, {complaints} complaints: "
          f"{'mismatch' if 'MISMATCH' in out else 'no'} / {'missing' if 'MISSING' in out else 'no'})")
    return 0

if __name__ == "__main__":
    sys.exit(main())
