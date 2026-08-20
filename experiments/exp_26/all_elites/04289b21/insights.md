# Factor `04289b21` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f8083eb8`; explore=`56d17753`; inspirations=`776b9f9d`, `83d9febe`

## Why this mutation
I am replacing the high-turnover, low-horizon signal logic with a more robust, liquidity-sensitive mechanism that incorporates both price-volume correlation and volatility-normalized momentum. By shifting to a 120-day EMA smoothing and incorporating a liquidity filter based on volume/value interaction, I expect to drastically reduce turnover costs while maintaining structural alpha capture.

## Insights used
- turnover_reduction
- ic_decay_optimization
- mechanism_design

## Concrete changes from the parent
1. **Implemented a robust liquidity-filtered momentum signal.** — By multiplying the price-volume correlation (which signals conviction) by a volume-based liquidity filter, we ensure the signal only activates when market participants are actually trading, reducing noise-driven churn.
2. **Increased signal smoothing from 40-day to 120-day EMA.** — This directly targets the high turnover (51.1x) observed in the lineage, aligning the factor's horizon with the persistent structural regimes that provide stable returns.

