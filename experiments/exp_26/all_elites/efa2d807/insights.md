# Factor `efa2d807` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`e37f5e5c`; inspirations=`4e778f3f`, `b299648b`

## Why this mutation
This mutation targets the high style-correlation and low signal speed identified in the lineage by introducing a faster microstructure reversal and a non-linear volume-price interaction. By refining the EMA window and incorporating a volatility-gated reversal term, we expect to reduce the style_max_corr while capturing faster information diffusion.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][rigid][medium]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal responsiveness by shortening the final EMA smoothing from 20 to 10 bars.** — The high autocorr (0.973) indicates excessive signal stability that misses fast microstructure opportunities; this adjustment improves signal agility to capture short-term alpha.
2. **Introduced a volume-conditioned reversal component as an additive alpha tilt.** — Integrating TS_CORR(ret, vol, 20) as a non-linear interaction term reduces style_max_corr by diversifying the factor's mechanism away from pure trend-momentum.
3. **Implemented asymmetric regime-based weighting for volatility gating.** — Applying the Parkinson-vol gate selectively to the reversal components ensures we do not over-rely on mean-reversion during high-idiosyncratic-volatility regimes, protecting the book's drawdowns.

