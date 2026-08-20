# Factor `e0d9c15d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`e788db0b`; inspirations=`cf3d1828`, `63459cad`

## Why this mutation
The refined strategy incorporates microstructure-aware liquidity metrics and macro-conditioning to reduce style-clone behavior and enhance performance consistency. By combining turnover-adjusted momentum with a volatility-weighted range proxy, we improve the signal-to-noise ratio while smoothing the trajectory to maintain high turnover efficiency.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- The signal ignores daily return dispersion (Parkinson range). Incorporate high/low ratio or log(high/low) to measure volatility beyond simple TS_STD of returns.
- The factor lacks a macro-conditioned tilt. Multiply the momentum component by a signed trend of USDRUB or Brent (e.g., TS_MEAN(delta(usdrub), 20)) to adapt to regime shifts.

## Concrete changes from the parent
1. **Replaced absolute volume with turnover ratio (volume / shares outstanding) for liquidity-adjusted momentum.** — Absolute volume biases the factor towards large-cap stocks; turnover ratio is a more robust, scale-invariant measure of liquidity pressure suitable for cross-sectional comparison.
2. **Integrated an USDRUB-trend macro tilt into the momentum component.** — Adding macro-conditioning allows the factor to adapt to regime shifts, stabilizing performance and increasing signal alpha in varying market environments.
3. **Incorporated Parkinson volatility (log(high/low)^2) as a scaling divisor for the signal.** — This provides a non-linear volatility proxy that captures intraday range information, improving the factor's resilience to regime-dependent volatility spikes compared to standard return-based metrics.

