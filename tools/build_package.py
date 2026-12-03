# -*- coding: utf-8 -*-
"""build_package.py — reproducible release archive.

The number quoted in letters is the SHA-256 of the .zip itself, so the archive has to be
byte-reproducible for a reader to check it. This script fixes everything that otherwise
varies between runs: entry order (sorted), timestamps (1980-01-01), permissions, and
compression level. Building the same tree twice yields the same bytes.

Usage:
    python tools/build_package.py --out ../rats-verifier-outcome-v<ver>.zip
Prints the SHA-256 of the archive and writes SHA256SUMS inside it is NOT done here; the
per-file SHA256SUMS is a tracked file, this tool only builds the archive.
"""
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '__pycache__', '.pytest_cache', 'dist'}
SKIP_FILES = {'build_package_out.txt'}


def collect():
    items = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if fn in SKIP_FILES or fn.endswith(('.pyc', '.zip')):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace(os.sep, '/')
            items.append((rel, full))
    items.sort(key=lambda kv: kv[0])
    return items


def build(out):
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel, full in collect():
            zi = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zi.create_system = 3
            with open(full, 'rb') as fh:
                z.writestr(zi, fh.read())
    h = hashlib.sha256(open(out, 'rb').read()).hexdigest()
    print('archive :', out)
    print('entries :', len(collect()))
    print('bytes   :', os.path.getsize(out))
    print('sha256  :', h)
    return h


if __name__ == '__main__':
    out = None
    for i, a in enumerate(sys.argv):
        if a == '--out':
            out = sys.argv[i + 1]
    if not out:
        print(__doc__)
        sys.exit(2)
    build(out)
