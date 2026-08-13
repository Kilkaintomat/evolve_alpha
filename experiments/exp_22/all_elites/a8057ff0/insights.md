# Factor `a8057ff0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6dca84c`; explore=`9f790892`; inspirations=`8fefb0b8`, `653beeb9`

## Why this mutation
I integrated a macro-conditioned tilt (interacting momentum with Brent returns) to reduce style correlation with standard momentum families, and applied a volatility-scaling mechanism using TS_STD to dampen signals during high-volatility periods, directly addressing the negative martin_recency. I also shortened the DECAYLINEAR smoothing window to 20 to improve RankICIR by facilitating faster adaptation to market regime shifts.

## Insights used
- The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.
- The factor is too stable (autocorr 0.994), leading to lower RankICIR (0.110). Reduce the DECAYLINEAR smoothing window from 40 to 20 to allow for faster adaptation to market regime shifts.

## Concrete changes from the parent
1. **Introduced a macro-conditioning layer by scaling momentum with the trend in Brent crude prices.** — Interacting momentum with exogenous macro factors helps decouple the model from pure price-time series momentum, reducing style crowding and capturing regime-specific alpha unique to the MOEX energy-heavy environment.
2. **Implemented volatility scaling by dividing the momentum signal by trailing 20-day return volatility.** — Volatility scaling acts as a guard against noise-driven momentum spikes, improving risk-adjusted performance (Martin ratio) and dampening positions during high-volatility regimes where momentum often breaks down.
3. **Reduced the DECAYLINEAR smoothing window from 40 to 20 bars.** — A shorter window allows the factor to capture regime shifts more rapidly, which is essential for improving the RankICIR and preventing the signal from becoming stale in shifting market conditions.

