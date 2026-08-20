# Factor `7e720679` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`0e908435`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
This model addresses the excessive turnover and lack of nuance in previous strategies by moving from binary comparisons to a continuous, liquidity-adjusted VWAP-to-Close reversal mechanism. By smoothing the signal with an EMA and incorporating an overnight gap component, it creates a robust, low-churn factor that aligns with the market-residual forward return.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (1942) is excessively high... Introduce DECAYLINEAR or EMA to smooth the factor
- [mechanism_shift][beneficial][high]: Replace with a price-volume interplay mechanism like VWAP-to-Close ratio...
- [new_mechanism][beneficial][high]: Incorporate overnight gap information (close_prev to open_curr)...

## Concrete changes from the parent
1. **Replaced binary boolean factor with a continuous VWAP-to-Close reversal signal smoothed by an EMA.** — Binary factors create high turnover due to threshold flipping; a continuous ZSCORE-normalized signal provides a gradient that stabilizes the rank-ordering and reduces transaction costs.
2. **Incorporated an overnight gap component (Open/Close ratio) to capture mean-reversion signals.** — Daily opening gaps provide significant information about overnight sentiment that intraday metrics ignore; combining this with the VWAP reversal improves the capture of persistent alpha.
3. **Applied an EMA smoothing layer to the composite factor.** — High autocorrelation is critical for keeping turnover low in long-only books; EMA smoothing enforces consistency across daily bars, reducing the turnover regularizer penalty.

