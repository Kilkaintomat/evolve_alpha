# Factor `6ac45ba5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d72c9034`; explore=`5b023ca6`; inspirations=`856b7297`, `5da6211e`

## Why this mutation
To address high turnover and poor signal consistency, I replaced the fast EMA(10) with a structural DECAYLINEAR(20) and incorporated a more robust Amihud-style illiquidity measure. This dual strategy lowers churn while capturing microstructure frictions that are less style-correlated, addressing both rigidity and churn-driven turnover costs.

## Insights used
- [turnover_reduction][harmful][high]: Factor autocorr (0.991) and signal turnover (23.1) are excessive. EMA(10) is too slow to react but too fast to stabilize, causing high churn.
- [mechanism_innovation][beneficial][high]: The factor relies on simple returns and correlations. Incorporate Amihud liquidity or Corwin-Schultz spread to capture microstructure frictions.
- [style_diversification][rigid][medium]: Style_max_corr (0.817) indicates high overlap with existing momentum/reversal styles.

## Concrete changes from the parent
1. **Replaced EMA(10) smoothing with DECAYLINEAR(20) to enforce more robust, persistence-oriented signal decay.** — High turnover (23.1) and high autocorr (0.991) indicated that the previous signal churned too much at the margin; extending the decay window stabilizes the cross-sectional ranking and lowers transaction costs.
2. **Integrated an Amihud-style illiquidity measure (rolling median of absolute return divided by volume) into the composite signal.** — Integrating microstructure-based illiquidity provides a signal independent of traditional momentum, reducing style crowding (style_max_corr) and capturing risk-premia associated with trading friction.

