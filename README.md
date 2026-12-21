# FX Research Journal

Open [index.html](index.html) locally, or open **FX Research Journal.code-workspace** in VS Code. No package installation, login or service is required for the historical dashboard. In VS Code use **Terminal → Run Task → Open local research journal**.

## What updates

The public snapshot contains historical aggregates and dated public expiry reports. It works from a clean clone and on a static site. The private Overview also shows the most recent hourly research forecasts. Calendar study includes both event masks, paired intervals and official references. The exploration ledger discloses 246 historical comparisons and their Holm values. These never decide the prospective trial. Research archive includes the retrospective scores. Both v2 and v3 are unapproved. The trial is on hold.

On the research PC, the separate **FX Research Local Journal** Windows task updates the ignored `private/local.js` every ten minutes while the user is signed in. The locally opened page rechecks that file every minute. A snapshot older than 20 minutes warrants a check. Private log links refer to files on that computer. Use the refresh task after moving files. The separate health task has no trial start logic.

The page can show historic research and current health while the trial is held. It does not connect to a broker, calculate new trial scores, reveal holdout observations, access account credentials or enable the trial. The published view does not contact the research PC. Updated public snapshots require an explicit rebuild, review, commit and push. Nothing in this project publishes automatically.

## Live forecast view

Open [Live forecasts](forecasts.html) for EUR/USD, USD/CAD and XAU/USD. Overview and Alerts also show the latest probability for each instrument. The top cards include values below the frozen 2024 thresholds. The log filters by market, source and high activity and exports the whole filtered selection. Times use East Africa Time and UTC. The rolling display keeps 31 days of issues plus the dated review. Every original hourly record remains in the private research folder.

The research computer runs **FX Research Journal Forecast View** once a minute while signed in. The installed copy of `tools/forecast_feed.py` runs in `JOURNAL_FORECASTS` beside the study installation. It reads the existing investor-only demo feed. Every run checks the original registration, code and input hashes and requires the demo investor session with account and algorithmic trading disabled. The frozen schedule ends in December 2027. Forecasts use completed bid minutes from before their UTC start, the same model and original payrolls, CPI and FOMC inputs, plus the original hour-of-week rate for comparison.

Each scheduled start has a 120-second issue deadline. The first planned start was 21 December 2026 at 17:00 EAT. Earlier hours that day carry a replay label. A missing issue stays missed. The writer creates each hourly file once and refreshes `private/forecast_view.js` atomically. The dashboard reloads it every 15 seconds while visible and marks it stale after three minutes. Latest bid and forecast start bid have separate times. Leave the PC awake and the investor terminal signed in. An unavailable session can produce missing hours. A `STOP` file in `JOURNAL_FORECASTS`, the hold monitor stop flags or a formal trial start halt this job. The task is independent of the held trial, has no order functions and sends no notifications.

## Dated expiry reports

Open [FX expiries](expiries.html) or the [21 December 2026 standalone HTML](expiry-2026-12-21.html). The Monday board, publication time and original sources are in `expiry.js`. The dated article and board must be verified before adding another report. No future board is inferred from a preview. The December 10 comparison is a separate, expired example.

For an hourly forecast to match, publication must have occurred by the start, the instrument must have its own listed strike, the New York cut must be strictly inside the six-hour window, and the score must reach the original full-precision cutoff. The second label checks whether a strike is within one expansion move of the last completed starting bid. Distance has no effect on classification. No assumption is made about direction, time of the move, a touch, or price action after the cut. Select a window to see start prices, size and distances. The CSV includes below-cutoff and unavailable hours for audit.

Run `python -B tools/build_expiry.py` after editing the shared scripts or styles. Use `--check` to verify the portable public file or `--snapshot` locally to also save a self-contained private snapshot in `private/`. The snapshot only includes the two dated EUR/USD comparisons. Run `node tools/test_desk.js` for deterministic boundary tests and add `--private` to check the local export. No local quotes or forecasts are included in the public HTML. A published site never attempts to load the private feed.

## Local alerts

Open [Alerts](alerts.html) or run **Open alert log** in VS Code. The bell on every journal page opens the same view. Choose **Last 10** or **Last 5**, browse older pages and save the visible rows as a CSV. Time displays include EAT and UTC. Real health notices and setup tests have separate lists. “Log only” means no desktop delivery was requested or recorded.

The **FX Research Journal Alerts** Windows task checks the existing health logs once per minute while signed in. It runs the reviewed local copy of `tools/alert_feed.py` stored beside the existing hold monitor. It reads the two health notification logs and the health summary. No trial ledger or broker connection is needed. It updates the private local display file atomically and stops refreshing on the hold monitor's stop flags, a trial start record or a local `STOP_ALERTS` marker in the hold folder. The Windows task can also be disabled separately from the recorder.

An open local journal checks the file every 15 seconds. The badge warns after three minutes without a current health check. An unread count and a temporary banner appear for new real notices. The optional sound is off by default and lasts for the current tab. **Test banner** and **Preview latest crossing** never write a log entry. A sleeping PC or a suspended tab can delay display. The existing desktop heartbeat works independently.

**Model notifications remain off.** The research probabilities appear on screen only. The separate notification channel is disconnected. The trial is held and no prospective result is scored. Old messages never ring on first load.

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
