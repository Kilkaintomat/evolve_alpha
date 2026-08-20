# Factor `41664e2b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`50e069ab`; explore=`c9a6f942`; inspirations=`1692ace3`, `48a60bac`

## Why this mutation
I introduced a regime-aware volatility normalization for the overnight gap, paired with a faster 10-day decay window to address high turnover and poor short-horizon ICIR. This design leverages the insight that volatility regimes shift rapidly, while dampening liquidity-driven outliers via rank-based scaling.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 20-day mean range with a 10-day rolling window for volatility normalization.** — Volatility regimes shift faster than monthly timeframes; using a 10-day window makes the normalization more responsive to recent intraday range shifts, improving signal signal-to-noise ratio.
2. **Reduced DECAYLINEAR smoothing window from 40 to 10 days.** — The factor's high autocorrelation and short information horizon indicated that the 40-day window was over-smoothing the signal; this change prioritizes reactivity.
3. **Added a SIGNEDPOWER transformation to the vol-adjusted gap signal.** — This non-linear transform dampens the impact of extreme price shocks (outliers) in the gaps, stabilizing the rank distribution and improving cross-sectional fitness.

