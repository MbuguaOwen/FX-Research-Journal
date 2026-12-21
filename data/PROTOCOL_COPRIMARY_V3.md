# Six-hour range expansion · Proposed protocol v3

**21 December 2026 EAT · DRAFT · UNAPPROVED · TRIAL ON HOLD**

The research question is whether a frozen model can distinguish larger six-hour moves better than a calendar benchmark during hours without a covered scheduled release. EUR/USD and USD/CAD are co-primary. XAU/USD is descriptive. The only performance decision is at 24 weeks. A successful study would establish evidence about ranking expansion risk. It would authorize no trading.

## Authority and selection history

The existing conditional registration of 20 December 2026 remains held. Its protocol SHA-256 is `0e2de0886710d1c73df788c70521ba7776d458aadac45f46ac57612c7d3034b9`. The [USD/CAD-only v2 draft](PROTOCOL_USDCAD_V2.md), SHA-256 `ed9a68b56db4550b13b155331dd16a7b9dfba79fa9a076b87e4b7bf5f0776d4d`, remains **unapproved**. No earlier authorization starts this design. This proposal neither registers a trial nor modifies a worker. Only explicit approval of the exact v3 document hash may authorize subsequent implementation and registration. Any change to this document requires a new hash and approval.

**Both FX pairs were selected after inspecting 2025 results.** Earlier reviews considered other instruments, other benchmarks and multiple release screens. The move to two pairs and the choice of a non-release endpoint were informed by that exploration. The [historical inventory](comparison_inventory.md) records 246 comparisons, including 49 original and 197 retrospectively reconstructed tests. Its Holm values disclose the breadth of exploration. They have no role in selection, prospective alpha, passing, stopping or extending this study. Adjustment cannot recover undocumented choices. Treat 2024, 2025, all replays, the [power estimates](POWER_NOTE.md) and pre-start commissioning as development material. Only new scheduled hours after a valid start can count.

## Frozen forecast and schedule

Keep the existing 2024 logistic fits, transformations, feature order, full-precision 90th-percentile thresholds, bid data, time rules and schedule. Record threshold status silently. Use continuous forecast probabilities across **all** qualifying windows, independent of crossing status. No refitting, recalibration, additional model features, threshold changes or discretionary exclusions.

| Input | SHA-256 |
|---|---|
| 2024 model | `473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087` |
| 2024 thresholds | `2791588d5c712cd6f892348f52b283b8d9d0bd48763d90cac51fafab796a670a` |
| Original UTC schedule | `e8cbebd820ebb3f57cc6e6ca4b20ae0652b0a1ce8510fb760cfe733c13d8cf20` |
| Original 2027 three-release model calendar | `29bb31acdf1926f4977e5b33c06edc094ebcf56a7085d6183b7ff88dd5156917` |
| [2024 broad calendar](broad_calendar_2024.csv) | `f74c24561c9e3d0104f50fc97ff98aaa1f38702ce2236155f231c6b72619dba5` |
| [2024 broad timing rates](broad_timing_2024.csv) | `1f59043557f653b6e38df49083355f033212c3ec9fcd8c752c17d2bd0f49d33d` |
| [2025 calendar used for planning](release_calendar.csv) | `3d4a8e4cfb9117299a76528637b316a28a6a1eaf12042c5531c02108fd9fb0dd` |

### Calendar benchmark and exclusion

At forecast start t in UTC, define the outcome window as [t, t + 6 hours). Include a release at t. Exclude one exactly at the end. Apply one common calendar to all instruments. Set R = 1 if any of these eleven announcements is scheduled in the window, otherwise R = 0.

- US Employment Situation (payrolls), US CPI, scheduled FOMC rate decisions.
- ECB, Bank of England and Bank of Canada monetary policy decisions.
- Canadian Labour Force Survey and Canadian CPI.
- US ISM manufacturing and services PMI and US advance retail sales.

Use the announcement time, excluding subsequent press conferences, speeches, minutes, unscheduled news and release values. Multiple releases produce one indicator. Retain their identities and timestamps for audit. Use official source schedules and IANA local time rules, converted to UTC. The original three flags remain the only event inputs to the model. The broader indicator governs the benchmark and sample.

The static prediction is the empirical 2024 expansion fraction within instrument × Monday-based UTC weekday × UTC hour × R, using the locked 2024 lookup. For an empty conditional cell, use the same instrument's unsplit 2024 weekday-hour rate. If that too is absent, mark the benchmark unavailable and remove the hour from both AUCs. Record support, rate, flag, fallback and timing version at issue. **Only R = 0 enters the primary AUC.** This uses the rate trained on non-release windows for that hour, subject to the stated fallback. A whole-day event label, a simple unfiltered hour rate and the earlier narrow timing table are different specifications.

Before launch, verify and hash the **prospective** eleven-category schedule against dated issuer publications for every window of the full 24 weeks, including the final six-hour horizon. The existing three-release file alone is insufficient. Archive each source URL, retrieval time, announced local time, time zone, UTC time, coverage, effective timestamp and version hash. For official changes, record a new dated version before its first use. Freeze each issue against the version known at t. Never relabel past windows with later information. Unverified coverage is unknown, never R = 0. A scheduled hour with no verifiable timing input is an invalid issue and counts against uptime. Report all such hours.

## Commissioning and safety

Use only the verified demo terminal under investor access. Verify account identity, investor authorization, trading permission disabled and automated trading off on each read. Preserve the existing waiver of the additional external Python checkbox only and record its actual value. Keep the six permitted metadata, session and market-data calls. No order functions, credential handling, automated login, paid data requests, performance alerts or external messages. On a permissions mismatch stop reads and log the incident. Only the verified installation may launch at interactive sign-in.

After explicit hash approval, separately implement, test and register a replacement. Verify input and implementation digests, calendar coverage, exclusion boundaries, lookup fallbacks and both co-primary decision paths. Test ties, missing classes, misses, censoring, calibration denominators and the absence of interim performance output. Preserve previous registrations and logs. Do not restart the legacy watchdog.

Retain the original gates for investor status, broker-clock and DST round trips, near-threshold feed comparison, gap investigation, continuous minute recording, local heartbeat and missed-hour tests, recovery after reboot and sign-in, recovery after Windows servicing or version change, and disabled AC and battery idle sleep. A task restart alone is insufficient. Record all readiness evidence. Only after approval, registration and all gates, record the next full Monday at 00:00 UTC (03:00 EAT) strictly after readiness. Log approval and readiness times, protocol, implementation, registration, calendar and schedule hashes, unique planned start and actual worker start separately. No backdating or conversion of commissioning rows to trial rows. If the schedule cannot cover the full period, remain held pending a separately approved update.

## Data, outcomes and missingness

Translate broker wall labels from New York local time plus seven hours using America/New_York DST. Reject ambiguous or nonexistent labels, keep original values and convert once to UTC. Use Europe/London for health checks and Africa/Nairobi for display. Preserve weekday, year-end, holiday and market closures, including the FX pause from 17:00 New York for five minutes, the usual one-hour gold pause and Friday cutoff at 16:57 New York. The preceding minute and full future window must be scheduled open.

Record completed minute bid OHLC, tick and real volume, spread, point size, observation time and gaps. Maintain append-only UTC keys, linked digests, update and deletion protection, and separate backup chunks. Never forward-fill, download replacements, or reconstruct missed issues. At t, start at the previous minute's bid close S. Use the last 288 valid UTC-aligned five-minute log returns r within 96 hours, each requiring six consecutive active closes. Require a previous weekday in the last seven days with at least 1,000 active minutes and positive range. Six-hour expected move = S × sqrt(sum of r² / 4). Score the frozen UTC weekday, hour, log relative volatility and original calendar flags. Record features, spread, both scores, observation times and inputs' digests.

Accept one verified issue per scheduled instrument-hour before t + 120 seconds, with information available at t. Missing, late, invalid or unverified forecasts count as missed. No duplicate replaces an issue or miss. Record unscheduled hours separately. Score the 360 consecutive one-minute bids starting at t. Expansion is 1 if max(highest bid high − S, S − lowest bid low) ≥ 1.5 × expected move, else 0. A single missing minute permanently censors the outcome. A valid issue with a censored outcome remains in uptime. Keep the reason and maturity time. Never classify censored windows as non-expansions.

## Monitoring and single decision

Measure 24 consecutive calendar weeks from the authorized start. No pauses, performance-based stopping, extension, reset or week-52 decision. Lock starts in the half-open 168-day period and wait for all included outcomes to mature or be censored. Maintain weekly and week-six operational checks. **Week 12 is a non-binding health check only.** Review clock conversion, calendar availability, uptime, gaps, integrity, censoring counts, recovery and heartbeat delivery. Keep interim AUC, outcome rates, rankings, calibration and all comparisons hidden. Health repairs are logged and cannot change rules or recover missed hours.

Write the local heartbeat log and show a desktop notification at 08:00 London each trading day, recording late delivery. Alert locally once after two consecutive missed scheduled hours per instrument and log recovery. No probability or performance alerts.

### Co-primary inference at week 24

For each FX pair retain identical verified, mature, uncensored, benchmark-supported R = 0 rows for both scores. Compute Δ = model ROC AUC − timing benchmark ROC AUC. Use the pooled rows, giving half credit for ties. For each pair resample its observed UTC trading dates of forecast start with replacement, drawing as many dates as observed. Keep all intraday windows and duplicates. Use identical date multiplicities for both scores and recompute both AUCs within each draw. Never average daily AUCs or subtract separate confidence bounds.

Use 10,000 paired replicates per pair, chronological block order and NumPy PCG64 seed 2026122024 reset for each series. Report draws missing a class. Use defined draws and linear percentile interpolation. An undefined observed estimate or undefined interval cannot qualify. Repeat by ISO start week as descriptive sensitivity only.

Preserve the two-sided family alpha of 0.05 and divide equally by Bonferroni. Each pair receives 0.025 two-sided. Report its central **97.5% interval** from the **1.25th and 98.75th percentiles**. The positive-direction tail is 0.0125 per pair. Each lower endpoint must be **strictly above zero**. No pooling, alpha recycling or selection of a single winner.

Keep the other two quality requirements separately for **each** FX pair.

1. Calibration on all verified mature uncensored paired issues, including covered releases, requires diagnostic logistic slope from 0.8 through 1.2 and expected calibration error ≤ 0.05. Fit intercept and slope to outcomes against the original forecast log odds for diagnosis only. Weight absolute bin gaps by sample share in ten equal-width probability bins, left-closed with 1 included in the last. Undefined diagnostics cannot qualify.
2. Uptime = valid on-time issues divided by all scheduled hours, including release windows and misses. Require at least 0.95. An unavailable denominator cannot qualify.

**Both pairs must meet all requirements** for joint evidence of incremental ranking value. Report each result even when the other misses. Otherwise record no joint evidence, retire the model for this use and retain the static timing reference. Record insufficient data where a decision statistic is undefined. No subgroup can rescue the joint decision. End trial collection and trial notifications after the final decision. XAU/USD receives no alpha or decision authority.

Report counts by instrument for scheduled, issued, missed by cause, unknown timing, release, censored, unsupported, fallback, mature, paired, expansion and contributing dates and weeks. Show the two AUCs, paired differences, intervals, calibration, uptime and reasons for the final decision. At that same final look, report gold descriptively and preserve the descriptive comparison against the original unsplit hour-of-week rate on common non-release rows. Report AUC and top-decile precision for that comparison with 95% paired ISO-week intervals using 10,000 draws and the same seed. Rank separately, take the ceiling of 10%, break ties by earlier UTC start and hold membership fixed. No secondary test or additional search. The 12- and 52-week projections in the planning note confer no right to inspect performance at those horizons.
