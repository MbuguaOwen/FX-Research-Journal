# USD/CAD six-hour range expansion | Proposed protocol v2

**Dated 21 December 2026 EAT. Awaiting approval. The trial clock is held.**

This is the complete proposed amendment to the conditional registration of 20 December 2026, SHA-256 `0e2de0886710d1c73df788c70521ba7776d458aadac45f46ac57612c7d3034b9`. It supersedes the unapproved secondary draft only if adopted. The v1 start record was absent when this text was prepared. Approving this exact document hash is a prerequisite to a new registration and the existing safety gates. No automatic restart under the old hash is authorized.

## Selection disclosure and scope

**USD/CAD was chosen after viewing 2025 results**, including the three-instrument event comparisons. The timing benchmark was also examined in 2025. The full 2025 history, every retrospective replay and all commissioning observations are development data. Only fresh prospective hours after a valid start count. Historical Holm adjustment cannot remove the selection effect. Record the approval time, approved document hash and new implementation hashes before enabling activation.

The primary instrument is USD/CAD alone. EUR/USD and XAU/USD are descriptive. One primary endpoint compares frozen-model AUC with the static release-timing benchmark on the same mature USD/CAD hours. All instruments remain shadow-only. Nothing in the protocol authorizes trading, externally sent alerts, orders, paid requests, refitting, new inputs or performance notifications.

## Frozen inputs and comparison

Keep the 2024 logistic weights, normalisation, full-precision 2024 90th-percentile thresholds, price sources, original hourly schedule, gap rules and features unchanged. The thresholds remain operationally silent. The primary endpoint uses all paired binary outcomes and continuous scores, irrespective of threshold.

Use the empirical 2024 rate conditional on instrument, Monday-based UTC weekday, UTC hour and a **single indicator that a scheduled US payrolls release, US CPI or FOMC rate decision falls in [t, t + 6 hours)**. No release values, day-wide substitution or event identities enter the static rate. For an empty timing cell the previously evaluated timing rule uses that instrument's unsplit 2024 rate for the same UTC weekday and hour. If even that is absent, record unavailable and do not impute. Every planned slot has support under the supplied schedule. Store cell counts and fallback status at issue. Calendar changes require a dated version before first use, preserving all earlier observations.

| Locked input | SHA-256 |
|---|---|
| 2024 model | `473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087` |
| 2024 thresholds | `2791588d5c712cd6f892348f52b283b8d9d0bd48763d90cac51fafab796a670a` |
| [Timing comparison table](timing_2024.csv) | `68ea3b01dc5699d90ee36bca86299fad87f2efa4e260922fe38ccf4574adbd42` |
| UTC schedule | `e8cbebd820ebb3f57cc6e6ca4b20ae0652b0a1ce8510fb760cfe733c13d8cf20` |
| 2027 calendar | `29bb31acdf1926f4977e5b33c06edc094ebcf56a7085d6183b7ff88dd5156917` |

## Commissioning and clock

Verify the pinned demo account, investor authorization, account trading disabled, automated trading off and the pinned terminal on every read. Retain the existing waiver of the additional external Python checkbox and record its actual value. No order functions or credential handling. Keep the approved six metadata, session and data calls only. Launch only the verified installation on interactive sign-in without credentials.

Before scheduling, verify DST round trips, near-cutoff agreement, gap review, continuous verified recording and monitoring, working local heartbeat and recovery tests, AC and battery idle sleep disabled, actual restart and sign-in, and recovery after a Windows version or servicing revision increase. A task restart alone is insufficient. Verify the revised worker and watchdog against the approved hash, timing table and USD/CAD decision path, including denominators, tie handling and tests for missing bars. Register the validated replacements separately. Preserve v1.

Only after approval and all checks pass, write a unique start record for the next complete Monday at 00:00 UTC (03:00 EAT), with registration, protocol and schedule hashes and qualifying time. Record the actual worker start separately. Never backdate. Require full calendar coverage for 24 weeks. Continue collecting commissioning data privately until then. No clock, scoring, backfill or performance look during the hold.

## Time and data quality

Use broker wall labels equal to New York local time plus seven hours with America/New_York DST rules. Reject ambiguous or nonexistent labels. Retain original times and convert to UTC once. Use Europe/London for the heartbeat and Africa/Nairobi for display. Keep the frozen hours, weekday, year-end and holiday exclusions unchanged. FX pauses for five minutes from 17:00 New York and gold generally for one hour. Friday cutoff is 16:57 New York. The preceding minute and entire planned path must be in scheduled market time.

Store the latest completed one-minute bid OHLC, tick and real volume, point size, spread and original observation time when available. Explicitly record absences and downtime. No forward filling or replacement from downloads. Retain immutable UTC keys, linked digests, update/delete protection and separate read-only backup chunks.

## Forecast and outcome

At t use the previous bid close and the last 288 valid UTC-aligned five-minute log returns within 96 hours. Each requires six consecutive active closes. Require a prior weekday with at least 1,000 active minutes and positive range in the preceding seven days. The six-hour expected move is the starting bid times the square root of one quarter of the sum of squared returns. Forecast using UTC weekday, hour, log relative volatility and the three original calendar flags for the half-open window. Log input, model and calendar digests, forecast, benchmark, spread and observation time.

Accept one valid forecast per scheduled hour strictly before 120 seconds elapse. Missing, invalid, unverified or late hours count against uptime. A duplicate cannot replace an issue or a miss. Log other hours separately. Require all 360 consecutive future bid minutes. Any missing minute censors the outcome permanently. Expansion occurs if the larger upward or downward bid excursion reaches at least 1.5 times the expected move. Log every miss and never reconstruct a prospective issue.

## Primary decision and monitoring

Retain weekly health-only reports and the week-six operational check. Deliver the local log and desktop heartbeat at 08:00 London each trading day, with late delivery recorded. Notify once after two consecutive missed scheduled hours per instrument and log recovery. No interim performance analysis or messaging.

After 12 full weeks and maturity of all relevant windows, calculate USD/CAD model AUC minus timing benchmark AUC on identical complete pairs. Credit half for ties. Resample whole UTC trading dates of the forecast start with replacement, using the same date multiplicities for the two scores and retaining all intraday windows. Use 10,000 paired draws and the 2.5th and 97.5th percentiles. Use NumPy PCG64 seed 2026122012 at week 12 and 2026122024 at week 24. Repeat by ISO calendar week as sensitivity. Report missing-class draws, missing benchmarks, scheduled, issued, censored, mature and paired hours. Undefined results cannot pass.

Require the **lower 95% trading-day bound above zero**, calibration slope from 0.8 through 1.2, weighted absolute calibration error at most 0.05 across ten equal-width probability bins and valid issues divided by all scheduled USD/CAD hours at least 0.95. Fit the diagnostic intercept and slope to outcomes against frozen log odds solely for measurement. Never alter the model.

Only at week 12, if the point estimate is positive, the lower bound is nonpositive and calibration passes, extend once to 24 weeks. Keep the original extension rule without adding an uptime gate to extension. All other non-passes retire the model in favor of the static timing benchmark. Apply the same pass rule at the final look. No further extension. Stop trial collection and notifications at the final decision.

## Declared secondary analysis

**Non-event windows only.** At the final decision horizon, remove any window containing one of the three scheduled releases defined above. On the remaining paired hours, compare AUC and top-decile precision with the original 2024 hour-of-week rate, restricted to those identical hours. Rank methods separately, taking the ceiling of 10% and resolving exact score ties by earlier UTC start. Report counts, model and reference values, paired differences and 95% ISO-week percentile intervals from 10,000 draws at the corresponding decision seed. Hold ranks fixed. Report all three instruments with EUR/USD and XAU/USD descriptive only. This analysis cannot rescue, extend or veto the primary outcome.

The broader 2025 calendar screen, top-20% and top-30% reviews, recall, alternative models and mechanism investigations remain historical exploratory work. They are not additional prospective endpoints. No prospective performance decision authorizes trading.
