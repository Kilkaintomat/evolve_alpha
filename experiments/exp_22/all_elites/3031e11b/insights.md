# Factor `3031e11b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`a519c5b4`; explore=`c3c07f08`; inspirations=`a1227964`, `8be3a719`

## Why this mutation
The current signal has excessive turnover and performs poorly in tails. By replacing the Amihud measure with turnover-ratio to improve stability and introducing a cross-sectional lead-lag mechanism, we reduce noise and capture institutional information diffusion, leading to more robust factor performance.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (25.0). Current DECAYLINEAR(25) is insufficient to dampen signal noise. Increase smoothing window or apply TS_RANK/ZSCORE to the final output to reduce rank jitter.
- [strategy_mutation][beneficial][medium]: The Corwin-Schultz spread proxy is combined additively. Explore multiplying the signal by the inverse spread to enforce a stronger liquidity-reversal penalty during high-volatility, high-spread periods.
- [strategy_mutation][neutral][high]: Introduce a cross-sectional lead-lag mechanism using LAGGED market returns (TS_CORR(ret, mkt_ret.shift(1), 20)) to capture institutional information diffusion that slow momentum misses.

## Concrete changes from the parent
1. **Replaced Amihud liquidity adjustment (returns/value) with turnover ratio (volume/shares_out) to improve signal stability.** — Absolute returns over value are sensitive to outliers; using turnover ratio provides a more consistent measure of liquidity that reduces signal jitter.
2. **Multiplied liquidity-adjusted momentum by the inverse of the Corwin-Schultz spread proxy.** — Multiplicative interaction enforces a stronger liquidity penalty in high-spread, high-friction periods where momentum signals often fatigue.
3. **Integrated a cross-sectional lead-lag mechanism by computing the correlation of security returns with lagged market returns.** — This captures institutional information diffusion and lead-lag effects between the market and individual stocks, which slow momentum alone fails to detect.

