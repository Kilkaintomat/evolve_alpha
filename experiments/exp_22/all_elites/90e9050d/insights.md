# Factor `90e9050d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6dca84c`; explore=`2ab1da82`; inspirations=`8fefb0b8`, `26662550`

## Why this mutation
This mutation preserves the high-performing Amihud/Momentum interaction from the parent while introducing a macro-regime tilt using USDRUB and reducing signal turnover through a more robust decay mechanism. By replacing the static smoothing with a volatility-aware normalization and adding a macro-interaction, it addresses both the style-crowding and tail-risk issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- [threshold_tuning][rigid][medium]: The factor is too stable (autocorr 0.994), leading to lower RankICIR (0.110). Reduce the DECAYLINEAR smoothing window from 40 to 20 to allow for faster adaptation to market regime shifts.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.

## Concrete changes from the parent
1. **Macro-conditioned regime tilt: Multiplying the momentum signal by the sign of the 20-day USDRUB return trend.** — This allows the strategy to adjust its bias based on the currency regime, helping to capture alpha that correlates with local macro context, diversifying away from pure momentum style.
2. **Volatility-dampening: Dividing the factor by the 20-day rolling standard deviation of daily returns.** — This acts as a tail-risk management gate, reducing signal strength during high-volatility regimes where momentum is often unreliable or prone to sharp reversals.
3. **Adaptive smoothing: Reduced DECAYLINEAR window from 40 to 20.** — Shortening the smoothing window balances the signal's sensitivity to regime shifts against execution costs, aiming to improve the RankICIR by allowing the factor to adapt faster to changing market dynamics.

