# Factor `45d94de8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`ebbd9cde`; inspirations=`62137944`, `48bc6f91`

## Why this mutation
I am combining the robust overnight gap reversal mechanism with intraday liquidity and price stability filters. This approach addresses the high-turnover weakness of previous models by introducing non-linear volume filtering and volatility-based scaling, aiming to improve signal persistence and reduce execution costs.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness.
- Incorporate intraday price-range metrics (e.g., Parkinson volatility or High-Low range) as a conditioning variable to normalize the gap signal by local intraday volatility.
- Introduce a non-linear volume filter (e.g., exponential or step-function) to ignore low-conviction noise while capturing high-conviction liquidity-driven reversals.

## Concrete changes from the parent
1. **Introduced non-linear volume scaling for gap-reversal signals and normalized by intraday price range.** — Standard volume ratios often over-dampen high-conviction signals; using a non-linear approach (square root of the ratio) allows for more nuanced conviction filtering, while Parkinson volatility normalization makes the signal robust to market-wide volatility regimes.
2. **Switched from simple DECAYLINEAR(90) to a signal persistence wrapper with volatility-adjusted thresholding.** — This reduces annual signal turnover by filtering out small, noisy updates, effectively increasing the information horizon of the alpha while protecting against high-churn costs.

