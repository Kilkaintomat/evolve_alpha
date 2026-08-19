# Factor `b0df36cf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`55bfd973`; inspirations=`88a25a35`, `dc22626e`

## Why this mutation
I am combining the robust microstructure signals (overnight/intraday reversal) from the high-fitness Parent 1 with the market-residual normalization strategy hinted at by the underperforming Parent 2. By replacing the brittle squared-residual term with a signed residual and incorporating a volume-based liquidity filter, I expect to reduce volatility-style crowding while improving signal stability and turnover.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_design]

## Concrete changes from the parent
1. **Replaced the squared volatility-residual with a signed residual return component and integrated a volume-weighted liquidity filter.** — The squared residual was style-correlated with volatility and noisy; using a signed residual provides a cleaner directional signal, while the liquidity filter penalizes high-turnover/low-liquidity spikes that inflate signal noise.
2. **Reduced the smoothing decay window and introduced an overnight gap component.** — Decreasing the decay window (from 60 to 20) improves recency (addressing the high turnover/low IC issue), while adding the overnight gap captures microstructure mean-reversion that the original momentum-based factors missed.

