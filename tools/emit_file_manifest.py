"""Write FILE-MANIFEST.json: one entry per tracked file, with its pinned source,
license and sha256.

Why (practices borrowed from the outlets reviewed 2026-12-13):
  * C2PA conformance assets: "every committed binary must have a manifest entry with its
    source URL, pinned source commit, license, and SHA-256 digest".
  * in-toto attestation bundles: one artifact, one bundle, the bundle names what it covers.
  * draft-watts-protocol-test-evidence-profile-00 §4.1: a label alone is not a stable
    artifact identifier; digests must identify exact bytes.

Deterministic: no timestamps, sorted paths, so a second run yields the same bytes and the
file can be re-checked against SHA256SUMS.
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/zhaoxinghua09-cell/rats-verifier-outcome-fixtures"

LICENSES = {
    "tools/": "BSD-3-Clause",
}
DEFAULT_LICENSE = "CC-BY-4.0"


def license_for(path):
    for prefix, lic in LICENSES.items():
        if path.startswith(prefix):
            return lic
    return DEFAULT_LICENSE


def _git_exe():
    import shutil
    for c in (shutil.which("git.exe"),
              r"C:\Users\Administrator\.local\mingit-2.56.0.4\cmd\git.exe"):
        if c and os.path.exists(c):
            return c
    return None


def _head():
    g = _git_exe()
    if not g:
        return None
    try:
        return subprocess.check_output([g, "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True, encoding="utf-8").strip()
    except Exception:
        return None



def main():
    sums = os.path.join(ROOT, "SHA256SUMS")
    lines = [l.strip() for l in open(sums, encoding="utf-8").read().splitlines() if l.strip()]
    c = _head()
    files = {}
    for line in lines:
        h, path = line.split(None, 1)
        if path.strip() in ("RESULTS.json", "FILE-MANIFEST.json", "SHA256SUMS"):
            continue
        files[path.strip()] = {
            "sha256": h,
            "license": license_for(path.strip()),
            "source": {"repository": REPO, "commit": c, "path": path.strip()},
        }
    doc = {
        "schema": "file-manifest/1",
        "repository": REPO,
        "commit": c,
        "license_default": DEFAULT_LICENSE,
        "note": "One entry per source file. RESULTS.json and FILE-MANIFEST.json are themselves "
                "covered by SHA256SUMS but are not listed here. Files under tools/ are "
                "BSD-3-Clause; everything else is CC BY 4.0.",
        "files": dict(sorted(files.items())),
    }
    with open(os.path.join(ROOT, "FILE-MANIFEST.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("FILE-MANIFEST.json written: %d files, commit %s" % (len(files), (c or "nocommit")[:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
