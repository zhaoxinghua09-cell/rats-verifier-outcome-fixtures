# -*- coding: utf-8 -*-
"""entrylist_digest.py — a fingerprint of the archive's contents that no compressor owns.

Why this exists: step 5 of the outsider kit used to compare the container sha256 of a
rebuild. That value depends on the deflate implementation — an unrelated runner on zlib 1.3
produced identical entries, identical CRCs, identical timestamps, attributes and
creator/extractor versions, and still got a different archive hash (95,794 B / f29ce402...
against 96,299 B / d7cdb3bb...). The content agreed; the compressed streams did not.

Algorithm (stable; do not reorder fields):
    one line per member, TAB-separated:
        name  crc32 (8 lowercase hex)  uncompressed size  mtime (YYYY-MM-DDTHH:MM:SS)
        external attributes (8 hex)
    rows sorted bytewise, joined with LF, plus one trailing LF, encoded UTF-8, sha256.
Compression method, compressed size and deflate output are excluded on purpose.

Usage:
    python tools/entrylist_digest.py PATH_TO_ARCHIVE.zip
    python tools/entrylist_digest.py PATH_TO_ARCHIVE.zip --list
"""
import hashlib
import sys
import zipfile


def rows(path):
    z = zipfile.ZipFile(path)
    out = []
    for zi in z.infolist():
        y, mo, d, h, mi, s = zi.date_time
        out.append("%s\t%08x\t%d\t%04d-%02d-%02dT%02d:%02d:%02d\t%08x" % (
            zi.filename, zi.CRC & 0xFFFFFFFF, zi.file_size, y, mo, d, h, mi, s, zi.external_attr))
    return sorted(out)


def entry_digest(path):
    body = ("\n".join(rows(path)) + "\n").encode("utf-8")
    return len(rows(path)), hashlib.sha256(body).hexdigest(), body


def main(argv):
    if len(argv) < 2:
        print("usage: python tools/entrylist_digest.py PATH_TO_ARCHIVE.zip [--list]")
        return 2
    n, dig, body = entry_digest(argv[1])
    print("entries          :", n)
    print("entry_digest     :", dig)
    if "--list" in argv[2:]:
        print()
        print(body.decode("utf-8"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
