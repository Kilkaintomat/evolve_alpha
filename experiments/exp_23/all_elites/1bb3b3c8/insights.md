# Factor `1bb3b3c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1701fb4e`; explore=`d934d2dc`; inspirations=`f5cc5e9f`, `6b06d350`

## Why this mutation
I am replacing the suboptimal VWAP/momentum blend with an overnight gap and liquidity-shock mechanism to capture microstructure inefficiencies, while correcting the rigid Parkinson-normalization by moving to a flexible additive liquidity-adjustment approach. This balances the exploration of new data fields with conservative refinements to existing volatility-scaling logic.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce an overnight gap measure (Open/Close ratio).
- [strategy_mutation][harmful][high]: The VWAP signal (vwap_div * RANK(val)) is negative-weighted, assuming mean reversion.
- [strategy_mutation][rigid][medium]: Parkinson range volatility normalization (vol_proxy) is currently used as a denominator.

## Concrete changes from the parent
1. **Integrated an overnight gap reversal signal (open/close ratio) to capture intraday-to-overnight information diffusion.** — Overnight gaps often reflect information imbalances that revert; this adds a new alpha source that is uncorrelated with the existing close-to-close momentum signal.
2. **Replaced the negative-weighted VWAP mean-reversion signal with a positive-weighted relative turnover shock.** — The previous VWAP signal was generating noise; relative turnover shocks capture liquidity-driven price pressure which is a more structural microstructure friction.
3. **Shifted volatility normalization from a multiplicative denominator to an additive liquidity-conditioned scalar.** — Multiplicative denominators over-penalize high-volatility names; additive scaling retains more information in higher-dispersion regimes.

