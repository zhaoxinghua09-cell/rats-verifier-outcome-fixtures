# -*- coding: utf-8 -*-
"""make_sums.py — regenerate / verify the per-file SHA256SUMS.

Why this exists: SHA256SUMS was the one file in this bundle that nothing rebuilt and nothing
checked. A reader who unpacked the archive, edited one fixture and re-packed it got an archive
whose SHA256SUMS still described the old bytes — the only way to notice was the whole-archive
hash, which tells you "something changed" and not "which line". Red-team finding A1.

Usage:
    python tools/make_sums.py            # rewrite SHA256SUMS in place
    python tools/make_sums.py --check    # exit 1 if SHA256SUMS does not match the tree

Rules: sorted by path, LF, two spaces between hash and name, greedy skip of SHA256SUMS itself,
.git, __pycache__ and archives — so the file is a pure function of the tracked bytes.
"""
import hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '__pycache__', '.pytest_cache', 'dist', '.github'}
SKIP_FILES = {'SHA256SUMS', 'build_package_out.txt',
              # repo-only metadata: it is not shipped in the release archive, so a SUMS line
              # for it would be a claim about a file the reader of the archive does not have.
              # The repo therefore produces exactly the same SUMS as the archive does.
              'COMPETITORS.md', 'FINDINGS.md', 'OBJECTIVES.md', 'OBJECTIONS.md',
              'AUTHOR-WORDING.md', 'TIERS.md', '.gitignore',
              'build_submissions.py', 'negctl.py', 'xcheck_python_ear.py', 'xcheck_sentence.py'}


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


def compute():
    return [("%s  %s" % (hashlib.sha256(open(full, 'rb').read()).hexdigest(), rel))  # NOSONAR
            for rel, full in collect()]


def main(argv):
    lines = compute()
    path = os.path.join(ROOT, 'SHA256SUMS')
    text = "\n".join(lines) + "\n"
    if '--check' in argv:
        have = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if have != text:
            want = set(have.splitlines())
            got = set(lines)
            miss = sorted(got - want)[:3]
            extra = sorted(want - got)[:3]
            print("SHA256SUMS DRIFT (%d lines on disk, %d in tree)" % (len(want), len(got)))
            for m in miss:
                print("  missing/stale:", m)
            for e in extra:
                print("  not in tree:", e)
            return 1
        print("SHA256SUMS OK (%d files)" % len(lines))
        return 0
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    print("SHA256SUMS written (%d files)" % len(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
