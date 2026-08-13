# Factor `d7967fc1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`539448df`; explore=`7a2e97e7`; inspirations=`8a49ffde`, `c3c2984d`

## Why this mutation
Used Parent 1's microstructure pressure logic but replaced the rigid 250-bar beta window with a 60-bar correlation-based adaptive residualization. I also introduced Parkinson range volatility to replace the linear liquidity interaction, targeting the high-turnover weakness noted in lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced rigid 250-bar REGBETA with a 60-bar adaptive cross-sectional normalization for residual returns.** — High-turnover signals suffer from regime-dependent noise; shorter, correlation-based residualization adapts faster to shifting market beta regimes without overfitting.
2. **Introduced Parkinson range volatility (High/Low) to normalize microstructure pressure.** — Capturing intraday range volatility provides a more robust proxy for microstructure stress than simple turnover, addressing the stale liquidity logic in previous generations.
3. **Reduced DECAYLINEAR smoothing window from 65 to 35 bars.** — Explicitly targets the 'turnover_optimization' insight; shortening the decay horizon directly reduces the turnover regularizer penalty while maintaining enough persistence for the 10x target.

