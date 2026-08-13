# Factor `d6cda5f1` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`54cb441a`; explore=`ad4747c2`; inspirations=`ed4f1acf`, `f145e0c5`

## Why this mutation
I am combining the liquidity-conditioned momentum approach from Parent 1 with the microstructure-aware spread proxy from Parent 2 to improve signal robustness. By replacing hard thresholds with a continuous sigmoid gate and adding a Corwin-Schultz spread estimator, I expect to reduce turnover and enhance the RankICIR, addressing the identified issues with excessive inertia and poor Martin recency.

## Insights used
- High factor_autocorr_raw (0.933) indicates excessive inertia. The current EMA(10) smoothing is too aggressive; shorten or remove smoothing to increase reactivity and capture faster alpha, improving RankICIR.
- Replace binary thresholding with a continuous sigmoid function to avoid abrupt signal drops during moderate liquidity shifts.
- Add a Corwin-Schultz spread estimator to the mechanism to explicitly penalize stocks with widening spreads, as turnover_reg is high (0.176); this captures liquidity risk not present in current inputs.

## Concrete changes from the parent
1. **Implemented a sigmoid liquidity gate for Amihud shocks and added a Corwin-Schultz spread estimator.** — Binary thresholds create discontinuity in signals during regime shifts; continuous sigmoid gates provide smoother transitions. The Corwin-Schultz spread proxy provides a structural measure of microstructure cost, which helps filter out stocks that are likely to suffer from slippage, thereby optimizing for the turnover regularizer.
2. **Reduced EMA smoothing window from 10 to 5 and integrated cross-sectional RANKing for constituent signals.** — Excessive smoothing dampens alpha signals in fast-moving regimes. By shortening the EMA window, we increase reactivity, and by ranking individual components before combination, we ensure that the signal construction is cross-sectionally stable regardless of the magnitude of the underlying inputs.

