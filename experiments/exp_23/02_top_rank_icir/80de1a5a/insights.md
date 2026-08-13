# Factor `80de1a5a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ebb5952d`; explore=`c5f7696d`; inspirations=`12539f1a`, `64d429af`

## Why this mutation
The signal suffers from high turnover and weak beta-orthogonality. I introduced an asymmetric turnover-sensitivity constraint and a liquidity-beta lead-lag mechanism to improve signal persistence and market neutrality, while recalibrating the volatility scaler to avoid excessive alpha dampening.

## Insights used
- strategy_mutation: The signal combines four diverse mechanisms, but market-neutrality is currently weak (b2_sharpe = 0.957). Focus on strengthening the beta-orthogonal component by enhancing the residual momentum definition with non-linear macro-factors.
- new_mechanism: Implement a 'liquidity-beta' lead-lag mechanism using the correlation between stock turnover shocks and market-wide liquidity shocks to identify names prone to mean-reversion during market stress.
- policy_bias_optimization: Martin recency is negative (-2.475), indicating profit instability. The current vol_scaler (1/TS_STD) might be over-dampening volatility in periods where trend persistence actually increases alpha potential.

## Concrete changes from the parent
1. **Integrated an asymmetric turnover-rank penalty to reduce autocorrelation.** — High turnover erodes fitness via the regularizer penalty; by penalizing name-specific turnover rank, we improve the signal's stability.
2. **Implemented a liquidity-beta lead-lag factor using the interaction of turnover shocks and market liquidity beta.** — Capturing latent liquidity risk through turnover divergence allows for better identification of mean-reverting regimes, enhancing b2_sharpe.
3. **Modified the inverse-volatility scaler to a non-linear power transform (signed square root) instead of pure inversion.** — Pure inverse-volatility over-dampens high-volatility alpha; a softer power-scaling approach preserves alpha participation during volatile regimes.

