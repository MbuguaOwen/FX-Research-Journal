# Historical methods and disclosure scope

**Exploratory · 2025 replay · 21 December 2026 EAT**

The [inventory](comparison_inventory.md) describes how much work informed the current proposal. The [246-row ledger](comparisons_holm.csv) discloses repeated use of one test year. Holm adjustment cannot undo the choice of instruments, release filter or research question after seeing results. It has no role in prospective decisions. The v3 precision projections do not add a new hypothesis test.

## Historical calendar comparison

Keep the fixed 2024 predictions on complete 2025 Dukascopy windows. Screen out windows with US payrolls, US CPI or a scheduled FOMC decision. The broader screen also removes ECB, BoE and BoC decisions, Canadian jobs and CPI, ISM manufacturing and services PMI and advance US retail sales. Use the [dated calendar](release_calendar.csv) for all three markets, including the start and excluding the six-hour end. Revised historical schedules may differ from the vintage known at issue. No release values enter.

Pair the remaining hours with the **unsplit** 2024 empirical UTC weekday-hour rate. Remove unsupported hours from both scores. Give AUC ties half credit. For top-decile precision, rank methods separately, round the top 10% count up and break ties by earlier UTC start. Draw 53 ISO start weeks with replacement 10,000 times, jointly for both scores, with PCG64 seed 2026122007. Hold ranking membership fixed. Report unadjusted 95% percentile intervals and paired differences. These [historical estimates](non_event_comparison.csv) use a different benchmark from the [v3 draft](PROTOCOL_COPRIMARY_V3.md).

## Reading Holm values

Keep the original 14 gold and 35 five-market one-sided randomization p-values, including a repeated gold baseline. For the other 197, the historical review reconstructed two-sided approximate t tests using the delete-one-ISO-week jackknife standard error and contributing weeks minus one degrees of freedom, with fixed ranks. Undefined comparisons received p = 1. The older maximum-statistic values stay in a separate field.

The calculation ordered raw p-values once from smallest to largest and multiplied each by 247 minus its one-based position. The adjusted column is the running maximum capped at 1. Filtering the display never changes those values. These tests use different original hypotheses, sometimes sparse weeks and overlapping windows. The table records uncertainty and the extent of prior exploration without declaring winners.
