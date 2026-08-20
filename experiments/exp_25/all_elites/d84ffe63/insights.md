# Factor `d84ffe63` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96cf0863`; explore=`ca807ebd`; inspirations=`8a49ffde`, `f7855849`

## Why this mutation
Increased signal sensitivity by reducing the decay window and replaced rigid correlation with a more robust trend-aligned interaction. This addresses the high signal autocorrelation and near-zero RankIC observed in recent generations while maintaining the structural benefits of the macro-regime tilt.

## Insights used
- [strategy_mutation][harmful][high]: Factor decay is too aggressive (120-bar) relative to the 2-bar IC decay horizon.
- [strategy_mutation][beneficial][medium]: Integrate Amihud liquidity ratio (abs_ret / value) as a multiplier to down-weight illiquid names that survive the 50-name filter but contribute to noise and slippage costs.
- [strategy_mutation][rigid][high]: Factor autocorrelation is extremely high (0.999), meaning the signal never changes.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 120 to 20 bars to increase signal responsiveness and decrease autocorrelation.** — High autocorrelation (0.999) indicated a nearly stagnant signal. Reducing the window forces the alpha to adapt more frequently to market regime shifts, which aligns with the observed short IC decay horizon of 2 bars.
2. **Incorporated an Amihud-based liquidity filter by calculating abs(ret) / (value + 1e-9) as a dampening factor.** — Names with high Amihud ratios are prone to noise and high execution slippage. Using this to scale the rank signal helps prioritize liquid, stable securities, potentially improving Sharpe and net PnL.
3. **Switched from simple FX correlation to a sign-directed regime trend (usdrub_trend = sign(usdrub - shift(usdrub, 60))).** — Correlation is often unstable and noisy in short windows. A directional slope or trend sign provides more consistent regime-aware tilting without the volatility inherent in raw correlation coefficients.

