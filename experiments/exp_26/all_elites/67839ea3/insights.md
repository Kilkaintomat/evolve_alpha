# Factor `67839ea3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`6cd84bd7`; inspirations=`76236a91`, `c3dd2a89`

## Why this mutation
Used Parent 2's microstructure approach while integrating a long-term risk measure and regime-gating mechanism to address the observed churn and consistency issues. This synthesis aims to preserve alpha-generating microstructure signals while forcing more responsible turnover through longer-horizon volatility scaling.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- [strategy_mutation][beneficial][medium]: Replace the simple 20-day volatility scaling (TS_STD) with a longer-term risk measure (e.g., 60-day) to prevent the alpha from being dominated by transient volatility spikes.
- [policy_bias][beneficial][high]: The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.

## Concrete changes from the parent
1. **Increased signal smoothing depth and introduced 60-day volatility scaling; specifically changed EMA span from 30 to 90 and TS_STD window from 20 to 60.** — High churn is the primary drag on net fitness; longer windows and more stable risk normalization force the signal to be more selective, reducing turnover costs and improving risk-adjusted returns.
2. **Introduced USDRUB trend-based regime gating; modulate signals by a tanh-transformed 60-day USDRUB trend.** — Provides a structural brake during volatile macro environments, addressing the poor consistency (negative Martin recency) and keeping the strategy invested only in more predictable regimes.

