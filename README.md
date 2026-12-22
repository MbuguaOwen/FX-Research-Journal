# FX Research Journal

Read [Start here](START_HERE.md) for the map and the one-command update. The working Windows folder uses **UPDATE.cmd**. Downloaded static copies have no broker access.

Open [index.html](index.html) locally, or open **FX Research Journal.code-workspace** in VS Code. No package installation, login or service is required for the historical dashboard. In VS Code use **Terminal → Run Task → Open local research journal**.

## What updates

The public snapshot contains historical aggregates and dated public expiry reports. It works from a clean clone and on a static site. The private Overview also shows the most recent hourly research forecasts. Calendar study includes both event masks, paired intervals and official references. The exploration ledger discloses 246 historical comparisons and their Holm values. These never decide the prospective trial. Research archive includes the retrospective scores. Both v2 and v3 are unapproved. The trial is on hold.

[Understanding the model](Understanding%20the%20Model.md) explains its prediction target and features, distinguishes the weekday/hour benchmark from model training, and interprets the historical AUC comparison and its limitations.

On the research PC, the separate **FX Research Local Journal** Windows task updates the ignored `private/local.js` every ten minutes while the user is signed in. The locally opened page rechecks that file every minute. A snapshot older than 20 minutes warrants a check. Private log links refer to files on that computer. Use the refresh task after moving files. The separate health task has no trial start logic.

The page can show historic research and current health while the trial is held. It does not connect to a broker, calculate new trial scores, reveal holdout observations, access account credentials or enable the trial. The published view does not contact the research PC. Updated public snapshots require an explicit rebuild, review, commit and push. Nothing in this project publishes automatically.

## Live forecast view

Open [Live forecasts](forecasts.html) for EUR/USD, USD/CAD and XAU/USD. Overview and Alerts also show the latest probability for each instrument. The top cards include values below the frozen 2024 thresholds. The log filters by market, source and high activity and exports the whole filtered selection. Times use East Africa Time and UTC. The complete scheduled history stays visible. [All predictions](history.html) combines the active register with the 2024 training and 2025–26 archives. The immutable files remain in the private research folder.

The research computer runs **FX Research Journal Forecast View** once a minute while signed in. The installed copy of `tools/forecast_feed.py` runs in `JOURNAL_FORECASTS` beside the study installation. It reads the existing investor-only demo feed. Every run checks the original registration, code and input hashes and requires the demo investor session with account and algorithmic trading disabled. The frozen schedule ends in December 2027. Forecasts use completed bid minutes from before their UTC start, the same model and original payrolls, CPI and FOMC inputs, plus the original hour-of-week rate for comparison.

Each scheduled start has a 120-second issue deadline. The first planned start was 21 December 2026 at 17:00 EAT. Earlier hours that day carry a replay label. A missing issue stays missed. The writer creates each hourly file once and refreshes `private/forecast_view.js` atomically. The dashboard reloads it every 15 seconds while visible and marks it stale after three minutes. Latest bid and forecast start bid have separate times. Leave the PC awake and the investor terminal signed in. An unavailable session can produce missing hours. A `STOP` file in `JOURNAL_FORECASTS`, the hold monitor stop flags or a formal trial start halt this job. The task is independent of the held trial, has no order functions and sends no notifications.

## Daily InvestingLive reports and strike observations

Open [Daily expiries](expiries.html) for the date selector. Eight source summaries from 10 to 21 December 2026 are included in the public snapshot. The 11 December board has an unusual currency label and is marked partial. The live archive and forecast-level observations stay on the research computer.

The [daily guide](DAILY_GUIDE.md) covers capture, evidence review, the five-minute local job, and export. The separate [observation protocol](PROTOCOL_daily_expiries.md) and [registration](daily_registration.json) govern new records. The private [strike study](study.html) logs each qualifying level and overlapping hour. No path changes the forecasting model. There is no automatic publication, trading or performance messaging.

## Historical study and original reports

[Expiry archive](expiries.html) and the [standalone board](expiry-2026-12-21.html) retain the source facts. The marker for a high probability estimates distance in either direction. The [separate historical strike study](study.html) checks actual price reactions and an equally distant control. It provides no signal for reports. Previous snapshots are preserved separately.

The [frozen study rules](PROTOCOL_expiry_research.md) and [registration](expiry_registration.json) precede path scoring. Private local data contains the reviewed date list, locked selections, paths and verification. The update verifies hashes rather than selecting or testing a new candidate automatically. To rebuild the static source report run `python -B tools/build_expiry.py`. Check the archived study and log with `node tools/test_desk.js --private` and `node tools/check_records.js` on the research computer.

## Prediction register

The archive includes each fixed-model score once per instrument, feed and UTC start. The separate December 14–18 replay is reconciled to the larger November–December window. Training, other historical models without a cutoff, replay scores, live issues and unavailable windows are distinct. Each Windows minute check reads the private hourly files and refreshes the journal. The combined CSV exports and ZIPs are snapshots made by UPDATE.cmd. The private hourly_issues.csv updates as issue files arrive. Each click of Save all filtered rows uses the current in-browser records.

## Local alerts

Open [Alerts](alerts.html) or run **Open alert log** in VS Code. The bell on every journal page opens the same view. Choose **Last 10** or **Last 5**, browse older pages and save the visible rows as a CSV. Time displays include EAT and UTC. Real health notices and setup tests have separate lists. Monitoring gaps are reconstructed from the local journal's timestamped refresh history and are labeled as inferred gaps, not machine-shutdown diagnoses.

The **FX Research Journal Alerts** Windows task checks the existing health logs once per minute while signed in. It runs the reviewed local copy of `tools/alert_feed.py` stored beside the existing hold monitor. It reads the two health notification logs, timestamped local journal history and the health summary. No trial ledger or broker connection is needed. It updates the private local display file atomically and stops refreshing on the hold monitor's stop flags, a trial start record or a local `STOP_ALERTS` marker in the hold folder. The Windows task can also be disabled separately from the recorder.

An open local journal checks the file every 15 seconds. The badge warns after three minutes without a current health check. An unread count and a temporary banner appear for new real notices. The optional sound is off by default and lasts for the current tab. **Test banner** and **Preview latest crossing** never write a log entry. A sleeping PC or a suspended tab can delay display. The existing desktop heartbeat works independently.

**Model notifications remain off.** The research probabilities appear on screen only. The separate notification channel is disconnected. After an outage, recovery reconstructs eligible recorded misses from the previous 90 days of MT5 history and falls back to Dukascopy only if MT5 history is unavailable. A recovered high score is listed in the private Alerts page and register with its source and original missed status; it does not trigger a toast or sound, become a live issue, or enter the held trial. The private All Predictions register also contains a score-only retrospective reconstruction for 23 September–1 November 2026, before hourly logging began. These rows are explicitly marked retrospective, are excluded from Alerts and are not contemporaneous issues or trial observations. If source history is incomplete, the affected hour remains unavailable. The trial is held and no prospective result is scored.

The signal list opens on November 2026 using the MT5 investor feed. Choose the 30 days ending 20 December, December through the 20th, or the 2025 Dukascopy archive in the period selector. The period is determined by the forecast start in EAT. For 2026 the two feeds are scored separately and the other feed is shown at the same start. **Save full period CSV** exports all crossings for the selected market, period and feed. Click a market count to filter, then click it again to clear.

The November–December monthly replay is a fixed retrospective reconstruction. The private monthly publisher checks all 5,040 hourly records, including 720 anchors from the previous December replay. It uses the original three scheduled releases, 2024 hour reference and full-precision cutoffs frozen on 20 December 2026. The 90-day retrospective fills the earlier pre-journal gap using verified MT5 history first, with Dukascopy as fallback, and the dated October release calendar. It is displayed separately and never enters the trial or alert feed. The December 14–18 subset had zero crossings across 693 forecasts. No trial results, outcomes or credentials are exported. The monthly build is separate from the 759-crossing 2025 archive. Run `python -B tools/alert_feed.py --history` to rebuild the 2025 archive only. Local files in `private/` stay outside Git. The hosted journal has no access to this computer.

## Working on the project

- Open the workspace and use the named VS Code tasks. The research PC tasks use the existing adjacent study installation. Elsewhere, run `python -B tools/build.py --check` with Python 3.10 or newer to validate the bundled snapshot.
- On the research PC, run `.\tools\install_recovery.ps1` once after reviewing recovery changes. It installs a current-user, read-only task that checks for recoverable misses at sign-in and every ten minutes. It does not enable model notifications or alter the held trial.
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
