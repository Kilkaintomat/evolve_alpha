# Factor `4d0e7a1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d378185`; explore=`90e9050d`; inspirations=`b835550b`, `d943fb69`

## Why this mutation
This model blends microstructure liquidity sensitivity (Amihud) with macro-regime filtering (USDRUB) and structural volatility normalization. By utilizing ZSCORE to manage cross-sectional scaling and a robust decay mechanism, it addresses high turnover and inconsistent performance identified in parent lineages.

## Insights used
- turnover_regularization
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted momentum mechanism using Amihud ratios and volatility-scaled returns.** — This replaces raw momentum with a microstructure-weighted signal, reducing the influence of illiquid, high-noise assets and creating a more stable ranking.
2. **Introduced USDRUB trend-based regime conditioning scaled by trend strength.** — Interacting factor direction with macro-trends allows the mechanism to pivot based on FX-driven market regimes, improving cross-sectional stability.
3. **Applied cross-sectional ZSCORE normalization and a 20-bar linear decay.** — Normalization mitigates outlier impact, while the decay window optimizes the tradeoff between signal reactivity and transaction cost-induced turnover penalties.

