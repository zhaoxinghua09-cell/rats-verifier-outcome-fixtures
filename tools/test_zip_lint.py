# -*- coding: utf-8 -*-
"""Self-test for zip_path_lint. Builds the defect on purpose, then requires it to be caught.

A guard that has never seen a failing input is an assumption, not a check. This one does
three things, all offline:

  1. builds a clean archive and requires PASS
  2. byte-patches one entry name ``vectors/vectors.json`` -> ``vectors\\vectors.json``
     (same length, so CRCs and offsets stay valid) and requires FAIL
  3. runs --rewrite on the patched archive and requires the output to PASS

Step 2 is the one that matters: it is the exact shape a third party hit on Linux.
"""
import io
import os
import subprocess
import sys
import tempfile
import zipfile
import contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, "zip_path_lint.py")

sys.path.insert(0, HERE)
import zip_path_lint as zpl


def _clean(path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("vectors/vectors.json", b'{"vectors":20}')
        z.writestr("verify_vectors.py", b"print('ok')\n")
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def _patched(path, out):
    _clean(path)
    data = open(path, "rb").read()
    data = data.replace(b"vectors/vectors.json", b"vectors\\vectors.json")
    with open(out, "wb") as f:
        f.write(data)


def main():
    tmp = tempfile.mkdtemp()
    clean = os.path.join(tmp, "clean.zip")
    bad = os.path.join(tmp, "bad.zip")
    _clean(clean)
    _patched(clean, bad)

    problems = []
    if zpl.lint(clean, quiet=True) is not True:
        problems.append("clean archive did not PASS")
    if zpl.lint(bad, quiet=True) is not False:
        problems.append("backslash entry not caught (guard is blind)")

    posix = bad[:-4] + "-posix.zip"
    with contextlib.redirect_stdout(io.StringIO()):
        zpl.lint(bad, rewrite=True, quiet=True)
    if not os.path.exists(posix):
        problems.append("--rewrite produced no output")
    elif zpl.lint(posix, quiet=True) is not True:
        problems.append("rewritten archive still does not PASS")

    # the command-line exit codes have to match the library verdicts, or CI and a human
    # looking at the same archive would disagree
    rc_bad = subprocess.run([sys.executable, LINT, bad], capture_output=True).returncode
    if rc_bad != 1:
        problems.append("CLI exit code for a bad archive was %d, expected 1" % rc_bad)

    if problems:
        print("zip lint self-test FAIL: " + "; ".join(problems))
        return 1
    print("zip lint self-test OK (clean PASS, backslash FAIL, rewrite PASS, CLI rc=1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
