# Factor `c66cb8ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c91978df`; explore=`d19b26f9`; inspirations=`e6e8cf89`, `3ffe28b3`

## Why this mutation
I am shifting the mechanism away from high-frequency microstructure signals ('vwap_divergence') that currently drive excessive turnover, moving toward a more persistent momentum-liquidity composite. By introducing a smoother cross-sectional liquidity weight and aligning the signal horizons, I aim to improve both the Martin ratio and signal stability.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (188.8) significantly penalizes fitness. The current mechanism relies on noisy microstructure signals that cause frequent re-rankings. Swap frequent turnover components for slower, trend-following path quality measures.
- [threshold_tuning][fragile][medium]: The Amihud-based liquidity filter (Step 7) is too aggressive, contributing to turnover. Replace the hard liquid/illiquid binary filter with a smooth cross-sectional weight (e.g., sigmoid) to dampen rank volatility.
- [policy_bias][fragile][medium]: FX regime adjustment (Step 4) using median FX volatility is decoupled from stock-specific behavior. Use 'beta-to-FX' as a sensitivity feature instead of a global multiplier to differentiate risk across names.

## Concrete changes from the parent
1. **Replaced hard binary liquidity filtering with a continuous sigmoid-based cross-sectional weight.** — Hard thresholds induce discontinuous rank jumps during liquidity regime shifts. A continuous sigmoid weighting mechanism ensures smooth changes in signal allocation, reducing turnover and improving factor stability.
2. **Replaced global FX volatility scaling with a local beta-to-FX sensitivity measure.** — Applying a global multiplier over-corrects for macro regimes. Calculating individual sensitivity (beta) to FX volatility allows the factor to differentiate idiosyncratic risk across names, focusing the signal on names with appropriate risk exposure.

