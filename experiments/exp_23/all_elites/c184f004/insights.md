# Factor `c184f004` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ca0f34e`; explore=`3b8036a4`; inspirations=`38f1218d`, `d6cda5f1`

## Why this mutation
The model addresses excessive turnover and poor recency performance by replacing the volatile 3-bar signal smoothing with a more robust 10-bar decay, and by replacing the noise-sensitive gap_alpha power-transform with a rank-based measure. It also introduces a macro-conditional regime signal based on USDRUB volatility to improve drawdowns in changing market conditions.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_decay
- signal_diversification

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(3) to EMA(10) to reduce turnover and enhance rank_icir stability.** — High turnover metrics (124.5) were penalizing fitness; longer EMA windows filter noise and reduce trade frequency while maintaining signal persistence.
2. **Replaced non-linear gap_alpha power transform with RANK(gap_alpha).** — Power transforms are sensitive to outliers and regime noise; ranking ensures the signal remains bounded and robust to intraday microstructure variance.
3. **Added a macro-tilt factor using the inverse of 60-day USDRUB volatility to dampen signal during currency-regime instability.** — This diversifies the alpha mechanism beyond residual momentum and microstructure, anchoring it to broader liquid macro-regime indicators to protect against drawdown.

