# Factor `4ada76cd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e21a63bf`; explore=`4a6086fc`; inspirations=`31e8b761`, `892fab0c`

## Why this mutation
I integrated a volume-conditioned reversal mechanism with macro-regime filtering to address the high turnover and weak IC observed in the parents. By replacing raw price correlation with a liquidity-aware VWAP-pressure metric and normalizing components with ZSCORE, I expect to improve RankICIR and reduce turnover costs.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax. Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- The 20.0 multiplier on the second leg dominates the factor. Use ZSCORE instead of SCALE to normalize the magnitude of the two components and prevent component dominance.
- The strategy lacks macro-conditioning. Multiply the final factor by the sign of the recent 20-day trend of USDRUB to capture regime-specific performance shifts.

## Concrete changes from the parent
1. **Implemented component normalization using ZSCORE instead of SCALE to balance signal contributions.** — Parent 1 had a dominant 20x multiplier on one leg. Normalizing both legs with ZSCORE ensures equal weight, preventing one component from overpowering the other and improving the risk-adjusted performance.
2. **Integrated macro-conditioning via the trend of USDRUB.** — Integrating the 20-day USDRUB trend sign provides a macro-regime filter, which helps the model adapt to different market volatility environments, addressing the lack of macro-context in pure price/vwap models.
3. **Increased look-back windows and added EMA smoothing for signal persistence.** — High turnover (48.2) was identified as a primary fitness drain. Expanding look-back windows to 60-120 days and applying EMA smoothing directly targets the high turnover regularizer.

