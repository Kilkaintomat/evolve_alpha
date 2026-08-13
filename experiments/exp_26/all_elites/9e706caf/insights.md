# Factor `9e706caf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7b15cad`; explore=`61ef7233`; inspirations=`1cd8c57a`, `5f5de88a`

## Why this mutation
Used Parent 2's microstructure-heavy mechanism while addressing high turnover via longer EMA smoothing and cross-sectional Z-score stabilization. By replacing rigid clipping with adaptive rank-normalization, the factor becomes more robust to cross-sectional liquidity regimes.

## Insights used
- High turnover (205.9) is killing fitness (fitness -0.109). The current mechanism uses fast components (gap_signal, pressure) which drive churn. Increase decay windows significantly to shift towards lower frequency alphas.
- Standardizing components internally using ZSCORE before combination may lead to better signal distribution stability.

## Concrete changes from the parent
1. **Replaced short-horizon DECAYLINEAR with extended EMA(252) and Z-score normalization for signal components.** — Extending the window reduces signal noise and turnover, directly targeting the high-churn penalty identified in historical lineage.
2. **Swapped rigid 0.5 clipping for cross-sectional RANK-based scaling.** — Replacing rigid thresholding with rank-based distributions makes the signal invariant to market-wide volatility spikes, preventing extreme values from dominating the cross-section.

