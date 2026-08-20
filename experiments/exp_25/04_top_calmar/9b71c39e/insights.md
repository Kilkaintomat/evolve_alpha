# Factor `9b71c39e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3adc06e7`; explore=`b1dcc58a`; inspirations=`29172755`, `2570b99c`

## Why this mutation
I am synthesizing the high-performing price-pressure mechanism from Parent 1 with the liquidity-sensitive range normalization found in the GTJA-style Parent 2. By replacing the short-window correlations with a decayed, liquidity-weighted range-momentum signal, I expect to improve RankICIR while significantly reducing the turnover penalty identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_filtering

## Concrete changes from the parent
1. **Integrated a liquidity-weighted relative range signal using (close - min_low) / (max_high - min_low) to normalize price pressure.** — This replaces raw absolute price divergence with a cross-sectionally stable measure, reducing sensitivity to high-volatility outliers that previously inflated turnover.
2. **Replaced short-window correlations with long-horizon DECAYLINEAR (250 bars) for all components.** — The lineage shows that 180-day decay is insufficient to achieve the target turnover (<10). Increasing to 250 bars aligns the factor with structural regimes and lowers the turnover regularizer.

