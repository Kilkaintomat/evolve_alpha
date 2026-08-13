# Factor `cf740900` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24f29880`; explore=`d73067c4`; inspirations=`344fed6a`, `ee8aba9c`

## Why this mutation
I am introducing a volume-price correlation mechanism to capture liquidity-driven price pressure, replacing the saturated residual-momentum style, and reducing the smoothing window to manage autocorrelation and style crowding. This balances the exploration of new, less-saturated signals with the refinement of existing turnover management strategies.

## Insights used
- signal_turnover_ann
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a volume-price correlation signal (CORR(ret, volume, 20)) to detect liquidity-driven price pressure.** — Volume-price correlation captures structural order flow dynamics that are less-exploited than simple momentum. This adds a unique mechanism to diversify the signal library and move away from style-saturated residual momentum.
2. **Reduced the smoothing DECAYLINEAR window from 21 to 15 bars.** — Lowering the smoothing window addresses high signal autocorrelation and helps mitigate style crowding. This forces faster signal updates to keep pace with intraday-driven liquidity shifts, potentially improving recency-weighted RankICIR.

