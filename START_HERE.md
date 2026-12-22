# FX Research Journal

Start with [Overview](index.html). All times in the journal are in East Africa Time (UTC+3) unless marked UTC.

## The daily workflow

[Daily expiries](expiries.html) contains the checked InvestingLive archive. In [Strike study](study.html), choose **Latest match** and switch between nearby and all listed prices. The date selector also shows days without a match. Overlapping windows share a price path. The public sample is fixed. New forecasts and reactions remain on the local PC.

The [daily guide](DAILY_GUIDE.md) explains the source checks, five-minute Windows job, post-cut outcomes and private files. The 24-week trial remains on hold.

## One routine

On the research PC, double-click **UPDATE.cmd** inside the original FX Research Journal folder. From PowerShell in that folder use

```powershell
.\UPDATE.cmd
```

The command checks the study files, opens the verified FXPesa terminal once if it is closed, and checks the signed-in demo investor session. If MT5 asks for a login, sign in privately with investor access. Leave algorithmic trading off. Keep MT5 open and the PC awake. The command never supplies a password, places an order, approves a protocol, spends data credits or sends a message.

The journal records completed bid minutes and uses the last minute before the scheduled start. The model has a two-minute deadline for each hourly forecast. When the feed cannot be verified, the original slot stays marked missed. The recovery task checks at sign-in and every ten minutes; UPDATE also checks during a manual refresh. It reconstructs recorded misses from the previous 90 days using verified MT5 history first and Dukascopy only when MT5 history is unavailable. Reconstructed rows show their source and remain distinct from the original missed issue; they are never live alerts or trial observations. Recovery cannot create missed records from before hourly logging began. If neither source can verify the required input history, the slot remains missed. Install the recovery task once with `.\tools\install_recovery.ps1`.

To browse the full 90-day window, open [All predictions](history.html) and choose **Past 90 days**. The score-only rows before hourly logging began are labeled **90-day retrospective** and kept separate from live, missed, replay and recovered issues. On this PC, run `python -B tools\backfill_history.py` once to populate that pre-journal gap; the script uses read-only MT5 history first and Dukascopy only when needed. Rebuild the private register and offline snapshot with `.\UPDATE.cmd --offline --no-browser` afterward.

For archive maintenance without opening or querying MT5, run `.\UPDATE.cmd --offline`. Add `--no-browser` to leave the browser closed. A return code of 0 means the requested checks completed, 1 means the files refreshed with a warning, and 2 means the refresh stopped. The latest check is in `private/update_status.json`. The browser Refresh button only reloads the exported data.

## Which page answers my question?

| Page | Purpose |
|---|---|
| [Overview](index.html) | Latest issue, any missed hour, live bid availability and the trial hold |
| [Live forecasts](forecasts.html) | Six-hour probabilities, original cutoffs, bid, expansion distance and hourly history |
| [All predictions](history.html) | Choose Past 90 days to browse the recent window; filter by market, date, feed or origin. Retrospective rows are clearly separated from contemporaneous issues. Export the complete filtered result. |
| [Strike study](study.html) | Review each level, the nearest eligible strike, its mirror and reactions before expiry |
| [Expiry archive](expiries.html) | Find a dated board, its publication time and its printed amounts. The report does not recommend a strike. |
| [Alerts](alerts.html) | Health notices, reconstructed monitoring gaps, recovered high-score windows and older replay summaries. Recovery rows are silent and research-only. |
| [Protocol](index.html#protocol) | The pending research design. The clock is on hold. |

## How to interpret a score

A high score means that a large move in either direction is more likely under the frozen model. The study defines a large move as a six-hour excursion of at least 1.5 times the trailing volatility estimate. The hourly reference gives the 2024 rate for the same weekday and UTC hour. A score does not give a direction, a guaranteed target or a trading instruction.

Live means the forecast was created on time. Recovered rows are scores reconstructed for recorded misses; 90-day retrospective rows fill the earlier pre-journal gap and are not missed or on-time issues. Replay means the model was applied to older data. Training is the 2024 sample used to set thresholds. The 2025 fixed-model comparison also covers AUD/USD and USD/JPY, which have no live threshold. November and December 2026 contain two historical feeds, so a single market hour can appear twice. Earlier private experiments and model variants remain in their original project folders.

The pre-cut study is exploratory. The same date can move both markets. An expiry price and a mirror can both be touched. The historical sample is too small to rely on strike levels. Any new strike analysis belongs in research until independently reviewed.

## What is stored where?

- **FX Research Journal** contains the dashboard, this guide and the update command. The private folder holds data exports for this computer.
- **Expansion Review and Shadow** holds the model, immutable hourly records in JOURNAL_FORECASTS, historical replays and the separate trial hold. Avoid editing the hour files.
- **EURUSD Expiry Lab** and **Project 02** hold the historical boards and minute price files.
- **FX Journal Exports** holds the two refreshed ZIPs beside the project. The Public archive contains the static site, guide and public aggregate research. The PRIVATE archive contains an offline register with probabilities and historical strike reactions. Extract it and open index.html. Keep it private. Neither ZIP can run the local feed.
- The original **FX Research Journal.zip** includes Git metadata and private local exports. Preserve it privately. The update command leaves it untouched.

No public copy connects to the broker or your research computer. Automatic forecasts continue locally while the desk is signed in. Run the command again whenever you need a new standalone ZIP or the latest combined CSV files.
