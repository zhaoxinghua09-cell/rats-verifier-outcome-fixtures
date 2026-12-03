#!/usr/bin/env python3
"""Entry-list digest: a compressor-independent fingerprint of a package.

Why this exists
---------------
Step 5 of the outsider kit asked for a rebuild and compared the *container*
sha256. That value depends on the deflate implementation: an unrelated runner
on zlib 1.3 produced identical entries, identical CRCs, identical timestamps,
attributes and creator/extractor versions, and still got a different archive
hash (95,794 B vs 96,299 B, f29ce402... vs d7cdb3bb...). The content agreed;
only the compressed streams differed.

So: hash the entry list, not the container.

Algorithm (must stay stable)
----------------------------
One line per member, fields joined by TAB, in this order:

    name  crc32(8 lowercase hex)  uncompressed_size  mtime(YYYY-MM-DDTHH:MM:SS)  external_attr(8 hex)

Rows sorted bytewise, joined with "\\n", plus one trailing "\\n", encoded UTF-8,
sha256. Compression method, compressed size and the deflate output are
deliberately excluded.

Usage
-----
    python tools/entrylist_digest.py PATH_TO_PACKAGE.zip
    python tools/entrylist_digest.py PATH_TO_PACKAGE.zip --list   # print rows too
"""
import hashlib
import sys
import zipfile


def rows(zpath):
    z = zipfile.ZipFile(zpath)
    out = []
    for zi in z.infolist():
        y, mo, d, h, mi, s = zi.date_time
        out.append(
            f"{zi.filename}\t{zi.CRC & 0xFFFFFFFF:08x}\t{zi.file_size}\t"
            f"{y:04d}-{mo:02d}-{d:02d}T{h:02d}:{mi:02d}:{s:02d}\t{zi.external_attr:08x}"
        )
    return sorted(out)


def digest(zpath):
    body = ("\n".join(rows(zpath)) + "\n").encode("utf-8")
    return len(rows(zpath)), hashlib.sha256(body).hexdigest(), body


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[0])
        return 2
    n, dig, body = digest(argv[1])
    print(f"entries           {n}")
    print(f"entrylist_sha256  {dig}")
    if "--list" in argv[2:]:
        print()
        print(body.decode("utf-8"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
