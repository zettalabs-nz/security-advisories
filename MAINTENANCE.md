# How this repository is maintained

1. **What gets in.** Only patterns I observed myself and hold the evidence for. Nothing from client work without the client's written agreement.
2. **Evidence standard.** Every statement is observed, taken from published documents, or marked "not known". Every advisory has a "Limits" section.
3. **Names.** No vendor or product is named in an advisory or a check. An advisory describes a pattern that can occur with any vendor.
4. **Vendor first.** The vendor behind a case is told before anything is published that names them. A generic advisory needs no notice.
5. **Corrections.** An advisory or check is corrected in place, with a dated line under "Changes" saying what changed and why. Nothing is rewritten silently or deleted.
6. **Age.** Nothing expires by date. Every check states the tools and versions it was tested with and the date of the last test, so a reader can judge how well it fits their own system. That works both ways: an older check can be the right one for an older system. A check is marked retired only when it is known to be wrong or no longer needed, with the reason, and it stays in place.
7. **Safety of checks.** A check is read-only, never prints a secret, and is short enough to read before pasting. It is tested on one affected and one clean setup before release, and the test is recorded in the check.
8. **Releases.** Nothing is published without my approval. Commits are signed, and each published state has a version tag that posts can link to.
9. **Reports.** Open an issue, or write to the security mailbox, if a check misses something or flags something harmless. A report leads to a retest. I make no promise on response time. Requests to fix a vendor's product go to that vendor.
