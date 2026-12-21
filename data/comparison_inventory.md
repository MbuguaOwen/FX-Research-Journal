# 2025 comparison inventory

Exploratory. The scope is all available 2025 range-expansion model reviews, including the initial gold direction branch and the USD/CAD selection process. The holdout, commissioning minutes, unrelated FX research and the December 2026 replay were excluded. See [the full 246-row list](comparisons_holm.csv) and [analysis rules](scope.md).

| Stage | Count | Included comparisons |
|---|---:|---|
| 01 | 28 | Gold expansion and direction. The baseline versus prevalence and six feature additions versus the baseline, each for AUC and Brier loss. |
| 02 | 70 | Five markets and seven models. Single-input and full fixed models versus prevalence, rolling and recalibrated models versus fixed, both metrics. The gold baseline replication is retained conservatively. |
| 03 | 40 | Four single-input models versus the full fixed fit on five instruments, for AUC and Brier loss. The rolling comparisons above are not repeated. |
| 04 | 18 | Model and static hour precision versus the full base rate at 10%, 20% and 30% for the three reviewed markets. These are the same null hypotheses as lift equal to one. |
| 05–07 | 54 | Precision and recall at three sizes for three instruments, model versus hour, event day and release timing. |
| 08 | 24 | Per instrument, non-event AUC versus 0.5 and seven precision comparisons versus non-event prevalence. Includes three reranked buckets, three intersections and the frozen cutoff. |
| 09 | 12 | Three instruments, two calendar exclusions, model versus hour on exactly matched hours for AUC and top-decile precision. |

All 49 original one-sided AUC p-values are preserved. The remaining 197 comparisons use approximate two-sided delete-week jackknife t tests reconstructed from paired predictions. The number of ISO weeks can overstate effective information for a sparse selection. Results are conditional on the observed rankings and repeated hours can describe one price move. Previous max-statistic results are preserved in a separate column. The Holm step-down uses the unadjusted p-values once. At 5%, 90 contrasts pass the numerical cutoff, including both directions of effect across the collection. Zero of the 12 new contrasts do. A small adjusted p-value does not imply a better model when the sign favors its comparator.

The historical reviews also tabulated single estimates and distributions without a specified null. These include calibration, counts, data coverage, static training support, category shares, event concentration, move percentiles, spreads and ratios, direction, continuation, calendar frequency and blind-review case inspections. They have no unique comparison p-value. Repeated charts, constant self-differences, equivalent transformations and the same result displayed in multiple reviews do not create extra tests. No deleted experiments or undocumented prior choices can be recovered from this inventory.

Effects in the CSV use 0–1 units. Positive values favor the named method. Brier reduction is reference loss minus method loss. Both scores are always computed on the same supported hours for the new comparisons. The percentile intervals are unadjusted. The p-values and intervals use different resampling approximations.
