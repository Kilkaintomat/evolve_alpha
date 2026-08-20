# Factor `83da0d03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`be08b9aa`; explore=`d7afff91`; inspirations=`cf1fd631`, `53e4ac03`

## Why this mutation
This mutation stabilizes the high-turnover strategy by extending reversal lookbacks (from 5d to 21d) and introducing a nonlinear ZSCORE transformation to dampen outlier-driven noise. By incorporating a macro-conditioned signal (USDRUB trend), we aim to improve RankIC robustness across different market regimes, directly addressing the volatility in historical PnL metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias

## Concrete changes from the parent
1. **Increased the reversal component window from 5 to 21 days for improved signal stability.** — High turnover was identified as a primary performance drag; a longer reversal lookback reduces signal churn while maintaining sensitivity to medium-term mean reversion.
2. **Applied ZSCORE transformation instead of rank-based scaling for feature normalization.** — ZSCORE preserves information about outlier magnitude, which helps differentiate high-conviction signals from noise, reducing the sensitivity of the final ranking to idiosyncratic price spikes.
3. **Incorporated a 20-day USDRUB relative return as a macro-conditioning gate for trend signals.** — Adding exogenous macro-context helps the factor adapt to regime shifts common in specific markets, improving the consistency of trend-following signals versus pure idiosyncratic momentum.

