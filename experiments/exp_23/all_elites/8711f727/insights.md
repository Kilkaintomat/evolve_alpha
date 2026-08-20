# Factor `8711f727` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ff58441d`; explore=`94dd0eae`; inspirations=`7c11e029`, `8481d939`

## Why this mutation
The current signal suffers from high turnover and noise in the microstructure components. To improve, I am replacing the static Amihud scaling with a volatility-aware dynamic denominator and introducing a Corwin-Schultz microsecond friction proxy to stabilize the alpha signal and reduce churn.

## Insights used
- turnover_optimization
- new_mechanism
- liquidity_adaptation

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimator as a microstructure friction proxy.** — High/low ratios over 2 days provide a more robust, non-parametric measure of liquidity friction than pure Amihud, reducing reliance on volatile volume data.
2. **Replaced static scaling constants with dynamic volatility-based denominators.** — Dampening signals during high-volatility regimes reduces noise and prevents signal spikes, directly improving the signal-to-noise ratio and lowering turnover costs.

