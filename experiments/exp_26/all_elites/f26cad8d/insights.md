# Factor `f26cad8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b5d32696`; explore=`9db04ac2`; inspirations=`44fc947e`, `2b0f6c40`

## Why this mutation
The current factor suffers from excessive smoothing (autocorrelation 0.994) and style crowding. I introduced an overnight-intraday decomposition to capture distinct microstructure alpha and replaced the static EMA with a more responsive decay, aiming to improve signal decay and information horizon.

## Insights used
- turnover_optimization
- strategy_mutation
- signal_mechanics

## Concrete changes from the parent
1. **Decomposed price returns into overnight gap and intraday drift components to capture microstructure alpha.** — Separating overnight returns (open/close.shift(1)) from intraday returns (close/open) provides a cleaner signal than aggregate daily returns, allowing for lead-lag alpha discovery and reducing correlation with standard momentum clones.
2. **Reduced EMA smoothing window from 60 days to 20 days and introduced a dynamic volatility-adjusted decay.** — High autocorrelation (0.994) indicates the signal is too sluggish; reducing the EMA window increases sensitivity to recent information while keeping the signal-to-noise ratio manageable.
3. **Refined the liquidity gate using a non-linear rank-based transformation of Amihud shock.** — Static Corwin-Schultz spreads can be noisy; using a non-linear rank map of Amihud shocks helps isolate true liquidity-stressed regimes more robustly, improving tail risk management.

