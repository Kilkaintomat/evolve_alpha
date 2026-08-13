# Factor `7f47050d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`49183919`; explore=`148727d0`; inspirations=`bb5947ca`, `9e17db4e`

## Why this mutation
I am introducing a liquidity-aware microstructure mechanism by incorporating a volume-weighted turnover ratio, which acts as a filter to differentiate from pure momentum signals (addressing style_max_corr). To fix the high autocorrelation and sluggishness, I am replacing the heavy 20-day EMA with a more responsive 10-day decay-weighted momentum and explicitly adding a gap-based component to capture overnight information flow.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity weight (turnover / price_change_abs) to down-weight illiquid, high-noise assets.** — This reduces style correlation by conditioning the signal on actual trading difficulty, preventing the factor from being a pure momentum clone and improving signal quality for liquid assets.
2. **Shifted from long-window EMA(20) smoothing to a more responsive DECAYLINEAR(10) window.** — This directly addresses the high factor_autocorr_raw (0.978) by increasing signal reactivity, allowing the factor to capture short-term information decay more effectively.
3. **Added an explicit Overnight Gap component (Open / Prior Close) to the multi-factor signal assembly.** — Gap components capture overnight sentiment shifts that are uncorrelated with intraday momentum, diversifying the alpha mechanism and improving RankIC.

