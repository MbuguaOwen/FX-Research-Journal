# Nearby FX expiries during a forecast of unusually large movement

**Exploratory historical study · 21 December 2026 EAT · Version 1**

This is a retrospective question suggested after seeing earlier FX studies, thresholds and the 10 and 21 December examples. It cannot validate a model or change the held trial. No order logic, notifications or recommendation may use a strike. Keep candidate matches, price paths and comparisons in Research. An archived public board remains a record of what was listed.

## Question and sample

Does the nearest timely listed strike see more pre-cut touches than an equally distant mirror price when six-hour expansion probability is high? Describe what happens after contact. Use EUR/USD and USD/CAD separately. Gold has no comparable FX board. Use the frozen 2025 Dukascopy review and the November to 20 December 2026 MT5 replay, restricted to scheduled scores when a schedule flag exists. Do not pool a second feed's copies of the same windows. Exclude new live forecasts and their outcomes. Use the model's unrounded 2024 cutoffs. Never substitute a ranked top bucket.

Join only an InvestingLive board for the same date and pair, dated before or at forecast start. Use 10 a.m. America/New_York for the cut including daylight saving. Use the last known modification time where available. Only starts strictly before the cut with the cut strictly before the six-hour end qualify. One observation per pair and local expiry date, at the first qualifying high start after publication. If no valid level is near then, do not retry another hour. This removes overlapping windows within a date. The two pairs can share the same macro news. Report a count of distinct dates. The board archives were obtained later. Dates and publication metadata cannot rule out silent edits.

## Selection before reading outcomes

Verify strikes from the original local image or dated text. Use exact strikes in the expiry-day row only. No preview, inferred range midpoint, OCR-only level or amount filter. Log unreadable, missing, ambiguous and empty boards. Exclude a pair if an ambiguous mark or band prevents a reliable nearest-level comparison. Do not infer that unlisted expiries are zero.

Use the last completed minute bid, and the original expansion distance of 1.5 times the model's six-hour volatility in price units. Near means absolute distance no greater than this amount, inclusive. Keep the full list of near levels for a descriptive audit. Select the nearest one with lower strike breaking exact ties. An initial distance of one pip or less is already in the zone and excluded from the comparison. Reflect the selected strike about the start bid. Exclude a mirror within two pips of any listed point for the same pair. A pip is 0.0001 on both markets. Freeze the dated selections with a digest before touching any forward path.

## Fixed measurements

Use complete one-minute bid bars beginning at the forecast start and ending immediately before the cut. Any missing or invalid bar censors the entire paired window. A touch requires a bar high-low interval intersecting the level plus or minus one pip. A gap jumping fully over a zone without contact is ambiguous and censors that pair. The primary descriptive statistic is the difference in touch shares on the same eligible dates. Show both touched, strike only, mirror only and neither. Show Wilson 95% intervals for marginal shares. These intervals do not account for dependence across news dates. No significance test or feature search.

After first contact, measure from the central level, positive toward the starting price. If either five-pip barrier is reached in the contact minute, classify the reaction as ambiguous. Otherwise inspect the next 30 complete minutes, truncated at expiry. Report bounce for five pips back toward the start first, through for five pips in the other direction first and ambiguous if both are first hit within one minute. If neither is reached, record unresolved or short follow-up if the cut intervenes. Report maximum excursions in both directions using those subsequent minutes only. Never infer intrabar order. These measurements concern price paths, with no execution or profitability claim.

## Reporting boundary

Show attrition, study records and separate pair totals even for weak or sparse results. A historical result cannot promote a strike into a regular forecast or alert. A fresh-date protocol, prospective evidence and the owner's separate approval are required before any such change. Keep the raw board archive distinct from this research. Do not change the original forecast scores, trial files or earlier dated reports.
