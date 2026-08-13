# Factor `3a5d8dc1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`963d7276`; explore=`3ddcf550`; inspirations=`4823b4ba`, `04eb3115`

## Why this mutation
I am combining the microstructure-liquidity focus of the Parent with a more responsive macro-regime conditioning and improved signal persistence. By replacing the brittle 5-day decay with a 20-day WMA and adding a macro-tilt, I aim to lower turnover while increasing the information horizon and cross-sectional coverage.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Increased signal smoothing by replacing a 5-bar DecayLinear with a 20-bar WMA_CN.** — This increases signal persistence and reduces high-frequency churn, addressing the turnover penalty while maintaining rank-ordering efficacy.
2. **Integrated a macro-regime tilt using USDRUB returns as a multiplier for the microstructure signals.** — This conditions the microstructure-based liquidity signal on broader market conditions, reducing exposure to regime-specific noise and aligning the factor with systematic risk.
3. **Reduced Amihud divergence lookback window to 60 days.** — Aligning the lookback with the eligibility criteria reduces noise in the liquidity shock signal and improves signal sensitivity to recent microstructure frictions.

