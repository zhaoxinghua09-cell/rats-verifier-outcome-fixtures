"""Generate ERROR-CODES.md: the §14.2 error codes against the §9.3 signed-result statuses.

The draft's author asked (2026-12-01) for §13.2 appraisal outcomes and §14.2 error codes
to be mapped, so that independent implementations produce consistent outcomes. This table
is the answer we can defend from the text: for each code, whether a signed-result twin
exists, which status it would be, whether a retry can help, and what the -01 document
(profile-01) calls the same failure.

The table is a proposal about which document owns the outcome, not a restatement of the
draft. The column that matters is "twin": if it says yes, then returning a Section 14
Error instead of the signed result is a choice the draft does not authorise, and two
implementations can disagree while both being defensible. That is the ambiguity to close,
and it is the author's own question.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# code, name, stage, signed-result twin, retry, -01 counterpart
# stage: pre = before appraisal can run; appr = during appraisal; post = after an outcome exists
ROWS = [
    (1, "malformed-message", "pre", "none — no appraisal happened", "no", "§17.2 structural"),
    (2, "unsupported-version", "pre", "none", "no", "§17.2 structural"),
    (3, "unsupported-profile", "pre", "none", "no", "§17.2 structural"),
    (4, "invalid-signature", "pre", "none — Evidence never authenticated", "no", "§17.3 cryptographic"),
    (5, "untrusted-signer", "pre", "none", "no", "§17.3 cryptographic"),
    (6, "invalid-audience", "pre", "none", "no", "§17.4 freshness (audience)"),
    (7, "expired-token", "pre", "none", "no", "§17.4 freshness"),
    (8, "invalid-nonce", "pre", "none", "yes, with a fresh challenge", "§17.4 freshness"),
    (9, "replay-detected", "pre", "none", "yes, new transaction", "§18.7 replay"),
    (10, "target-mismatch", "pre", "none", "no", "§17.5 semantic"),
    (11, "digest-mismatch", "pre", "none", "no", "§17.3 cryptographic (binding)"),
    (12, "manifest-invalid", "pre", "none", "no", "§17.2 / §17.5"),
    (13, "transformation-invalid", "pre", "none", "no", "§17.5 semantic"),
    (14, "measurement-incomplete", "pre", "status 3 (not assessed) is the closer twin", "no", "§17.6 indeterminate"),
    (15, "appraisal-failed", "appr", "status 2 with reason-codes — §13.2 says the Verifier MUST return non-affirming", "no", "§17.5 semantic / rejected"),
    (16, "authorization-invalid", "appr", "status 2 with reason-codes", "no", "§17.5 semantic"),
    (17, "epoch-invalid", "appr", "status 2 with reason-codes", "no", "§17.5 semantic / §22.6"),
    (18, "authorization-revoked", "appr", "status 2 with reason-codes", "no", "§17.5 semantic"),
    (19, "status-unavailable", "appr", "status 3 (not assessed), retryable", "yes, when status service returns", "§17.6 indeterminate"),
    (20, "policy-rejected", "post", "status 2 — but this is an RP-side rejection (§12.3 decision 2)", "no", "§16.9 appraisal policy"),
    (21, "internal-error", "pre", "none", "yes", "§17.1 general"),
]

HEAD = """# Error codes against signed results (Section 14.2 vs Section 9.3)

Maintained in `tools/error_map.py` as a table transcribed from Section 14.2 (last checked
against the draft text on 2026-12-13). The script rewrites this file atomically. It does not
parse the draft; if a row changes, change it here and say why.

The question this answers is the one the author asked on 2026-12-01: **does every Section 14
protocol Error map to an appraisal reason?** The table says no, and says where.

| code | name | stage | signed-result twin | retry helps | draft-…-profile-01 counterpart |
|---|---|---|---|---|---|
"""

FOOT = """
`stage` — `pre`: the appraisal never ran, so there is no appraisal outcome to sign.
`appr`: the appraisal ran; whether the outcome should be a signed status 2/3 or a Section 14
Error is the open question. `post`: the outcome belongs to the RP, not the Verifier.

**Where two implementations can legitimately disagree today (8 of 21 codes)**

Codes 15–19 and 20 all describe conditions the Verifier *can* observe while holding a
transaction it could sign. §13.2 says a Verifier MUST return non-affirming or not-assessed
status when a required condition fails; §14.1 lets it return an Error map instead. Both
conform. An RP that treats "Error 19" as a transport hiccup and "status 3" as a real
no-verdict will behave differently against two verifiers that are each conforming.

Our proposal, for the record (not a conformance claim):

1. If the Verifier can sign a result, it MUST sign one. Status 2 for a failed required check,
   status 3 for a check it could not complete. §14.2 codes 15–19 then never appear on the
   wire for these conditions.
2. §14.2 codes stay for what cannot be signed: malformed input, unauthenticated Evidence,
   wrong audience/version/profile, replay, and internal failure. That is codes 1–13.
3. Code 20 (`policy-rejected`) is the RP's own decision (§12.3 value 2); a Verifier sending
   it is describing someone else's policy. Either move it to the RP response vocabulary or
   define when a Verifier may speak for the RP.
4. Code 14 (`measurement-incomplete`) is the one genuinely ambiguous "cannot complete"
   case: it is a status 3 by outcome and a pre-appraisal failure by timing. Pick one and say
   which in both sections.
"""


def main():
    lines = [HEAD]
    for r in ROWS:
        lines.append(f"| {r[0]} | `{r[1]}` | {r[2]} | {r[3]} | {r[4]} | {r[5]} |\n")
    twins = sum(1 for r in ROWS if r[3].startswith("status"))
    lines.append(FOOT.replace("8 of 21", f"{twins} of 21"))
    p = os.path.join(ROOT, "ERROR-CODES.md")
    text = "".join(lines)
    # Write to a temporary file and replace: the old version truncated the destination
    # before its write was commented out, so re-running it emptied the file (audit 2026-12-13, X1).
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:  # NOSONAR - fixed destination inside the repo
        fh.write(text)
    os.replace(tmp, p)
    print(f"wrote ERROR-CODES.md  rows={len(ROWS)}  signed-result twins={twins}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
