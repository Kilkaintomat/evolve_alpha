# Factor `d4a8c412` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cf3b6caa`; explore=`f0a0d89a`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
I am replacing the RSI-style price ratio, which suffers from high noise and style-cloning, with a structural liquidity-macro interaction mechanism. By combining Amihud illiquidity with a macro FX trend, the factor targets persistent structural risk premia rather than transient price momentum, addressing both the turnover and style correlation issues identified in the lineage.

## Insights used
- strategy_mutation
- new_mechanism
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the RSI-based price ratio with a macro-conditioned Amihud illiquidity measure.** — The original RSI-style factor was a style clone with excessive turnover. Amihud illiquidity, when interacted with macro FX trends, captures structural frictions that evolve slowly, reducing turnover while providing unique, non-momentum alpha.
2. **Normalized the liquidity signal using ZSCORE.** — Cross-sectional normalization ensures the signal is stable across different market regimes and avoids the scale-sensitivity of raw price-based indicators, improving consistency in ranking.

