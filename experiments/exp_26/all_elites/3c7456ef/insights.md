# Factor `3c7456ef` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`55bc28fd`; explore=`2a91a6ad`; inspirations=`081dcb19`, `4cac9530`

## Why this mutation
The current strategy exhibits high signal turnover, which diminishes net PnL despite strong raw performance. By increasing the persistence of the trend signal and implementing a non-linear volatility gate, we preserve alpha quality while significantly reducing turnover-induced costs.

## Insights used
- [strategy_mutation][beneficial][high]: Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- [mechanism_discovery][beneficial][high]: The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.

## Concrete changes from the parent
1. **Increased the persistence of the trend signal by lengthening the DECAYLINEAR window from 60 to 120 bars.** — Lengthening the decay window smooths the momentum signal, reducing the frequency of rank reversals and lowering the turnover regularizer penalty, which is essential for consistent long-term performance.
2. **Introduced a non-linear responsive gate for Parkinson volatility by using a squared rank transformation: 1 / (1 + RANK(parkinson)**2).** — By squaring the rank of the Parkinson range volatility, we more aggressively penalize stocks entering extreme volatility regimes, which improves the signal's risk-adjusted quality and mitigates negative martin_recency.

