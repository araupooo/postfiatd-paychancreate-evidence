# PayChanCreate evidence pack

Source evidence for the `PayChanCreate` (`PaymentChannelCreate`, type 13)
transaction in `postfiatorg/postfiatd` at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. The report covers the
transaction format and its four required and two optional fields, the
proven absence of a type feature gate and of a `checkExtraFeatures`
override, the `fix1543`-dependent flag mask, own preflight's amount,
destination-is-source, and public-key checks, the ordered preclaim checks
(source account, reserve for owner count +1, funds, destination existence
and flags, pseudo-account), and the apply paths (fix-gated expiry, entry
creation under the derived channel key, owner and recipient directories,
balance deduction, owner-count increment), plus result codes, negative
cases, and limitations. A synthetic standard-library harness mirrors that
branch order in 58 cases; it does not execute postfiatd and observes no
ledger.

Evidence lives in `evidence/2026-12-26-paychancreate/`:
`REPORT.md` (cited analysis), `INDEX.md` (one row per harness case),
`harness/model.py`, `logs/harness.json` and `logs/harness.log` (unedited
harness output), `scripts/verify-upstream-pin.sh` (fresh-fetch anchor
check against the pinned commit), `clean-clone-transcript.txt`, and
`MANIFEST.sha256` covering seven files.

CI (`.github/workflows/ci.yml`) runs on push and manual dispatch: it
reruns the harness and asserts overall pass while printing
passed/total/digest, verifies the upstream pin anchors, checks the
manifest, confirms that a one-byte tamper of `REPORT.md` in a copy is
detected, and reruns the harness plus manifest check in a clean clone of
the pushed commit. `.github/workflows/tamper-abort.yml` is a manual
expected-failure workflow performing the same tamper check on its own.

See `ci-evidence.md` for the local verification record and the hosted
verification placeholder to be completed after push.
