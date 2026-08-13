# Factor `8549a8a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb4dd125`; explore=`ceb54cfa`; inspirations=`50543880`, `15279d1a`

## Why this mutation
This factor combines microstructure execution anomalies (VWAP deviation/intraday drift) with a volume-weighted liquidity adjustment to differentiate from style-clones. By adding a beta-residualization component and replacing noisy EMA with a percentile-based volume rank, we target stability and improve cross-sectional alpha.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Beta-residualized the return-based signals by subtracting the product of market beta (REGBETA) and market returns.** — This ensures the factor ranks stocks based on idiosyncratic performance rather than systematic market beta, improving the beta-neutral book performance.
2. **Replaced simple moving averages with percentile-based volume scaling and microstructure-informed price ratios.** — Volume-percentile ranking is a more robust way to handle extreme volume spikes that bias standard EMA indicators, leading to more stable factor cross-sections.

