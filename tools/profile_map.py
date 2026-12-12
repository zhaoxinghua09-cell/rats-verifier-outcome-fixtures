"""Map RESULTS.json (draft-watts profile shape) onto an in-toto Statement v1.

Why: the record we emit follows one emerging profile; the supply-chain world around it speaks
in-toto. Rather than claim "compatible", this tool emits the mapping and reports which fields
have no home, so a reader can see what survives a format change and what does not.

Sources (fetched 2026-12-13):
  in-toto Statement v1 / test-result predicate:
    https://github.com/in-toto/attestation/blob/main/spec/README.md
  draft-watts-protocol-test-evidence-profile-00 §4 (the shape RESULTS.json follows):
    https://www.ietf.org/archive/id/draft-watts-protocol-test-evidence-profile-00.html

Deterministic: same RESULTS.json in, same bytes out.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(ROOT, "RESULTS.json")
OUT = os.path.join(ROOT, "RESULTS-in-toto.json")

PREDICATE = "https://in-toto.io/attestation/test-result/v0.1"


def mapping(rec):
    env = rec.get("environment") or {}
    prov = rec.get("provenance") or {}
    config = [
        {"name": "runtime", "value": str(env.get("runtime", ""))},
        {"name": "platform", "value": str(env.get("platform", ""))},
        {"name": "source_revision", "value": str(prov.get("source_revision") or "unknown")},
    ]
    deps = env.get("dependencies") or {}
    for name, ver in sorted(deps.items()):
        config.append({"name": "dependency:" + name, "value": str(ver)})

    stmt = {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{
            "name": rec["subject"]["name"],
            "digest": {"sha256": rec["subject"]["digest"]},
        }],
        "predicateType": PREDICATE,
        "predicate": {
            "result": "PASS" if rec["run"]["status"] == "passed" else "FAIL",
            "configuration": config,
            "url": "",
            "passed": rec["result_summary"]["passed"],
            "failed": rec["result_summary"]["failed"],
            "skipped": rec["result_summary"]["skipped"],
            "cases": [{"case_id": c["case_id"], "status": c["status"]} for c in rec["cases"]],
            "limitations": rec.get("limitations") or [],
        },
    }
    return stmt


def coverage(rec):
    """Which draft-watts fields survive the mapping, and which have no in-toto home."""
    rows = [
        ("schema_version", "no home; the predicateType encodes the format version", "dropped"),
        ("record_id", "no home; consumers key on the statement digest", "dropped"),
        ("subject.digest", "statement.subject[0].digest.sha256", "kept"),
        ("test_suite.digest", "predicate.configuration (harness provenance)", "partial"),
        ("implementation.digest", "predicate.configuration (implementation)", "partial"),
        ("environment", "predicate.configuration[]", "kept"),
        ("run.status", "predicate.result", "kept"),
        ("run.exit_code", "no home in test-result v0.1", "dropped"),
        ("cases[]", "predicate.cases[] (extension member)", "partial"),
        ("result_summary", "predicate.passed/failed/skipped (extension members)", "partial"),
        ("provenance.source_revision", "predicate.configuration", "kept"),
        ("limitations", "predicate.limitations (extension member)", "partial"),
    ]
    return rows


def main():
    rec = json.load(open(RESULT, encoding="utf-8"))
    stmt = mapping(rec)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(stmt, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", os.path.basename(OUT), "subject", stmt["subject"][0]["digest"]["sha256"][:16])
    print("\n%-26s %-58s %s" % ("draft-watts field", "in-toto home", "status"))
    for f, home, st in coverage(rec):
        print("%-26s %-58s %s" % (f, home, st))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
