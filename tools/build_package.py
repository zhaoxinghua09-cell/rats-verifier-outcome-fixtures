# -*- coding: utf-8 -*-
"""build_package.py — reproducible release archive.

The number quoted in letters is the SHA-256 of the .zip itself, so the archive has to be
byte-reproducible for a reader to check it. This script fixes everything that otherwise
varies between runs: entry order (sorted), timestamps (1980-01-01), permissions, and
compression level. Building the same tree twice yields the same bytes.

But the container hash is only reproducible on the *same* deflate implementation: zlib
versions differ in compressed output for identical input (F-1204-01, reported by an
unrelated runner on zlib 1.3). The archive therefore also reports an entry digest, computed
by tools/entrylist_digest.py over names, CRCs, sizes, timestamps and attributes — a value
no compressor owns.

Usage:
    python tools/build_package.py --out ../rats-verifier-outcome-v<ver>.zip
    python tools/build_package.py --out ... --store     # ZIP_STORED: container hash travels
Prints the SHA-256 of the archive, the entry digest, and the zlib version that produced it.
The per-file SHA256SUMS is a tracked file; this tool only builds the archive.
"""
import hashlib, os, sys, zipfile, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '__pycache__', '.pytest_cache', 'dist'}
SKIP_FILES = {'build_package_out.txt'}

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from entrylist_digest import entry_digest
except Exception:  # keep the builder usable if the helper is missing
    entry_digest = None

# One list, not two. make_sums.py decides what a reader of the archive is promised; the
# builder packs exactly that set. Before v7.6.3 these were two independent skip lists: the
# archive carried 103 files while SHA256SUMS described 91, so twelve bytes a reader holds
# were covered by no line and the "same clone, same package" claim was false.
try:
    from make_sums import SKIP_DIRS as SUMS_SKIP_DIRS, SKIP_FILES as SUMS_SKIP_FILES
except Exception:
    SUMS_SKIP_DIRS, SUMS_SKIP_FILES = set(), set()
SKIP_DIRS |= SUMS_SKIP_DIRS
SKIP_FILES |= SUMS_SKIP_FILES
# The manifest travels with the archive, so the reader can verify every other member.
# It cannot list itself, so exactly one name is packed and not described.
SKIP_FILES.discard('SHA256SUMS')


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


def build(out, store=False):
    if os.path.exists(out):
        os.remove(out)
    method = zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED
    fs = zipfile.ZipFile(out, 'w', method, compresslevel=None if store else 9)
    try:
        for rel, full in collect():
            zi = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = method
            zi.external_attr = 0o644 << 16
            zi.create_system = 3
            with open(full, 'rb') as fh:
                fs.writestr(zi, fh.read())
    finally:
        fs.close()
    h = hashlib.sha256(open(out, 'rb').read()).hexdigest()
    print('archive :', out)
    print('entries :', len(collect()))
    print('bytes   :', os.path.getsize(out))
    print('method  :', 'ZIP_STORED' if store else 'ZIP_DEFLATED')
    print('zlib    :', zlib.ZLIB_VERSION, zlib.ZLIB_RUNTIME_VERSION)
    print('sha256  :', h)
    if entry_digest:
        n, dig, _ = entry_digest(out)
        print('entry_digest:', dig, '(entries %d)' % n)
    return h


if __name__ == '__main__':
    out = None
    for i, a in enumerate(sys.argv):
        if a == '--out':
            out = sys.argv[i + 1]
    if not out:
        print(__doc__)
        sys.exit(2)
    build(out, store='--store' in sys.argv)
