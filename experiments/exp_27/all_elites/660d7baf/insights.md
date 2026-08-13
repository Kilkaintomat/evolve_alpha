# Factor `660d7baf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a984a448`; explore=`74041b42`; inspirations=`0a3de27e`, `75e464b2`

## Why this mutation
The original GTJA #84 was too reactive and stylistically redundant. I replaced the basic volume-price sign logic with a cross-sectional, volatility-normalized measure of VWAP execution pressure, which leverages institutional liquidity dynamics and reduces turnover by incorporating a decay-smoothed price-volume correlation mechanism.

## Insights used
- [mechanism_design][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple return-sign volume weighting with a volume-weighted price deviation from VWAP, normalized by trailing volatility.** — This identifies liquidity-driven execution pressure ('VWAP pressure') rather than simple momentum. It targets the same microstructure frictions as the original but with better cross-sectional stability and lower style overlap.
2. **Introduced a 60-bar EMA smoothing factor to the price-volume interaction signal.** — This addresses the high turnover (62.5) of the parent by smoothing the signal, enhancing the information horizon beyond 1 bar and significantly reducing turnover regularization penalties.

