# Factor `cfb886b9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`48bf0958`; explore=`2690b698`; inspirations=`5679cff1`, `7f4bcf43`

## Why this mutation
I am introducing a liquidity-beta mechanism to decorate the signal from momentum clusters and replacing ZSCORE with RANK to improve cross-sectional robustness. These changes address the high signal turnover and poor Martin recency by creating a more adaptive, regime-aware ranking mechanism.

## Insights used
- [new_mechanism][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [turnover_tuning][beneficial][high]

## Concrete changes from the parent
1. **Integrated a liquidity-beta mechanism (correlation of stock turnover with market turnover) to filter the signal for institutional liquidity-shock regimes.** — This decorrelates our alpha from pure momentum clusters, which currently show high style_max_corr. Adding a liquidity-beta factor captures microstructure-driven risk regimes that standard momentum misses.
2. **Replaced ZSCORE with RANK in signal synthesis and increased EMA smoothing window.** — RANK is more robust to cross-sectional outliers than ZSCORE, which reduces sensitivity to erratic volume days. Extending the smoothing window helps optimize signal turnover and improves rank_icir.

