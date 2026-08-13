# Factor `3adf40d5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`00063e26`; explore=`19cd4722`; inspirations=`e37a0ef4`, `c6c543d5`

## Why this mutation
The current signal suffers from high signal turnover due to over-smoothing and lacks nuanced microstructure features. By replacing the 40-bar DECAYLINEAR with a more reactive 20-bar window and integrating Corwin-Schultz spread as an additional measure of liquidity/friction, the model captures faster microstructure alpha while maintaining stability via rank-normalization.

## Insights used
- The factor relies on a 40-bar DECAYLINEAR smoothing which results in an excessively high rank autocorrelation (0.994) and 18.1 signal turnover. Reduce the smoothing window or shift to a more reactive operator to improve ICIR.
- Introduce higher-order microstructure features like the Corwin-Schultz spread (high/low ratios) to capture liquidity-based anomalies that are currently missing.
- Introduce a path-quality metric like the Parkinson range (high/low) as a substitute for simple price-based range.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimation to capture microstructure liquidity friction.** — Corwin-Schultz spread estimates bid-ask spreads using daily high/low ratios, providing a more robust proxy for microstructure friction than volume alone, which helps refine the entry signal.
2. **Reduced signal smoothing window from 40 to 20 bars and switched from DECAYLINEAR to EMA for better responsiveness.** — The 40-bar smoothing was too slow for the current market regime, leading to high rank autocorrelation and delayed signals. A 20-bar EMA provides higher responsiveness without sacrificing stability.
3. **Integrated Parkinson volatility to normalize the trend component.** — Parkinson volatility represents a more accurate intraday dispersion measure than standard deviation, helping to normalize signals across varying volatility regimes and improving beta-residual performance.

