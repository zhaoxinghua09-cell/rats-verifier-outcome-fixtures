# Threat model, and why the static-analysis suppressions are decisions

This repository is scanned by SonarCloud, and the `SonarCloud Code Analysis` check is part of what
an outsider sees on a commit. It is green only because every finding was read, then either fixed in
code or accepted in writing. There is no blanket `# NOSONAR` and no rule switched off at project
level.

## What this code is

A handful of Python scripts that a human runs on their own machine, against files they name on the
command line or fixtures that ship in the repository. They read bytes, decode CBOR/JSON, and print
one line. They do not listen on a socket, do not authenticate anyone, do not write outside the
repository, and never execute input.

The trust boundary is therefore **operator → local filesystem**. There is no untrusted remote party
in this design, which is why the taint findings below are classified as accepted rather than
silently patched.

## Findings and their disposition

| rule | where | what the scanner says | disposition |
|---|---|---|---|
| `pythonsecurity:S2083` | `tools/run_checks.py:13`, `:105` | a path derived from file content reaches `open()` | **Accepted.** The content is `cases/REGISTRY.json` and the EAR expectation table, both produced and re-verified by this same suite; a tampered registry fails the run. |
| `pythonsecurity:S2083` | `tools/rp_decide.py:31` | same, on a path read from the decoded object | **Accepted.** The same code path the suite already exercises on 25 objects. |
| `pythonsecurity:S6549` | `tools/run_checks.py:185`, `:187` | filesystem oracle via file content | **Accepted.** This *is* the check: it stat()s the files the registry names and compares size and SHA-256. A tool whose job is to compare recorded hashes must touch the filesystem. |
| `pythonsecurity:S8707` | `tools/rp_decide.py:31`, `rp_decide_spec.py:147`, `verify_submission.py:24`, `ear_map.py:114` | path traversal via command-line argument | **Accepted, by design.** Taking a file path is the interface, spelled out in every usage line: `python tools/rp_decide.py cases/case-A2.cbor`. Whoever passes the path could have opened it directly. |
| `githubactions:S8544` | `.github/workflows/checks.yml` | dependency installed without a locked version | **Fixed.** `cbor2==6.3.0`, the version this suite was verified against locally on 2026-11-30. |
| `githubactions:S8541` | `.github/workflows/checks.yml` | `--only-binary :all:` missing | **Fixed.** Source distributions can run setup code; the install step now refuses them. |

Each accepted item carries an inline `# NOSONAR` with the reason beside it, so an auditor can read
every suppression in one pass instead of trusting a dashboard:

```bash
grep -rn "NOSONAR" tools/
```

## What would change this disposition

If any of these scripts ever accepted a path from a remote peer, served a request, or ran with more
privileges than the operator already has, every `S2083`/`S8707` item above becomes a real
vulnerability and must be fixed rather than accepted. Two of the findings would disappear if the
loaders accepted only repository-relative paths; that was considered and rejected, because
`rp_decide.py` is documented as usable on any fixture an implementer produces in their own
checkout.
