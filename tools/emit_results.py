"""Emit RESULTS.json: one evidence record per run, in the shape of
draft-watts-protocol-test-evidence-profile-00 (Section 4).

The profile's MUST members are: schema_version, record_id, subject, test_suite,
implementation, environment, run, cases, result_summary, provenance. Missing values
are not fabricated: anything this bundle cannot know (e.g. a human reviewer) is left
out and named in limitations[].

Deterministic on purpose: two runs on the same commit must produce the same bytes,
so the file can live in SHA256SUMS and be re-checked by an outsider.
"""
import hashlib
import json
import os
import platform
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import rp_decide  # noqa: E402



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

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    return sha_bytes(open(p, "rb").read())


def bundle_digest():
    """Stable digest of the bundle: sorted (path, sha256) pairs, then sha256 of that text."""
    sums = os.path.join(ROOT, "SHA256SUMS")
    skip = {"SHA256SUMS", "RESULTS.json", "FILE-MANIFEST.json"}
    lines = []
    for l in open(sums, encoding="utf-8").read().splitlines():
        l = l.strip()
        if not l:
            continue
        path = l.split(None, 1)[1].strip()
        if path in skip:
            continue
        lines.append(l)
    lines.sort()
    return sha_bytes("\n".join(lines).encode("utf-8"))


def cases():
    reg = json.load(open(os.path.join(ROOT, "cases", "REGISTRY.json"), encoding="utf-8"))
    out = []
    passed = failed = skipped = 0
    for e in reg["objects"]:
        try:
            obj, _ = rp_decide.load(os.path.join(ROOT, e["path"]))
            got = rp_decide.decide(obj)[0]
        except Exception as exc:  # bytes that cannot be decoded are MALFORMED by design
            got = "MALFORMED"
            _ = exc
        want = e["decision"]
        status = "pass" if got == want else "fail"
        if status == "pass":
            passed += 1
        else:
            failed += 1
        row = {"case_id": e["path"], "status": status, "expected": want, "observed": got}
        out.append(row)
    return out, {"passed": passed, "failed": failed, "skipped": skipped}


def build():
    rows, summary = cases()
    version = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
    commit = _head()
    rec = {
        "schema_version": "0.1.0-draft",
        "record_id": "rats-fixtures-%s-%s" % (version, (commit or "nocommit")[:12]),
        "subject": {
            "name": "rats-verifier-outcome-fixtures",
            "version": version,
            "digest_algorithm": "sha-256",
            "digest": bundle_digest(),
            "source": "https://github.com/zhaoxinghua09-cell/rats-verifier-outcome-fixtures",
        },
        "test_suite": {
            "name": "tools/run_checks.py",
            "version": version,
            "digest_algorithm": "sha-256",
            "digest": sha_file(os.path.join(ROOT, "tools", "run_checks.py")),
        },
        "implementation": {
            "name": "rp_decide.py (reference decision surface)",
            "version": version,
            "digest_algorithm": "sha-256",
            "digest": sha_file(os.path.join(ROOT, "tools", "rp_decide.py")),
        },
        "environment": {
            "runtime": "CPython %s" % platform.python_version(),
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "dependencies": {"cbor2": _ver("cbor2")},
        },
        "run": {
            "status": "passed" if summary["failed"] == 0 else "failed",
            "case_count": len(rows),
            "assertion_count": len(rows),
            "exit_code": 0 if summary["failed"] == 0 else 1,
        },
        "cases": rows,
        "result_summary": summary,
        "provenance": {
            "producer": "dsh (DeepSeek Harness) on behalf of Xinghua Zhao",
            "source_revision": commit,
            "harness_digest_algorithm": "sha-256",
            "harness_digest": sha_file(os.path.join(ROOT, "tools", "run_checks.py")),
        },
        "limitations": [
            "Single platform measured (Windows / CPython 3.13); macOS and Linux not run.",
            "No human third-party replication covers this revision; the only human external receipt covers an older version.",
            "External AI review receipt not received at the time of writing (NV).",
            "GitHub web page reachability could not be tested from the producing host (network layer blocked HTTP); verified via API and anonymous clone instead.",
            "This record asserts what the producer ran; it is not proof that the harness is trustworthy or the suite complete.",
        ],
    }
    return rec


def _ver(name):
    try:
        import importlib.metadata as md
        return md.version(name)
    except Exception:
        return "unknown"


def check(path):
    rec = json.load(open(path, encoding="utf-8"))
    need = ["schema_version", "record_id", "subject", "test_suite", "implementation",
            "environment", "run", "cases", "result_summary", "provenance"]
    missing = [k for k in need if k not in rec]
    bad_status = [c["case_id"] for c in rec.get("cases", [])
                  if c.get("status") not in ("pass", "fail", "skip", "error", "not-run")]
    ok = not missing and not bad_status and bool(rec.get("limitations"))
    print("RESULTS.json %s; missing=%s bad_case_status=%s limitations=%d"
          % ("OK" if ok else "FAIL", missing or "none", bad_status or "none",
             len(rec.get("limitations") or [])))
    return 0 if ok else 1


def main():
    p = os.path.join(ROOT, "RESULTS.json")
    if "--check" in sys.argv:
        return check(p)
    rec = build()
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("RESULTS.json written: run=%s cases=%d passed=%d failed=%d"
          % (rec["run"]["status"], len(rec["cases"]),
             rec["result_summary"]["passed"], rec["result_summary"]["failed"]))
    return 0 if rec["run"]["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
