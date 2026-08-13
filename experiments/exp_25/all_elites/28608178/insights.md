# Factor `28608178` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`539448df`; explore=`7a2e97e7`; inspirations=`d2521ab1`, `2b6d91ef`

## Why this mutation
Increased signal smoothing to address excessive turnover and adopted a more robust residualization mechanism to better isolate idiosyncratic alpha from macro-noise. This approach balances the need for stability (addressing the 75.0 turnover figure) with more sophisticated regime modeling.

## Insights used
- [turnover_optimization][rigid][medium]
- [mechanism_expansion][beneficial][high]
- [signal_refinement][fragile][medium]

## Concrete changes from the parent
1. **Extended the EMA smoothing window from 20 to 60 bars.** — The previous signal had excessive turnover (75.0), causing high transaction costs and negative fitness. Increasing the smoothing window significantly reduces churn, allowing the alpha signal to persist longer and lowering the turnover regularizer.
2. **Replaced the Brent-oil linear trend with a 60-day cross-sectional Rank correlation between returns and IMOEX market returns.** — The linear macro-modulator was noisy and contributed to negative fitness. A rank correlation approach robustly captures the sensitivity of stocks to market movements, providing a more stable regime-aware signal without the drawbacks of raw macro-price trends.
3. **Implemented ZSCORE normalization on the combined signal components.** — Applying ZSCORE per bar ensures that the signal components are scale-invariant and prevents large outliers from dominating the cross-sectional rank, leading to better stability in the final alpha factor.

