# Factor `3957a3e1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cf3b6caa`; explore=`f0a0d89a`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The current RSI-style mechanism is redundant (style_max_corr 0.921) and suffers from high turnover. By shifting to a macro-conditioned liquidity premium using USDRUB beta-sensitivity (inspired by the success of regime-dependent factors) and replacing raw price ratios with volume-weighted volatility, we force the mechanism into an underexplored niche while improving signal persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced RSI-style price ratio with a macro-conditioned interaction between liquidity-volatility (volume-weighted range) and USDRUB beta.** — Moving from raw price momentum to a macro-conditioned liquidity factor differentiates the mechanism from redundant momentum clones and captures regime-specific alpha.
2. **Increased signal smoothing using a long-window EMA (60 bars) and Z-score normalization.** — Standardizing the output and increasing the lookback period reduces signal turnover, which was the primary driver of the negative fitness regularizer in the parent.

