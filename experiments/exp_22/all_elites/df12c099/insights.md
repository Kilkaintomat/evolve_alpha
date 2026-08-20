# Factor `df12c099` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`66798ee6`; explore=`b258a163`; inspirations=`3e2c0f94`, `6c67f6a2`

## Why this mutation
I am combining the liquidity-adjusted trend mechanism from the high-performing parent with a new overnight gap-reversal signal and faster (5-day) Parkinson volatility scaling. This addresses the excessive persistence (autocorr) and poor recent performance noted in the lineage while diversifying the signal source to reduce style crowding.

## Insights used
- [strategy_mutation] (beneficial) (high): High factor_autocorr_raw (0.989) indicates excessive persistence. This creates high signal turnover costs (27.9). Mutation should introduce faster decay or time-varying components to improve responsiveness.
- [new_mechanism] (beneficial) (high): Integrate volume-weighted average price (VWAP) deviation from close as a proxy for intraday pressure. This adds an independent information source distinct from simple price-spread trends.
- [strategy_mutation] (beneficial) (high): Combine the current trend-reversion signal with an overnight return component (open/close). The current mechanism ignores the gap, which is a structural inefficiency in MOEX.

## Concrete changes from the parent
1. **Integrated an overnight gap reversal signal (open/close - 1) and a shorter-window (5-day) Parkinson volatility denominator.** — Incorporating the overnight gap captures non-trending intraday information, while the faster volatility window makes the factor more responsive to recent risk regime changes, correcting the poor recency-weighted metrics.
2. **Replaced the 10-day EWM smoothing with a 5-day span and added a direct VWAP deviation component.** — Reducing the smoothing span lowers the signal autocorrelation and turnover costs, while VWAP deviation adds a microstructure-aware pressure signal that is distinct from simple momentum.

