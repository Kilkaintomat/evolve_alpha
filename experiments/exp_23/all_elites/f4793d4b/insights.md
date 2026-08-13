# Factor `f4793d4b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`55b0ac6f`; explore=`b100a6a9`; inspirations=`e5cf3ba2`, `779b0629`

## Why this mutation
I am combining the robust momentum-reversal structure of parent 1 with a more stable, volatility-weighted regime filter to address the identified turnover and stability issues. This approach balances responsiveness with necessary dampening to optimize for the RankICIR-turnover trade-off.

## Insights used
- High factor_autocorr_raw (0.979) and signal_turnover_ann (38.3) indicate excessive signal churn.
- Regime gating using Parkinson vol (z_reg) is currently multiplying the signal, effectively zeroing out performance in high-vol regimes. Attempt an additive regime adjustment to keep the momentum signal alive but scaled down.
- The spread_proxy (EMA 20) is anti-correlated (-0.25 weight). This microstructure component is likely capturing noise. Replace with a Corwin-Schultz spread estimator (high/low ratios) to better capture intraday liquidity friction.

## Concrete changes from the parent
1. **Replaced the multiplicative regime gate with an additive scaling approach using Parkinson volatility to preserve signal presence during high-volatility regimes.** — Multiplicative gating often zeroes out alpha during volatile periods where signal strength is actually highest. Additive adjustment allows for smoother performance transitions.
2. **Integrated a Corwin-Schultz spread estimator to replace the noisy EMA-based spread proxy.** — Corwin-Schultz provides a more theoretically sound measure of intraday microstructure friction, which helps in identifying liquid vs. illiquid names without introducing noise.
3. **Increased EMA window for final signal smoothing from 10 to 20.** — Lengthening the smoothing window directly targets the high turnover and signal churn identified in the metrics, reducing transaction costs and improving RankICIR stability.

