# Factor `9cb62aa7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`38f1218d`; explore=`3b8036a4`; inspirations=`5a782c31`, `bb5231d1`

## Why this mutation
I am combining the liquidity-sensitive regime gating from Inspiration 1 with a dual-window momentum mechanism to address turnover and performance decay. This strategy replaces the rigid 60-day momentum with a more persistent blend and uses a smoother rank-based scaling for the gap-alpha to reduce noise and improve model stability.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_decay

## Concrete changes from the parent
1. **Replaced single-window momentum with a dual-window DECAYLINEAR blend (20/120 days).** — Combining short-term and long-term momentum captures distinct regime-sensitive dynamics, improving robustness against performance decay in recent sub-blocks.
2. **Replaced non-linear exponentiation (pow 1.5) on gap_alpha with a standard cross-sectional RANK.** — Removing the noise-amplifying power transformation reduces style_max_corr and prevents overfitting to extreme intraday volatility spikes.
3. **Increased signal smoothing from EMA(3) to EMA(10).** — Aggressive smoothing is required given the high turnover penalty (124.5 annual turnover); this forces the signal to capture more persistent trend components.

