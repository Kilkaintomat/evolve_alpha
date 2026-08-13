# Factor `fac46289` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5442f4cd`; explore=`9ac28948`; inspirations=`f39c5d53`, `1a81f1b3`

## Why this mutation
The parent program suffers from high turnover (97.1) and high style correlation (0.792). I introduced a relative volume filter for the imbalance signal and a cross-sectional ZSCORE normalization for the gap alpha to dampen noise and improve signal consistency, while increasing the smoothing EMA to 15 to lower turnover and stabilize the signal.

## Insights used
- High turnover (97.1) penalizes fitness; factor_autocorr_raw is 0.871, below the 0.9 threshold. Increase EMA window in step 8 or add a Rank-based turnover constraint to force slow, persistent signal evolution.
- The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.
- The gap_alpha (step 1) currently adds raw values. The impact is diluted; scale this by the cross-sectional ZSCORE to ensure the gap-reversal signal is comparable in magnitude to the momentum component.

## Concrete changes from the parent
1. **Replaced absolute volume with relative turnover (val / 20-day MA) in microstructure imbalances.** — Absolute volume is often biased by liquidity trends; relative volume isolates abnormal flow shocks, making the signal more robust to structural market shifts.
2. **Standardized component alpha signals using cross-sectional ZSCORE before aggregation.** — Raw add-in signals like gap_alpha have different scales; ZSCORE normalization ensures components are weighted meaningfully in the composite signal, preventing one noisy component from dominating the ranking.
3. **Increased signal smoothing EMA lookback from 5 to 15 bars.** — Higher smoothing reduces signal churn and improves the rank autocorrelation, directly addressing the excessive turnover penalty observed in the lineage.

