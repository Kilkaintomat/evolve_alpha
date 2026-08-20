# Factor `5a073994` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`afa901a8`; explore=`1f5e5aa4`; inspirations=`372753ca`, `a3c97a5c`

## Why this mutation
I synthesized the price-volume interaction mechanism from Parent 1's momentum flaws and the intraday wick analysis of Parent 2, while incorporating macro-conditioning (USDRUB) to address the lack of regime responsiveness. This robustifies the signal by using decay-weighted smoothing to lower turnover and Parkinson volatility for dynamic normalization.

## Insights used
- Current momentum-volatility blend is style-saturated
- Incorporate exogenous data context (e.g., USDRUB or brent)
- Turnover regularizer is high due to slow churn
- Replace simple lower-shadow ratio with an interaction of volume and price

## Concrete changes from the parent
1. **Implemented a macro-conditioned volume-price pressure factor using decay-weighted smoothing.** — By scaling intraday price pressure (wick-based) with relative volume and conditioning on USDRUB trends, we improve signal discrimination and regime responsiveness, while DECAYLINEAR reduces excessive turnover.
2. **Replaced static range normalization with dynamic Parkinson volatility scaling.** — Static epsilon-based normalization is brittle; Parkinson volatility (High-Low ratio) provides a robust, market-adaptive scaling factor for daily ranges.

