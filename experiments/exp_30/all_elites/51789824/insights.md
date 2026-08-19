# Factor `51789824` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`130b06e1`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
This model blends the price-volume interplay mechanism (volume-weighted price deviation) with intraday gap decomposition to capture liquidity-conditioned reversal signals. By moving from a rigid threshold-based momentum factor to a continuous Z-scored residual-return metric, it reduces style correlation and addresses the turnover penalty identified in the parent lineage.

## Insights used
- [turnover_reduction]
- [mechanism_expansion]
- [style_diversification]

## Concrete changes from the parent
1. **Replaced discrete threshold-based counting with a continuous volume-weighted price deviation metric (VWAP-to-Close).** — This change transitions from a rigid, threshold-sensitive signal to a robust, continuous measure of microstructure pressure. It reduces signal churn and allows the ranking to better capture stock-specific alpha rather than market beta, addressing the high turnover and negative beta-neutral PnL identified in the lineage.
2. **Incorporated overnight gap (Open vs Previous Close) as an additive component to the intraday reversal signal.** — Integrating the overnight gap captures information diffusion delays, a distinct alpha source from intraday price action. This improves information decay metrics and lowers correlation with pure momentum styles.

