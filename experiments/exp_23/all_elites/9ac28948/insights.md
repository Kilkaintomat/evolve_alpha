# Factor `9ac28948` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95de52fc`; explore=`54cb441a`; inspirations=`ed4f1acf`, `96769784`

## Why this mutation
The current signal suffers from high turnover and rigid component weights, leading to inconsistent performance (Martin recency -1.979). I introduced a continuous sigmoid liquidity gate to replace the binary threshold and a Corwin-Schultz spread penalty to mitigate execution costs, while allowing the signal to better adapt to market regimes.

## Insights used
- High factor_autocorr_raw (0.933) indicates excessive inertia. The current EMA(10) smoothing is too aggressive; shorten or remove smoothing to increase reactivity and capture faster alpha, improving RankICIR.
- The Amihud liquidity gate currently uses a binary condition (amihud_rel < 1.0). Replace binary thresholding with a continuous sigmoid function to avoid abrupt signal drops during moderate liquidity shifts.
- Add a Corwin-Schultz spread estimator to the mechanism to explicitly penalize stocks with widening spreads, as turnover_reg is high (0.176); this captures liquidity risk not present in current inputs.

## Concrete changes from the parent
1. **Replaced the binary liquidity gate with a continuous sigmoid function for smoother signal adjustment.** — Binary thresholds create 'cliff' effects in trading weights that increase turnover and noise. A sigmoid function allows signal conviction to decay gracefully as liquidity deteriorates, which preserves rank stability while avoiding illiquidity.
2. **Integrated a Corwin-Schultz spread estimator as an explicit penalty term in the signal construction.** — High spread is a reliable indicator of execution friction. Including this directly in the alpha factor penalizes names that are expensive to trade before the harness incurs those costs, directly reducing the impact of the turnover regularizer.
3. **Shortened the EMA smoothing window to increase signal reactivity.** — The previous EMA(10) was too sluggish given the high autocorrelation. Reducing the window allows the factor to capture short-term microstructure alpha more effectively, improving the RankICIR.

