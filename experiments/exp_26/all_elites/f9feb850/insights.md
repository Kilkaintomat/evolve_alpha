# Factor `f9feb850` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17228ac6`; explore=`63e90003`; inspirations=`03562906`, `361b3515`

## Why this mutation
I am introducing a decay-weighted Parkinson volatility gate to replace the rigid 60-day mean, and incorporating a turnover-weighted gap signal to prioritize liquid names. These changes directly address the identified high autocorrelation and poor Martin ratio while leveraging the robust architecture of Parent 2.

## Insights used
- [strategy_mutation][beneficial][high]: The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- [strategy_mutation][beneficial][medium]: Overnight gap signaling (3) is currently simple. Multiply this by a cross-sectional rank of 'value' (turnover) to prioritize gaps that occur in larger, more liquid stocks to reduce slippage.
- [threshold_tuning][fragile][medium]: Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.

## Concrete changes from the parent
1. **Replaced simple rolling mean volatility with a decay-weighted (DECAYLINEAR) Parkinson range indicator.** — Decay-weighting allows the volatility gate to adapt more rapidly to sudden regime shifts in market risk, improving drawdown management (MDD) compared to a static lookback window.
2. **Scaled the overnight gap signal by cross-sectional rank of turnover.** — Prioritizing gaps in liquid stocks reduces execution slippage and focuses the alpha on stocks where information diffusion is more efficient, reducing idiosyncratic noise.
3. **Reduced final EMA smoothing window for the rank signal from 5 to 3.** — Lowering the smoothing window increases signal freshness and reduces excessive lag, helping to lower the raw autocorrelation of the signal toward a more optimal range.

