"""Build the review package: one zip that an outsider can run without cloning anything.

What this is for: draft-elekula asked for the fixtures, the CBOR map and paired tests. This script
assembles exactly those plus the documents that explain them, and writes a RUN-ME-FIRST.md that
lists the commands and the output lines to expect. Nothing in the package reaches the network, and
nothing in it needs anything beyond Python 3.10+ and `cbor2`.

    python tools/build_package.py            -> dist/rats-verifier-outcome-<version>.zip
    python tools/build_package.py --check    -> also verify the zip it just wrote, by extracting
                                               it to a temp dir and running the checks there

Reproducible in content, not necessarily in bytes: fixed timestamps and sorted order mean two
builds of the same commit contain the same files with the same per-file hashes, and the
SHA256SUMS inside them is byte-identical. The archive's own hash can still differ between
machines, because deflate output is implementation-dependent — measured on 2026-12-01: one
commit (00938ed) produced 68 443 bytes of the same content on Windows/Python 3.12 and on
Linux/Python 3.12, zipped to two different archive hashes (ddd49fb7... vs 2d93db31...).
Identity therefore rests on SHA256SUMS and the per-file hashes, not on the zip's hash.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')

VERSION_FILE = os.path.join(ROOT, 'VERSION')

# every module the suite imports has to be inside the archive, or it is not self-contained
REQUIRED_TOOLS = ('rp_decide', 'rp_decide_spec', 'read_json_view', 'ear_map',
                  'encoding_parity', 'run_checks', 'build_paired', 'build_registry',
                  'differential', 'verify_submission', 'fuzz_mutate', 'kill_rules',
                  'zip_path_lint', 'test_zip_lint')

INCLUDE = [
    'VERSION', 'LICENSE', 'README.md',
    'NOTE-verifier-behaviour.md', 'STRUCTURES-json-cbor.md', 'EAR-MAPPING.md',
    'CONFORMANCE.md', 'THREAT-MODEL.md', 'LAYERS.md', 'one-pager.html',
    'cases/case-A1.cbor', 'cases/case-A1.json',
    'cases/case-A2.cbor', 'cases/case-A2.json',
    'cases/case-B1.cbor', 'cases/case-B1.json',
    'cases/MANIFEST.sha256', 'cases/REGISTRY.json', 'cases/index.json',
    'tests/paired.json', 'tests/expected.json', 'tests/ear_expected.json',
    'tests/ear_boundary.json', 'tests/adversarial/_inline.json',
    'tools/rp_decide.py', 'tools/rp_decide_spec.py', 'tools/read_json_view.py',
    'tools/ear_map.py', 'tools/encoding_parity.py', 'tools/run_checks.py',
    'tools/build_paired.py', 'tools/build_registry.py', 'tools/differential.py',
    'tools/verify_submission.py', 'tools/fuzz_mutate.py', 'tools/kill_rules.py',
    'tools/cddl_lint.py', 'tools/build_conforming.py', 'tools/error_map.py',
    'CDDL-CONFORMANCE.md', 'ERROR-CODES.md',
    'cases/conforming/A1c.cbor', 'cases/conforming/A1c.json',
    'cases/conforming/B1c.cbor', 'cases/conforming/B1c.json',
    'cases/conforming/A2_omit_7.cbor', 'cases/conforming/A2_omit_7.json',
    'cases/conforming/A2_null_7.cbor', 'cases/conforming/A2_null_7.json',
    'tests/build_ear_boundary.py',
    'tools/zip_path_lint.py', 'tools/test_zip_lint.py',
]

RUN_ME_FIRST = """# Run me first

Three commands. Nothing here touches the network, and nothing needs anything beyond Python 3.10+
and one wheel.

```bash
python -m pip install --only-binary :all: "cbor2==6.3.0"   # the only dependency
python tools/run_checks.py                                  # the whole suite
python tools/encoding_parity.py                              # the JSON view vs the CBOR bytes
```

Expected output of `python tools/run_checks.py`, last lines:

```
registry OK (21 objects, 16 malformed, 0 admit)
rule matrix OK (14 rules all exercised, 2 of them load-bearing against admission)
paired tests OK (7 pairs, CBOR == JSON view == stated decision)
conformance table OK (21 objects listed, table == registry)
cddl lint OK (2 conforming twins pass, 2 status-3 encodings rejected by the CDDL itself, 3 legacy fixtures flagged)

ALL CHECKS PASS
```

One of those checks is newer than the rest and exists because of a specific letter: the
draft's author read three of our fixtures against Appendix B and found four type violations
that all our other checks had passed. `CDDL-CONFORMANCE.md` is the response; `tools/cddl_lint.py`
is the check.

## What is in here, and what each file answers

| file | the question it answers |
|---|---|
| `cases/case-A1.cbor` | what does a *decided refusal* look like on the wire? (381 bytes, status 2) |
| `cases/case-A2.cbor` | what does *no verdict* look like? (347 bytes, status 3) |
| `cases/case-B1.cbor` | what does a *protocol error that asserts nothing* look like? (37 bytes, code 1) |
| `cases/conforming/` | the same three stories with Appendix-B types, plus the two encodings of status 3 that the CDDL itself rejects |
| `cases/*.json` | the same objects, readable without a CBOR tool; conventions are documented and tested |
| `tests/paired.json` | the same object in both forms with the decision it must produce — seven pairs |
| `STRUCTURES-json-cbor.md` | field by field: which label, which type, which is required, and why |
| `NOTE-verifier-behaviour.md` | the behaviour, in prose, one page |
| `EAR-MAPPING.md` | if you emit EAR, what this surface does with it (including the `127` question) |
| `CONFORMANCE.md` | how to disagree in writing: a seven-case submission and a mechanical checker |
| `THREAT-MODEL.md` | what this code is, what it is not, and which static-analysis findings were accepted and why |
| `cases/REGISTRY.json` | 21 objects with size, SHA-256, expected decision, layer and one line of why |

## Check a fixture yourself, without trusting our registry

```bash
python tools/rp_decide.py cases/case-A1.cbor     # prints the decision and the reason
sha256sum cases/case-A1.cbor                     # compare with cases/MANIFEST.sha256
```

If you get a different decision, that is the interesting case: open an issue with the object, the
decision you expected, and the rule you think applies. `CONFORMANCE.md` describes the format we
will accept, and `tools/verify_submission.py` will tell you whether your submission is
well-formed before you send it.
"""


def _sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()  # NOSONAR


def collect(version):
    files = list(INCLUDE)
    for sub in ('tests/ear', 'tests/submissions'):
        d = os.path.join(ROOT, sub)
        if os.path.isdir(d):
            for name in sorted(os.listdir(d)):
                files.append(sub + '/' + name)
    for name in sorted(os.listdir(os.path.join(ROOT, 'tests', 'adversarial'))):
        if name.endswith('.cbor'):
            files.append('tests/adversarial/' + name)

    missing = [f for f in files if not os.path.isfile(os.path.join(ROOT, f))]
    if missing:
        raise SystemExit('package would be incomplete, missing:\n  ' + '\n  '.join(missing))
    shipped = {os.path.splitext(os.path.basename(f))[0] for f in files
               if f.endswith('.py')}
    absent = [m for m in REQUIRED_TOOLS if m not in shipped]
    if absent:
        raise SystemExit('suite imports modules that would not ship: ' + ', '.join(absent))
    # The include list is hand-written and has drifted twice (69-of-82, then a missing
    # tool). Instead of trusting the list, compare it with the directory it describes:
    # any module present in tools/ but absent from the archive stops the build — unless it
    # is listed below as a build-time or network-bound dev tool, none of which the offline
    # suite imports. Default for a new module is therefore "must ship", not "forgotten".
    DEV_ONLY = {
        'build_package',        # this script
        'build_submissions',    # prepares submission material, not run by run_checks
        'negctl',               # negative-control harness for our own experiments
        'xcheck_python_ear',    # compares against an external implementation, needs the net
        'xcheck_sentence',      # ditto
    }
    on_disk = {f[:-3] for f in os.listdir(os.path.join(ROOT, 'tools'))
               if f.endswith('.py') and f != '__init__.py'}
    unshipped = sorted(on_disk - shipped - DEV_ONLY)
    if unshipped:
        raise SystemExit('modules on disk but not in the package (add to INCLUDE): '
                         + ', '.join(unshipped))
    return files


def build(version, files):
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, 'rats-verifier-outcome-v%s.zip' % version)

    members = {}
    for rel in files:
        with open(os.path.join(ROOT, rel), 'rb') as f:
            members[rel] = f.read()
    members['RUN-ME-FIRST.md'] = RUN_ME_FIRST.encode('utf-8')

    sums = ''.join('%s  %s\n' % (hashlib.sha256(members[k]).hexdigest(), k) for k in sorted(members))
    members['SHA256SUMS'] = sums.encode('utf-8')

    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, members[name])

    print('wrote %s  (%d files, %d bytes)' % (out, len(members), os.path.getsize(out)))
    print('sha256 %s' % _sha256(out))
    return out


def check(zip_path):
    tmp = tempfile.mkdtemp(prefix='pkgcheck-')
    try:
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            z.extractall(tmp)
        if 'RUN-ME-FIRST.md' not in names:
            return 1, 'RUN-ME-FIRST.md missing from the archive'

        # 1. every file's recorded hash must match the bytes in the archive
        bad = []
        for line in open(os.path.join(tmp, 'SHA256SUMS'), encoding='utf-8'):
            want, name = line.split('  ', 1)
            got = _sha256(os.path.join(tmp, name.strip()))
            if want != got:
                bad.append(name.strip())
        if bad:
            return 1, 'hash mismatch: ' + ', '.join(bad)

        # 2. the suite must pass from a fresh extraction, with only the archive on disk
        env = dict(os.environ, PYTHONIOENCODING='utf-8')
        r = subprocess.run([sys.executable, os.path.join('tools', 'run_checks.py')],
                           cwd=tmp, capture_output=True, text=True, env=env)
        tail = (r.stdout or '').strip().splitlines()[-6:]
        if r.returncode != 0 or 'ALL CHECKS PASS' not in (r.stdout or ''):
            return 1, 'suite failed inside the extracted package:\n' + '\n'.join(tail)
        return 0, 'extracted package passes on its own:\n' + '\n'.join(tail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    version = open(VERSION_FILE, encoding='utf-8').read().strip()
    files = collect(version)
    out = build(version, files)
    if args.check:
        rc, msg = check(out)
        print(msg)
        return rc
    return 0


if __name__ == '__main__':
    sys.exit(main())
