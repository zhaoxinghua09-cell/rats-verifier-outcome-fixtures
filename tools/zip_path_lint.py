# -*- coding: utf-8 -*-
"""zip_path_lint — archive entry-name guard. Reads raw bytes via the EOCD, never via zipfile.

Why bypass zipfile: CPython 3.12's ZipInfo silently rewrites ``\\`` to ``/`` in **both**
directions, so a check built on namelist() is blind to the very defect it exists to catch
(measured 2026-12-02: two backslash entries in the bytes, zero reported).

Why locate the central directory: searching the whole file for ``PK\\x01\\x02`` mistakes
the same bytes inside compressed data for a directory record and produces false positives
(a clean archive whose "entry name" comes back as binary noise).

Why it exists: a third-party blind runner unpacked one of our kits on Linux and got
``FileNotFoundError`` because an entry was stored as ``vectors\\vectors.json`` — the content
was byte-perfect, the entry name was not. Every byte right, every path wrong.

Usage:
    python zip_path_lint.py <a.zip> [<b.zip> ...]
    python zip_path_lint.py --rewrite <a.zip>    # writes <a>-posix.zip, byte-stable across runs

Exit codes: 0 = every archive clean, 1 = at least one FAIL, 2 = usage,
3 = at least one BLOCKED (the directory could not be read — that is not a pass).
"""
import struct
import sys
import os
import zipfile
import collections

EOCD = b"PK\x05\x06"
CD = b"PK\x01\x02"


def cd_entries(path):
    """Return entry names located from the EOCD; raise ValueError if unreadable."""
    data = open(path, "rb").read()  # NOSONAR - local file named by the operator, read-only
    pos = data.rfind(EOCD)
    if pos < 0:
        raise ValueError("no EOCD, not a zip")
    total, cd_size, cd_off = struct.unpack("<HII", data[pos + 10:pos + 20])
    if cd_off == 0xFFFFFFFF or total == 0xFFFF:
        raise ValueError("zip64, not supported here")
    names = []
    i = cd_off
    for _ in range(total):
        if data[i:i + 4] != CD:
            raise ValueError("central directory signature mismatch at offset %d" % i)
        nlen, elen, clen = struct.unpack("<HHH", data[i + 28:i + 34])
        names.append(data[i + 46:i + 46 + nlen].decode("utf-8", "replace"))
        i += 46 + nlen + elen + clen
    if i != cd_off + cd_size:
        raise ValueError("central directory length disagrees with EOCD (%d vs %d)" % (i, cd_off + cd_size))
    return names


def raw_names(path):
    """Backwards-compatible alias: (central-directory names, same)."""
    names = cd_entries(path)
    return names, names


def lint(path, rewrite=False, quiet=False):
    try:
        names = cd_entries(path)
    except Exception as e:
        print("=" * 78)
        print("archive :", os.path.basename(path))
        print("verdict : BLOCKED —", type(e).__name__, str(e)[:80], "(unreadable is not clean)")
        return None
    bad = [n for n in names if "\\" in n]
    flat = collections.Counter(n.split("\\")[-1] for n in bad)
    collisions = {k: v for k, v in flat.items() if v > 1}
    if not quiet:
        print("=" * 78)
        print("archive :", os.path.basename(path))
        print("entries :", len(names), "| size:", os.path.getsize(path), "B")
        print("backslash entries :", len(bad))
        for n in bad[:8]:
            print("   ", n)
        if len(bad) > 8:
            print("    ...")
        print("flat-name collisions on POSIX :", dict(collisions) or "none")
        print("verdict :", "PASS" if not bad and not collisions else "FAIL",
              "—" + (" clean unpack on POSIX" if not bad and not collisions else " breaks on POSIX"))
    if rewrite and bad:
        out = (path[:-4] if path.lower().endswith(".zip") else path) + "-posix.zip"
        with zipfile.ZipFile(path) as zin, \
             zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
            # Deterministic: sorted entry names and a fixed timestamp, so two runs on the
            # same input produce byte-identical output (the old code stamped the current
            # time, which made every rewrite differ).
            for it in sorted(zin.infolist(), key=lambda i: i.filename):
                fixed = zipfile.ZipInfo(it.filename.replace("\\", "/"), date_time=(1980, 1, 1, 0, 0, 0))
                fixed.compress_type = zipfile.ZIP_DEFLATED
                fixed.external_attr = 0o600 << 16
                fixed.create_system = 3
                zout.writestr(fixed, zin.read(it.filename))
        print("rewritten ->", out)
    return not bad and not collisions


def main(argv):
    rewrite = "--rewrite" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    res = [lint(p, rewrite=rewrite) for p in paths]
    print()
    if any(r is None for r in res):
        print("SOME ARCHIVES BLOCKED")
        return 3
    print("ALL ARCHIVES PASS" if all(res) else "SOME ARCHIVES FAIL")
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
