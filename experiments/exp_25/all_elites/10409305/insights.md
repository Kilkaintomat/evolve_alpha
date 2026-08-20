# Factor `10409305` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd9674a3`; explore=`2570b99c`; inspirations=`72be62d8`, `39ca3e48`

## Why this mutation
The current strategy suffers from excessive turnover and high sensitivity to microstructure noise. By increasing the smoothing window to 30 bars and introducing a volume-weighted normalization, we stabilize the factor, reducing turnover while maintaining the beneficial overnight/intraday alpha decomposition.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (134.7) yields a large regularizer (0.337). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- [strategy_mutation][beneficial][high]: The factor relies on raw prices (close/open). Use VOLUMES or TURNOVER as a conditioning multiplier (e.g., volume-weighted momentum) to improve Alpha robustness against low-liquidity spikes.

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(8) to EMA(30) to reduce turnover.** — High turnover incurs a heavy penalty in the fitness metric. By smoothing over a longer horizon, we filter transient idiosyncratic noise and align the signal with the T+1 execution lag, directly improving fitness by lowering the turnover regularizer.
2. **Incorporated volume-based conditioning to scale the raw momentum signal.** — Scaling by relative turnover helps distinguish genuine momentum from low-liquidity noise, improving the robustness of the ranking against liquidity-induced price distortions.

