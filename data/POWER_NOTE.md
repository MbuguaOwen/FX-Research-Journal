# How precisely could a 24-week trial measure the AUC difference?

**Planning only · 21 December 2026 EAT · No prospective data**

The 2025 replay suggests that sampling noise alone could move an estimated 24-week advantage by about **0.019 AUC units for EUR/USD** and **0.016 for USD/CAD** per standard error. A small true advantage could easily remain unresolved. No historical result here qualifies a pair.

| Instrument | 12-week SE | 24-week SE | 52-week SE | 24-week SE using whole weeks | Approx. 24-week gap for 80% marginal power |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 0.02686 | 0.01910 | 0.01293 | 0.01901 | 0.05887 |
| USD/CAD | 0.02244 | 0.01595 | 0.01078 | 0.01464 | 0.04918 |
| XAU/USD · descriptive | 0.02763 | 0.01927 | 0.01306 | 0.01716 | — |

Only week 24 has a decision. Week 12 permits an operational health check. The 52-week column illustrates sampling precision only. SE is the standard deviation of the paired difference in ROC AUC, with 0.01 equal to one AUC percentage point. [Full precision, seeds, projected counts and week sensitivity](power_2025.csv) · [Protocol](PROTOCOL_COPRIMARY_V3.md)

## What was resampled

| 2025 historical hours | Complete | Covered release | No lookup | Outside clock | Paired | UTC dates | Expected pairs at 24 weeks |
|---|---:|---:|---:|---:|---:|---:|---:|
| EUR/USD | 4,199 | 551 | 0 | 200 | 3,448 | 260 | 1,587 |
| USD/CAD | 4,380 | 543 | 28 | 96 | 3,713 | 261 | 1,709 |
| XAU/USD | 4,225 | 550 | 0 | 49 | 3,626 | 257 | 1,669 |

Start with the fixed 2024 model's complete 2025 Dukascopy replays. Remove [covered releases](release_calendar.csv) in [start, start + 6 hours), unsupported lookup hours and windows outside the projected trading clock, in that order. The clock enforces the previous minute, UTC weekday, Monday opening and year-end boundaries, daily New York breaks and Friday cutoff. It does not impose future holiday dates on 2025. These counts differ from the earlier [calendar screen](non_event_comparison.csv), which used the unsplit weekday-hour rate and a different hours filter. Each remaining observation has two scores and one realized label.

The static forecast uses the [2024 lookup](broad_timing_2024.csv) conditioned on the absence of a broad scheduled release. Rebuilding the lookup reproduced the original counts and expansions for each unsplit market-hour. All supported no-release cells had direct observations. The model and its original three release flags were left untouched.

## Calculation

- For each instrument and horizon w, draw round(2025 eligible UTC dates × 7w / 365) whole start dates with replacement. The 24-week projections use 120 dates on each FX pair and 118 on gold. Each date carries all of its hours, with both scores and the observed label together.
- Compute the model AUC minus the reference AUC from each pooled resample. Credit 0.5 for ties. Use the sample standard deviation of 20,000 differences as the projected standard error. All draws had both classes. For sensitivity, draw w whole ISO weeks from the 53 represented weeks, including two partial boundary weeks. Independent row expansion reproduced the weighted AUC calculation in 18 spot checks to within 10⁻¹².
- A normal approximation gives an 80% marginal detectable gap of (2.2414 + 0.8416) × SE under a positive-tail error budget of 0.0125. This estimates sensitivity to a true AUC difference for each pair separately. It is **not** a pass threshold or an estimate of joint power. Both pairs must meet the interval and quality requirements. Pair dependence, calibration, missingness and uptime affect that probability.
- The trial uses actual observed dates and percentile bounds, with no projected sample quota. Estimates assume the mix, dependence and coverage of one historical year persist. Overlap across UTC dates, structural changes, broker differences, future calendar revisions and unplanned feed gaps can change precision. This exercise adds no historical significance test.

## Calendar provenance

[The 116 training announcements](broad_calendar_2024.csv) and [113 historical review announcements](release_calendar.csv) include row-level links and UTC timestamps. The 2024 training list retains the US [BLS](https://www.bls.gov/schedule/2024/home.htm) and [FOMC](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) series. The additional sources cover [ECB decisions](https://www.ecb.europa.eu/press/tvservices/webcast/html/index.en.html), [Bank of England dates](https://www.bankofengland.co.uk/news/2023/september/mpc-confirmed-dates-for-2024), [Bank of Canada timing](https://www.bankofcanada.ca/2023/12/bank-canada-announces-changes-communications-interest-rate-decisions/), [Statistics Canada releases](https://www150.statcan.gc.ca/n1/daily-quotidien/240105/dq240105a-eng.htm), [ISM](https://www.ismworld.org/supply-management-news-and-reports/reports/rob-report-calendar/) and [US retail sales](https://www.census.gov/economic-indicators/calendar-listview-2024.html). Historical schedule revisions can differ from what was knowable in real time. Before any start the prospective calendar requires separate verification and versioning.
