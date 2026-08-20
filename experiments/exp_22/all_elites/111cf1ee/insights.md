# Factor `111cf1ee` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`22a1711b`; explore=`56c81c94`; inspirations=`06d3619c`, `3031e11b`

## Why this mutation
I am introducing a microstructure-based alpha that replaces the high-turnover, noisy components of the parent with a stable, liquidity-sensitive cross-sectional signal. By replacing the 30-day simple range-based channel with a 120-day Parkinson-range volatility filter and incorporating a beta-neutralized price-trend component, I expect to improve signal horizon and drastically reduce turnover-related penalties.

## Insights used
- High signal turnover (99.0) penalizes fitness. The current factor uses 60-day momentum; replace it with a slower decay, e.g., 126-day, to reduce rank autocorrelation and turnover costs.
- Introduce a macro-conditioning layer. Currently, the mechanism ignores the exogenous context (USDRUB, BRENT). Multiply the rank signal by the trend of Brent oil prices to capture regime-specific biases.
- Subtract the trailing 250-bar beta (REGBETA) from the return component to enforce neutrality and improve residual ranking.

## Concrete changes from the parent
1. **Implemented a beta-neutralized price momentum component and a Parkinson-range volatility filter.** — Beta-neutralization directly addresses the 'b2_net_pnl' deficit by isolating idiosyncratic price performance, while the Parkinson range provides a more robust estimate of microstructure volatility than simple price standard deviation.
2. **Integrated a 126-day Brent oil price-trend macro-conditioning multiplier.** — Linking the signal intensity to a relevant macro-regime (Brent) provides structural context, helping the model avoid betting against significant energy-sector shifts in the MOEX index.
3. **Transitioned to a longer-horizon (126-day) signal decay to combat excessive turnover.** — Increasing the lookback window reduces the frequency of signal reshuffling, effectively lowering the turnover regularizer which was heavily penalizing the previous iteration.

