# Factor `e0372d85` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a53e439`; explore=`9160d41e`; inspirations=`62137944`, `2ac23c54`

## Why this mutation
I am replacing the noisy EMA(40) with a DECAYLINEAR(120) to significantly dampen turnover and address the high regularizer penalty. I also replace the raw VWAP divergence with a volume-weighted Amihud-style liquidity proxy to better capture microstructure frictions.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- VWAP divergence (close-vwap)/close is a noisy microstructure proxy. Replace or augment with volume-weighted indicators like volume-price correlation or Amihud illiquidity to capture more structural liquidity information.

## Concrete changes from the parent
1. **Switched from EMA(40) to DECAYLINEAR(120) for signal smoothing.** — The shorter EMA window resulted in excessive churn and high turnover penalties. A 120-bar decay window enforces persistence, reducing turnover while preserving the information horizon.
2. **Replaced simple VWAP divergence with a volume-weighted turnover-price anomaly.** — The noisy price-vwap divergence was replaced by the ratio of turnover to price volatility, acting as a structural liquidity measure that is less sensitive to intraday noise.

