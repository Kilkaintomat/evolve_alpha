# Factor `30734211` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`15ba0d23`; explore=`1ac01314`; inspirations=`ef9dbd23`, `57dfbefd`

## Why this mutation
The current liquidity beta mechanism is too rigid and slow-moving, leading to poor signal decay and negative recency metrics. I am introducing an overnight gap component and replacing the EMA with a faster, decay-linear filter to improve responsiveness and capture structural alpha distinct from the daily volume-shock mechanism.

## Insights used
- [strategy_mutation][harmful][high]: Factor uses a 60-day EMA for smoothing, leading to extremely high autocorrelation (0.997). This limits signal agility and harms recency metrics like rank_icir_recency (-0.368). Reduce smoothing windows.
- [strategy_mutation][beneficial][medium]: The factor ignores overnight gaps. Incorporating (open / close.shift(1)) or gap-normalized volume could capture microstructure signals distinct from the current daily volume-based mechanism, improving style diversity.
- [strategy_mutation][harmful][high]: Current signal turnover (11.2) is high for the low rank autocorrelation. Excessive smoothing via 60-day EMA induces a 'laggy' profile that doesn't adapt to regime shifts. Replace EMA with a shorter, decay-based filter.

## Concrete changes from the parent
1. **Replaced the 60-day EMA smoothing filter with a 30-day DECAYLINEAR filter.** — The 60-day EMA was causing excessive signal lag and high autocorrelation (0.997). A 30-day DECAYLINEAR filter provides more weight to recent information, improving the factor's responsiveness and recency metrics.
2. **Introduced an overnight gap factor (open/close.shift(1)) integrated into the composite signal.** — Overnight gaps often contain independent microstructure information that complements daily volume shocks. By adding this as a signal component, we diversify the alpha source and reduce reliance on a single liquidity-beta mechanism.

