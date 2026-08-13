# Factor `511177cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e3f0d53`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `f567db2b`

## Why this mutation
This model synthesizes the high-quality price-range information from the range-relative oscillator while applying volume-based liquidity weighting and significant time-series smoothing to address the turnover penalty. By replacing the noisy 9-day delta with a 30-day EMA of a volume-liquidity-adjusted range position, we target both the signal persistence and the microstructure inefficiency of the MOEX market.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.
- [strategy_mutation][fragile][medium]: The (c-lo)/(c-lo) logic in the numerator is redundant and numerically unstable. Simplify to a standard range oscillator such as (close - low) / (high - low + 1e-6) to improve robustness.

## Concrete changes from the parent
1. **Implemented a liquidity-weighted relative range oscillator with exponential smoothing.** — The inclusion of volume/turnover ratios acts as a proxy for liquidity-driven price pressure, while the EMA smoothing reduces signal noise and annual turnover costs compared to raw range oscillators.
2. **Simplified numerical range calculations.** — Replacing complex ratio arithmetic with a standard (close-low)/(high-low) oscillator improves stability and reduces the risk of extreme outliers during low-volatility periods.

