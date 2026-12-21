# What the 246 historical comparisons disclose

**Exploration record · 2025 range-expansion reviews · Reframed 21 December 2026 EAT**

The [full ledger](comparisons_holm.csv) documents the scope of the search that preceded the choice of EUR/USD, USD/CAD and a broad non-release window. It includes designs that looked worse as well as those that looked better. Its adjusted p-values give context for the search. They carry **no decision authority**. No row selects a pair, validates an edge, changes prospective alpha or controls continuation, stopping, approval or trading. The only proposed decision is the joint week-24 rule in [v3](PROTOCOL_COPRIMARY_V3.md).

| Stage | Count | Comparison history |
|---|---:|---|
| 01 | 28 | Gold expansion and direction. Baseline against prevalence, then six additions against baseline, each for AUC and Brier loss. |
| 02 | 70 | Five markets and seven models, two metrics. Single-input and full fits against prevalence, rolling and recalibrated fits against fixed. Includes the gold baseline replication. |
| 03 | 40 | Four single-input designs against the fixed full model on five instruments, two metrics. |
| 04 | 18 | Model and hour-only precision against prevalence at three bucket sizes for three instruments. |
| 05–07 | 54 | Precision and recall at three bucket sizes for three instruments against hour, event-day and release-timing benchmarks. |
| 08 | 24 | For each of three markets, non-event AUC against chance plus seven precision contrasts against non-event prevalence. |
| 09 | 12 | Three markets, two calendar screens, two metrics on matched hours against the unsplit hour-of-week benchmark. |
| Total | **246** | **49 original one-sided AUC randomizations and 197 reconstructed two-sided week-based tests.** |

The count covers recoverable 2025 contrasts. Descriptive summaries, equivalent displays, self-comparisons, case inspections and planning projections have no extra comparison p-value. Unrelated studies, other calendar years and prospective data are outside the inventory. Undocumented choices cannot be counted. Dependent hours and common market moves also limit what the count tells us.

The [methods](scope.md) explain the calculation. The displayed ledger preserves the original IDs, effect signs, raw and adjusted values and omits the old binary verdict column. Positive effects favor the named method. Brier reduction equals reference loss minus method loss. Effects are in 0–1 units. Historical intervals and adjusted p-values come from different calculations.
