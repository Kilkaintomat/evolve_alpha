# Factor `70e7d9ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c2d51213`; explore=`fbbe88a5`; inspirations=`a85a3af2`, `50419b31`

## Why this mutation
This model abandons high-frequency noise from the GTJA #94 and #74 families in favor of a robust VWAP-based pressure metric combined with a medium-term liquidity-adjusted trend. By using a 63-bar rolling window and normalizing by median turnover, it targets institutional flows while maintaining a low turnover profile.

## Insights used
- Replace the indicator function (v * sign(ret)) with a range-based vol metric like Parkinson volatility or relative high-low distance, which captures institutional 'footprints' without relying on raw volume spikes.
- Incorporate 'turnover / median(turnover, 60)' to penalize names with transient volume spikes that often distort simple flow-based factors, improving stability.
- Introduce price-volume interplay such as 'abnormal volume' (current volume vs 60-day mean) or 'VWAP pressure' (close / vwap - 1) to replace noisy rolling correlations that currently yield near-zero IC.

## Concrete changes from the parent
1. **Implemented a VWAP-pressure mechanism scaled by relative turnover.** — VWAP pressure (close/vwap - 1) captures intraday execution bias, and normalizing by median turnover isolates sustainable institutional behavior from transient retail noise.
2. **Transitioned from 30-day raw sums to a 63-day liquidity-normalized trend.** — Expanding the window reduces turnover and sensitivity to daily volatility, aligning the signal's information horizon with the institutional trading patterns prevalent in the beta-neutral book.

