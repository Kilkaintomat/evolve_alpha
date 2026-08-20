# Factor `2e7b1c48` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e97b98d6`; explore=`37f183a2`; inspirations=`4d17db06`, `9f790892`

## Why this mutation
The factor currently suffers from excessive turnover and overfitting to linear momentum. By integrating a regime-conditional liquidity gate and dynamic macro-sensitivity, we reduce churn while sharpening signal quality.

## Insights used
- Factor is too slow (autocorr 0.996) causing turnover regulation penalty. Lower the EMA(40) window to 10-20 to increase responsiveness and decouple from the over-weighted momentum regime.
- The Amihud liquidity gate (1-RANK(Amihud)) is static. Mutate to a conditional logic: flip the sign of the momentum signal in low-liquidity regimes to capture reversal effects common in illiquid names.
- Add a volatility-adjusted component to the signal. Using Parkinson range volatility (high-low) instead of simple returns could provide a better risk-neutral signal, reducing MDD.

## Concrete changes from the parent
1. **Implemented a regime-switching liquidity gate.** — Instead of a static divisor, the sign of the momentum signal is flipped based on Amihud liquidity levels. This captures reversal in illiquid stocks, a distinct source of alpha that improves style decorrelation.
2. **Shifted to volatility-adjusted residuals using Parkinson range.** — Replacing simple returns with Parkinson-range residuals captures idiosyncratic risk more robustly, smoothing the signal and improving stability.

