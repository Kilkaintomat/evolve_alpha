# Factor `aaa2a6c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a7215e23`; explore=`6c191064`; inspirations=`6e4b446a`, `d5ba88f5`

## Why this mutation
This model blends the successful price-pressure mechanism from the high-performing parent with a lower-churn smoothing approach to mitigate turnover penalties while incorporating liquidity normalization. By replacing the brittle, high-churn short-term RSI mechanism with a robust, volume-weighted structural anomaly, we expect the factor to persist longer across market regimes and reduce trading costs.

## Insights used
- parameter_tuning(rigid)(high): EMA(22) smoothing is overly rigid for the price-pressure signal. The signal turnover of 69.9 is high; increasing the EMA window to 40-60 bars will reduce turnover and improve signal stability.
- mechanism_design(beneficial)(high): The signal combines price pressure and range volatility linearly. Introduce an interaction with liquidity, such as dividing the signal by ADV, to filter out noise in illiquid names.
- mechanism_replacement(harmful)(high): Replace RSI (dc / abs(dc)) with a slower, persistent metric like trailing 60-day turnover-adjusted momentum or Amihud liquidity-risk premiums to distinguish from saturated price-momentum families.

## Concrete changes from the parent
1. **Increased the signal smoothing window from 22 to 60 days to reduce turnover and align with low-churn structural anomaly targets.** — High turnover (69.9) in the previous iteration penalized fitness; increasing the smoothing parameter anchors the signal in longer-term behavior, which is more robust against execution execution noise and turnover costs.
2. **Integrated an ADV-based denominator to normalize price-based signals by stock liquidity.** — Normalizing by ADV reduces the influence of noisy, illiquid symbols that can create erratic signal spikes, improving the signal-to-noise ratio in the cross-section.

