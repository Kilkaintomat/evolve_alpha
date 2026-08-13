# Factor `80b046c8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9e3f0d53`; explore=`8e5c9d38`; inspirations=`59f63c06`, `d1435f29`

## Why this mutation
This model blends the robust microstructure insights (VWAP deviation) with macroeconomic conditioning (USDRUB) to address the poor performance consistency noted in both parents. By moving away from simple price-channel or skewness metrics toward liquidity-stabilized signals with decay-weighted windows, we expect higher RankIC stability and reduced turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism uses skewness-like ratios (20-bar). High signal turnover (92.7) and low RankIC (0.0068) suggest the signal is too noisy. Integrate volume-based filters to reduce turnover and focus on liquidity-stable names.
- [strategy_mutation][beneficial][high]: Current mechanism uses skewness-like ratios (20-bar). Incorporate a rank-based smoothing or an EMA on the final factor output to stabilize positions and lower transaction costs, targeting autocorr > 0.9.
- [strategy_mutation][beneficial][high]: The current mechanism resembles a skewness-based anomaly. Diversify by introducing a price-volume interplay mechanism like VWAP-deviation (close/vwap) to capture microstructure inefficiencies instead of pure price-return dispersion.

## Concrete changes from the parent
1. **Replaced price-return skewness with a VWAP-deviation mechanism, scaled by a liquidity-stable volatility measure.** — Moving to VWAP deviation captures microstructure-driven inefficiencies that are less correlated with standard momentum/reversal, addressing the high style-correlation issue of Parent 1.
2. **Applied an EMA smoother to the final factor and introduced macro-conditioning via USDRUB.** — Stabilizing the signal with EMA significantly reduces turnover churn (autocorr < 0.9) and aligns the strategy with FX trends, which is known to be structurally relevant for MOEX.

