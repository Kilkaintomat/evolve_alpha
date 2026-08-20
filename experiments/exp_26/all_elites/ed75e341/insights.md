# Factor `ed75e341` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3560185a`; explore=`c04241f9`; inspirations=`1ed12cfa`, `cca90676`

## Why this mutation
I aim to improve the fitness by stabilizing the high signal turnover and capturing more robust microstructure signals. By combining a momentum-damped reversal mechanism with a liquidity-tilt, I reduce the reliance on noisy signs while diversifying the alpha mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- volatility_scaling

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 60 to 120 bars.** — High annual turnover (123.8) was significantly eroding fitness; a longer smoothing window stabilizes the signal and reduces trade churn, which is expected to lower the turnover regularizer cost.
2. **Replaced the sign-based gap mismatch trigger with a correlation-based lead-lag interaction between intraday returns and market-wide liquidity shocks.** — Sign-based triggers are often noisy and lead to whipsaw trades. A correlation-based approach captures persistent microstructure friction, improving the robustness of the mean-reversion signal.
3. **Modified Parkinson volatility scaling from TS_RANK to a non-linear inverse scaling: 1.0 / (TS_STD(p_vol, 20) + 1e-9).** — Non-linear scaling penalizes outliers more effectively than ranking, which collapses the signal space. This preserves the relative signal intensity during regime shifts while keeping risk stable.

