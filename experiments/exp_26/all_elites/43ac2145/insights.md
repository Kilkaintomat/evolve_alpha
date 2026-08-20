# Factor `43ac2145` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`9aaf77b4`; inspirations=`1d4a2b6c`, `5275255c`

## Why this mutation
The signal was suffering from high turnover and excessive lag due to long decay/correlation windows. I introduced a shorter-term microstructure signal based on VWAP-price divergence and overnight gaps, while replacing the rigid Amihud gate with a more responsive 21-day window to capture liquidity spikes before they decay.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (49.0) is too high due to 252-day DECAYLINEAR smoothing.
- [strategy_mutation][beneficial][high]: The microstructure component (c/vwap - 1) is a strong foundation. Incorporate an overnight gap indicator.
- [strategy_mutation][fragile][medium]: The Amihud liquidity gate (120-day median) is too slow for volatile MOEX names.

## Concrete changes from the parent
1. **Reduced decay and correlation windows from 252/120 to 60/21 days to align with the observed information decay horizon.** — Long windows were causing significant signal lag and high turnover penalties; shortening them improves responsiveness to idiosyncratic alpha.
2. **Integrated an overnight gap component (open / prev_close) into the microstructure signal.** — Overnight price discovery is a distinct source of alpha that complements intraday microstructure indicators, improving signal diversity and net_pnl.
3. **Replaced the static 120-day Amihud median with a dynamic 21-day rolling liquidity gate.** — MOEX volatility requires faster liquidity monitoring; a shorter window ensures that illiquidity spikes are treated as constraints in real-time.

