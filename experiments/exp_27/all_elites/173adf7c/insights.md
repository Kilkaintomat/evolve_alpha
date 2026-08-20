# Factor `173adf7c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`19a19c92`; explore=`ea10b78c`; inspirations=`e1999c91`, `988014af`

## Why this mutation
I am shifting the boolean signal logic to a continuous microstructure framework to address high turnover and poor RankIC. By incorporating a volatility-weighted VWAP-deviation (as suggested by insights) and applying a longer decay window, I expect to stabilize the signal and improve the Martin ratio, while moving away from fragile boolean comparisons.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced discrete boolean signal with continuous ZSCORE-normalized microstructure features.** — Boolean signals create extreme churn and high turnover costs; continuous signals allow for smoother, more stable rankings that better align with the 3bp commission structure.
2. **Increased microstructure window from 4 to 60 days.** — Short windows (4 days) are overly sensitive to noise; longer windows (60 days) better capture structural liquidity patterns and reduce signal volatility.

