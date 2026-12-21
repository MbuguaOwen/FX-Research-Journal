# FX Research Journal

Open [index.html](index.html) locally, or open **FX Research Journal.code-workspace** in VS Code. No package installation, login or service is required for the historical dashboard. In VS Code use **Terminal → Run Task → Open local research journal**.

## What updates

The public snapshot contains historical aggregate results only. It works from a clean clone and on a static site. The default view shows the historical non-event study. Calendar study includes both event masks, paired intervals and official references. Comparison ledger offers the 246 tests and their Holm p-values. Research archive includes the retrospective scores. The proposed protocol remains unapproved.

On the research PC, the separate **FX Research Local Journal** Windows task updates the ignored `private/local.js` every ten minutes while the user is signed in. The locally opened page rechecks that file every minute. A snapshot older than 20 minutes warrants a check. Private log links refer to files on that computer. Use the refresh task after moving files. The separate health task has no trial start logic.

The page can show historic research and current health while the trial is held. It does not connect to a broker, calculate new trial scores, reveal holdout observations, access account credentials or enable the trial. The published view does not contact the research PC. Updated public snapshots require an explicit rebuild, review, commit and push. Nothing in this project publishes automatically.

## Working on the project

- Open the workspace and use the named VS Code tasks. The research PC tasks use the existing adjacent study installation. Elsewhere, run `python -B tools/build.py --check` with Python 3.10 or newer to validate the bundled snapshot.
- To regenerate historical aggregates from the original, validated study on the research PC, use the rebuild task or run `python -B tools/build.py` followed by the check. Rebuilding deliberately checks the proposed document hash. It cannot approve the document or start the clock.
- The Git allowlist excludes account and machine status, private paths, raw feeds, trial databases, credentials, blind answers and health histories. Review `git ls-files` and the staged diff before publishing. Do not force-add excluded files.
- The site can be hosted directly from the repository root on GitHub Pages. Use the default branch and root folder. No backend, build jobs, dependencies or runtime secrets are required.
- The interactive pages use relative paths and a local script. Open the HTML in an ordinary browser. A Markdown preview may disable JavaScript.

## Research limits

Historical exploration cannot validate a pair selected after seeing the test year. Non-event filters use the official release calendar, including date revisions. Weeks and repeated event hours are dependent. The forecast concerns the size of an excursion in either direction, with no assumption about profitability.

See [study rules](data/scope.md), [test inventory](data/comparison_inventory.md), [scheduled releases](data/release_calendar.csv) and [proposed protocol](data/PROTOCOL_USDCAD_V2.md).
