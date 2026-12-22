# Understanding the FX expansion model

This guide explains what the frozen FX model predicts, which inputs it uses, how the weekday/hour benchmark differs from it, and what the historical EUR/USD result does and does not establish.

## In brief

The model estimates the probability that a market will make an unusually large move during the next six hours. It predicts **movement size, not direction**. It is a fixed logistic model fitted using 2024 data. Its scores are intended to rank windows by expansion risk; they are not trading instructions, price targets, or guarantees.

## What counts as an expansion?

For a forecast beginning at time *t*, the outcome window is the following six hours. The outcome is positive when the observed price excursion in either direction reaches at least 1.5 times the model's six-hour expected-move estimate. The forecast is evaluated against the subsequent observed outcome; it does not say whether the move will be up or down.

The live calculation uses completed market data available before the forecast start. The expected-move estimate is derived from the previous bid close and recent five-minute returns. The frozen procedure uses up to 288 valid UTC-aligned five-minute log returns from the previous 96 hours, and requires six consecutive active closes for each return. Data sufficiency and market-session checks are eligibility requirements, not additional predictive features.

## Model inputs

The frozen 2024 logistic model uses:

1. **UTC weekday**
2. **UTC hour**
3. **Log relative volatility**
4. **US payrolls flag**
5. **US CPI flag**
6. **Scheduled FOMC rate-decision flag**

Each event flag indicates whether that scheduled announcement falls in the forecast's six-hour window. The flags encode the schedule only; announcement results, surprise sizes, speeches and unscheduled news are not model inputs.

The event flags are genuine model inputs in the full forecasting system. However, the historical EUR/USD comparison discussed below excluded windows containing those three scheduled event types. On those evaluated windows, the three flags were therefore off and cannot explain the model's advantage in that particular comparison.

Spread and other feed or session checks may be recorded for data-quality verification. The protocol does not list them as model predictors. Exact coefficient values and detailed encoding/normalization parameters are not reproduced in this guide; the frozen model and its transformations are identified by hashes in the research protocol.

## What the weekday/hour benchmark is

The **weekday/hour reference is a separate comparison method**, not the model's target and not a model that the logistic model was trained to imitate.

For each instrument, it uses the observed 2024 expansion frequency for that UTC weekday and hour as its score. The frozen model was fit on 2024 outcomes using its listed inputs. In the 2025 evaluation, both methods then scored the same eligible hours and were compared with what actually happened.

In the release-excluded EUR/USD comparison, the reference was the unsplit 2024 weekday/hour rate. The model retained weekday and hour inputs, but also used volatility information. Since the event flags were off in the selected sample, this result compares the full model score against the historical weekday/hour-rate score; it does not isolate the causal contribution of volatility or any single feature.

## How to read the EUR/USD result

The reported 2025 core comparison was:

| Measure | Result |
|---|---:|
| Frozen model AUC | 69.43% |
| Weekday/hour reference AUC | 65.73% |
| Paired AUC difference | +3.70 percentage points |
| 95% interval for the difference | +1.52 to +5.97 percentage points |
| Paired EUR/USD hours | 4,037 |
| Observed expansions | 1,161 |

**AUC measures ranking ability.** An AUC of 69.43% does not mean that 69.43% of forecasts were correct. In plain language, it summarizes how often the score ranks an expansion window above a non-expansion window, with half credit for ties. The +3.70 figure is the model's AUC minus the benchmark's AUC; the interval describes uncertainty in that paired difference. It is not a percentage-point increase in accuracy or expected return.

The model ranked these historical windows better than the benchmark in this sample. The result does not show that the model predicts direction, is profitable, or will retain that advantage in future data.

## Important evidence limitations

- This is a retrospective 2025 result, not a prospective trial result.
- The project examined many historical comparisons and selected markets and questions after inspecting results. The inventory records 246 comparisons. For this core EUR/USD contrast, the unadjusted comparison was positive, but the reported Holm-adjusted value across the exploratory comparison set was **0.343**. That adjustment is a warning that the result is not strong confirmatory evidence after accounting for the broader search.
- The 2025 data informed development and selection. It should not be treated as independent validation.
- The proposed prospective trial is still **on hold and unapproved**. The protocol requires a separately approved start and fresh prospective observations. A positive historical AUC does not authorize the trial or trading.
- The model is frozen. Changing features, thresholds, calendars or transformations would make it a different model and require a separately reviewed protocol.

## Related research records

- [Proposed co-primary protocol](data/PROTOCOL_COPRIMARY_V3.md) — frozen model, inputs, calendar rules, trial requirements and hold status.
- [USD/CAD protocol draft](data/PROTOCOL_USDCAD_V2.md) — complementary description of the original volatility calculation and event inputs; also unapproved.
- [Historical EUR/USD comparison results](data/non_event_comparison.csv) — AUCs, paired difference, interval and comparison identifiers.
- [Historical comparison inventory](data/comparison_inventory.md) — scope and limitations of the 246-comparison search.
- [Project README](README.md) — journal pages, workflow, research archive and current status.
