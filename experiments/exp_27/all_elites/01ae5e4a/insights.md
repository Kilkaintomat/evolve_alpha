# Factor `01ae5e4a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05980d5a`; explore=`35e3a11e`; inspirations=`d5fe04cf`, `aedaa0f4`

## Why this mutation
I am replacing the noisy individual Amihud liquidity shock with a conditional volatility-relative filter to stabilize the signal and leveraging the VWAP-minus-Close ratio to capture price-volume divergence, which directly addresses the turnover and information horizon bottlenecks identified in the parent metrics.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced the noisy Amihud liquidity shock component with a conditional price-volume divergence mechanism, specifically the ratio of (Close - VWAP) / Close.** — The Amihud component was identified as noise-heavy in the parent. Price-volume divergence (VWAP vs Close) is a more robust indicator of market pressure and microstructure friction, which should improve the signal's information horizon and reduce erratic turnover.
2. **Adjusted the beta-residualization window from 60 days to 250 days.** — Aligning the residualization window with the simulator's standard 250-bar beta estimation reduces estimation noise and ensures the idiosyncratic component is consistent across the cross-section, mitigating regime-dependent bias.

