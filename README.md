# FX Research Journal

Open [index.html](index.html) locally, or open **FX Research Journal.code-workspace** in VS Code. No package installation, login or service is required for the historical dashboard. In VS Code use **Terminal → Run Task → Open local research journal**.

## What updates

The public snapshot contains historical aggregate results only. It works from a clean clone and on a static site. The default view shows the historical non-event study. Calendar study includes both event masks, paired intervals and official references. The exploration ledger discloses 246 historical comparisons and their Holm values. These never decide the prospective trial. Research archive includes the retrospective scores. Both v2 and v3 are unapproved. The trial is on hold.

On the research PC, the separate **FX Research Local Journal** Windows task updates the ignored `private/local.js` every ten minutes while the user is signed in. The locally opened page rechecks that file every minute. A snapshot older than 20 minutes warrants a check. Private log links refer to files on that computer. Use the refresh task after moving files. The separate health task has no trial start logic.

The page can show historic research and current health while the trial is held. It does not connect to a broker, calculate new trial scores, reveal holdout observations, access account credentials or enable the trial. The published view does not contact the research PC. Updated public snapshots require an explicit rebuild, review, commit and push. Nothing in this project publishes automatically.

## Local alerts

Open [Alerts](alerts.html) or run **Open alert log** in VS Code. The bell on every journal page opens the same view. Choose **Last 10** or **Last 5**, browse older pages and save the visible rows as a CSV. Time displays include EAT and UTC. Real health notices and setup tests have separate lists. “Log only” means no desktop delivery was requested or recorded.

The **FX Research Journal Alerts** Windows task checks the existing health logs once per minute while signed in. It runs the reviewed local copy of `tools/alert_feed.py` stored beside the existing hold monitor. It reads the two health notification logs and the health summary. No trial ledger or broker connection is needed. It updates the private local display file atomically and stops refreshing on the hold monitor's stop flags, a trial start record or a local `STOP_ALERTS` marker in the hold folder. The Windows task can also be disabled separately from the recorder.

An open local journal checks the file every 15 seconds. The badge warns after three minutes without a current health check. An unread count and a temporary banner appear for new real notices. The optional sound is off by default and lasts for the current tab. **Test banner** and **Preview latest crossing** never write a log entry. A sleeping PC or a suspended tab can delay display. The existing desktop heartbeat works independently.

**Model notifications remain off.** The trial is held and the page reads no live forecast or result. A passive display for future, separately authorized notifications is disconnected. Its source is unset in this build. The draft protocol provides no permission for performance alerts. The display does not calculate market signals. Old messages never ring on first load.

The signal list opens on November 2026 using the MT5 investor feed. Choose the 30 days ending 20 December, December through the 20th, or the 2025 Dukascopy archive in the period selector. The period is determined by the forecast start in EAT. For 2026 the two feeds are scored separately and the other feed is shown at the same start. **Save full period CSV** exports all crossings for the selected market, period and feed. Click a market count to filter, then click it again to clear.

The monthly replay is a fixed retrospective reconstruction. The private monthly publisher checks all 5,040 hourly records, including 720 anchors from the previous December replay. It uses the original three scheduled releases, 2024 hour reference and full-precision cutoffs frozen on 20 December 2026. The December 14–18 subset had zero crossings across 693 forecasts. No trial results, outcomes or credentials are exported. The monthly build is separate from the 759-crossing 2025 archive. Run `python -B tools/alert_feed.py --history` to rebuild the 2025 archive only. Local files in `private/` stay outside Git. The hosted journal has no access to this computer.

## Working on the project

- Open the workspace and use the named VS Code tasks. The research PC tasks use the existing adjacent study installation. Elsewhere, run `python -B tools/build.py --check` with Python 3.10 or newer to validate the bundled snapshot.
- To regenerate historical aggregates from the original, validated study on the research PC, use the rebuild task or run `python -B tools/build.py` followed by the check. Rebuilding deliberately checks the proposed document hash. It cannot approve the document or start the clock.
- The Git allowlist excludes account and machine status, private paths, raw feeds, trial databases, credentials, blind answers and health histories. Review `git ls-files` and the staged diff before publishing. Do not force-add excluded files.
- The site can be hosted directly from the repository root on GitHub Pages. Use the default branch and root folder. No backend, build jobs, dependencies or runtime secrets are required.
- The interactive pages use relative paths and a local script. Open the HTML in an ordinary browser. A Markdown preview may disable JavaScript.

## Proposed v3 review

EUR/USD and USD/CAD are co-primary after the 2025 review. Gold remains descriptive. The proposed comparison uses paired non-release hours with the broader release-timing benchmark. The earlier calendar screen retains its original unsplit hour benchmark. There is one binding decision at 24 weeks. Week 12 permits health review only. The two-sided 5% budget is divided equally, and both FX pairs must meet their interval, calibration and uptime requirements.

[Read the v3 draft](data/PROTOCOL_COPRIMARY_V3.md) and [planning estimates](data/POWER_NOTE.md). The proposed SHA-256 is `5ed4a9bfc3601a78c68d9110f87881ac3fbd06d5e0b06a4f1296d1e30efbbf26`. The [manifest](data/proposal_manifest.json) records the unapproved state and file digests. The original generation script stays in the local research directory. The archive includes the [unapproved v2 document](data/PROTOCOL_USDCAD_V2.md). No activation is scheduled. Future coverage for the complete release calendar requires separate verification before launch.

## Research limits

Historical exploration cannot validate a pair selected after seeing the test year. Non-event filters use the official release calendar, including date revisions. Weeks and repeated event hours are dependent. The forecast concerns the size of an excursion in either direction, with no assumption about profitability.

See [study rules](data/scope.md), [test inventory](data/comparison_inventory.md), [scheduled releases](data/release_calendar.csv) and [proposed protocol](data/PROTOCOL_COPRIMARY_V3.md).
