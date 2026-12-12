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
        "comments": [],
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


def _v(inst, sch, path, errs):
    """Subset of JSON Schema 2020-12 sufficient for SUITE-SCHEMA.json (no external deps)."""
    if sch is True or sch == {}:
        return
    t = sch.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = False
        for tt in types:
            if tt == "object" and isinstance(inst, dict):
                ok = True
            elif tt == "array" and isinstance(inst, list):
                ok = True
            elif tt == "string" and isinstance(inst, str):
                ok = True
            elif tt == "integer" and isinstance(inst, int) and not isinstance(inst, bool):
                ok = True
            elif tt == "null" and inst is None:
                ok = True
        if not ok:
            errs.append("%s: type %s expected, got %s" % (path, t, type(inst).__name__))
            return
    if "const" in sch and inst != sch["const"]:
        errs.append("%s: const %r expected" % (path, sch["const"]))
    if "enum" in sch and inst not in sch["enum"]:
        errs.append("%s: %r not in %r" % (path, inst, sch["enum"]))
    if isinstance(inst, str):
        if "minLength" in sch and len(inst) < sch["minLength"]:
            errs.append("%s: shorter than %d" % (path, sch["minLength"]))
        if "pattern" in sch:
            import re
            if not re.search(sch["pattern"], inst):
                errs.append("%s: does not match %s" % (path, sch["pattern"]))
    if isinstance(inst, dict):
        for k in sch.get("required", []):
            if k not in inst:
                errs.append("%s: missing %s" % (path, k))
        for k, sub in (sch.get("properties") or {}).items():
            if k in inst:
                _v(inst[k], sub, path + "." + k, errs)
    if isinstance(inst, list):
        if "minItems" in sch and len(inst) < sch["minItems"]:
            errs.append("%s: fewer than %d items" % (path, sch["minItems"]))
        if "items" in sch:
            for i, it in enumerate(inst):
                _v(it, sch["items"], "%s[%d]" % (path, i), errs)


def check(path):
    rec = json.load(open(path, encoding="utf-8"))
    schema_path = os.path.join(ROOT, "SUITE-SCHEMA.json")
    errs = []
    if os.path.exists(schema_path):
        schema = json.load(open(schema_path, encoding="utf-8"))
        _v(rec, schema, "$", errs)
    else:
        errs.append("SUITE-SCHEMA.json missing")
    print("RESULTS.json %s (schema=%s, errors=%d)"
          % ("OK" if not errs else "FAIL", os.path.basename(schema_path), len(errs)))
    for e in errs[:10]:
        print("  -", e)
    return 0 if not errs else 1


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
