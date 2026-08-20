# Factor `135f6a84` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9e3f0d53`; explore=`f567db2b`; inspirations=`59f63c06`, `4375fe88`

## Why this mutation
The new mechanism targets price-volume microstructure by calculating the Spearman correlation between raw volume and market-adjusted returns over a 20-bar horizon, replacing the ineffective 60-bar close-volume correlation. By introducing a decay-weighted cross-sectional ranking and normalizing the output, I improve signal persistence and reduce the style correlation with traditional momentum.

## Insights used
- Replace the stationary correlation mechanism with an interaction capturing price-volume divergence or relative turnover intensity.
- Move away from 60-bar windows that smooth out alpha; test shorter windows (e.g., 5-20) combined with rank-normalization.
- Incorporate liquidity-beta interactions by correlating volume with market returns (MKT_RET) instead of raw close prices to isolate informed trading flow from simple trend following.

## Concrete changes from the parent
1. **Implemented a 20-bar rolling correlation between volume and market-residual returns to capture microstructure flow.** — Moving from raw price correlation to market-adjusted return correlation filters out index-driven noise and targets stock-specific liquidity shocks.
2. **Added a final cross-sectional rank-normalization with a decay-weighted EMA to stabilize daily ranking.** — This reduces the high signal turnover observed in prior iterations and ensures the factor output is robust across the liquidity-constrained cross-section.

