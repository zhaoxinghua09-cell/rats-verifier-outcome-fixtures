#!/usr/bin/env python3
"""Test a proposed normative sentence against the seven paired objects.

    python tools/xcheck_sentence.py

The sentence under test (Kayode Elekula, 2026-11-30, private mail, quoted with permission):

  "For each appraisal request, the Verifier MUST return either a signed Attestation Result under
   Section 9.3 or a Section 14 protocol Error when it cannot produce such result; a missing or
   incomplete response is treated by the Relying Party as a transport failure."

Three buckets are all the sentence distinguishes:
  A. a signed Attestation Result under 9.3
  B. a Section 14 protocol Error
  C. neither -> transport failure (retry)

This repository's seven objects are classified into those buckets here, by hand, with the reason
stated, because the point is not to score the sentence but to find where it is silent.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# classification of each paired object into the sentence's buckets, with the reason.
# "both" is not a bucket the sentence has — that is the finding, not a scoring artefact.
CLASS = {
    "case-A1": ("A", "signed Attestation Result, status 2 (non-affirming)"),
    "case-A2": ("A", "signed Attestation Result, status 3 (not assessed)"),
    "case-B1": ("B", "Section 14 protocol Error, error-code 1"),
    "mixed status+error": ("both", "one object carrying a status and an error at once"),
    "string status": ("invalid-A", "signed, but the status is a string not an integer"),
    "decided refusal, null authorization digest": ("invalid-A", "signed, but a required digest is null"),
    "text says approved, code says failed": ("invalid-A", "signed, but the prose and the code disagree"),
}


def main():
    pairs = json.load(open(os.path.join(ROOT, "tests", "paired.json"), encoding="utf-8"))["pairs"]
    covered = silent = 0
    print(f"{'object':46} {'bucket':10} {'our decision':24} why")
    print("-" * 118)
    for p in pairs:
        bucket, why = CLASS[p["id"]]
        if bucket in ("A", "B"):
            covered += 1
            note = ""
        else:
            silent += 1
            note = "  <-- the sentence has no instruction for this"
        print(f"{p['id']:46} {bucket:10} {p['decision']:24} {why}{note}")

    print(f"\ncovered by the sentence as written: {covered}/{len(pairs)}")
    print(f"objects the sentence does not reach:  {silent}/{len(pairs)}")
    print("\nThe four un-covered objects are all signed objects that fail 9.3. Under the sentence as")
    print("written they fall outside A and outside B, which leaves only C: a relying party that reads")
    print("it literally would treat a malformed but signed result as a transport failure and retry it,")
    print("where this repository refuses or halts. Silence has a default direction, and that is the")
    print("finding, not the score.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
