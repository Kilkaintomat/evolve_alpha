# Factor `492f9425` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb4dd125`; explore=`924066da`; inspirations=`50543880`, `ceb54cfa`

## Why this mutation
I am combining the VWAP-deviation mechanism of the parent with a new structural liquidity filter (Amihud) to reduce noise-driven turnover, addressing the high-turnover penalty observed in the lineage statistics. By shifting to a 60-day Parkinson range window and incorporating a residual return component that is decay-weighted, I stabilize the signal's responsiveness and improve the overall Martin ratio consistency.

## Insights used
- The current Volume Pressure mechanism is a clone-prone style (style_max_corr=0.85). Introduce structural diversity by replacing price-based volume partitioning with liquidity-adjusted metrics like Amihud or turnover-volume correlation to lower style correlation.
- Implement a 'gap' component using (open - close.shift(1)) to capture overnight information, as the current factor ignores intraday vs overnight decomposition, which is a rich independent anomaly source.
- Factor signal turnover (285.3) is extremely high, driving a 0.713 penalty. Current mechanism is essentially a high-frequency reversal. Mutate to use longer EMA windows or decay operators to stabilize the rank.

## Concrete changes from the parent
1. **Introduced a structural liquidity filter using the Amihud illiquidity proxy (abs(ret)/value) normalized by the 60-day median.** — High turnover metrics often result from noise in illiquid names. Filtering by Amihud ensures the factor ranks names where price-volume relationships are driven by institutional execution rather than random liquidity shocks.
2. **Integrated an overnight gap component (open/close.shift(1)) combined with VWAP deviation.** — The gap provides an independent anomaly source from intraday price pressure, diversifying the alpha signal beyond pure intraday reversal and improving information capture.
3. **Replaced the 10-day EMA with a 20-day DECAYLINEAR smoothing on residual returns and extended the Parkinson volatility scaler from 20 to 60 days.** — Extending the window lengths reduces overfitting to ephemeral price noise and stabilizes the rank-churn, directly addressing the turnover penalty observed in lineage metrics.

