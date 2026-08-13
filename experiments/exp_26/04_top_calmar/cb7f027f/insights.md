# Factor `cb7f027f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2a91a6ad`; explore=`64169dbc`; inspirations=`55bc28fd`, `7235714f`

## Why this mutation
I am combining the high-conviction trend methodology of the parent with a new regime-adaptive microstructure component. By extending the EMA window to reduce turnover and incorporating a volatility-gated regime filter, I expect to improve both signal persistence and capital efficiency.

## Insights used
- Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- The microstructure component (close/vwap-1) provides a useful hedge but is currently static. Introduce a dynamic scaling factor based on the 60-day turnover ratio to differentiate between high and low liquidity regimes.
- The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.

## Concrete changes from the parent
1. **Increased signal smoothing and stabilized volatility filtering by replacing short-term windows with 60-bar lookbacks.** — High churn (182.9 turnover) was penalizing net PnL; increasing the smoothing window stabilizes the alpha and lowers the turnover penalty.
2. **Implemented a liquidity-regime scaling factor for the microstructure component using a dynamic turnover ratio.** — Static microstructure signals often fail during low-liquidity spikes; scaling by rolling turnover helps isolate institutional execution patterns.
3. **Transitioned the Parkinson volatility gate from linear scaling to a non-linear inverse power threshold.** — Linear gating was insufficient for extreme volatility regimes. An inverse power gate penalizes high-variance regimes more aggressively, improving risk-adjusted returns.

