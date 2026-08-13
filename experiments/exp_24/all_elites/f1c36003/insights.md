# Factor `f1c36003` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`199b06df`; explore=`89bf3595`; inspirations=`62849368`, `f7af19a5`

## Why this mutation
I am replacing the momentum-heavy stochastic and slope-based mechanisms with a novel volume-price divergence mechanism. By calculating the ratio of price-weighted volume flow to realized volatility, the strategy captures liquidity friction—an underexplored niche—while incorporating USDRUB-trend conditioning to improve macro-regime adaptability.

## Insights used
- [style_diversification]
- [mechanism_expansion]
- [strategy_innovation]

## Concrete changes from the parent
1. **Implemented a volume-price divergence indicator: (Price / VWAP - 1) * (Volume / Median_Volume).** — This captures micro-structural inefficiencies where high-volume price deviations reflect liquidity-fueled imbalances, moving away from simple price-based momentum.
2. **Integrated an exogenous macro-multiplier using the rolling trend of USDRUB.** — Conditioning the alpha signal by the macro-regime (FX trend) helps the factor adapt to Russian market-specific macro dynamics, reducing reliance on pure asset momentum.
3. **Added volatility scaling: the factor is normalized by the rolling standard deviation of returns.** — This addresses the poor drawdown management noted in the parent metrics by reducing signal intensity during volatile, regime-shifting periods.

