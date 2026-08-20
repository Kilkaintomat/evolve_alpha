# Factor `692152ee` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e0684924`; explore=`59ea35d9`; inspirations=`7d7e9a87`, `bf6ef393`

## Why this mutation
This model synthesizes structural microstructure signals (price-volume interaction) with regime-aware smoothing, addressing the high-turnover and low-consistency issues of previous versions. By utilizing Parkinson range volatility and residualized returns, we aim to capture persistent, beta-neutral alpha while reducing noise.

## Insights used
- Current mechanism (low/close) behaves like a high-frequency reversal signal. High signal turnover (269.6) significantly penalizes fitness. Shift to slower, path-dependent metrics to reduce churn.
- Implement a residualized version of the signal by subtracting beta exposure (REGBETA(low/close, mkt_ret, 252)) to improve B2 book performance.
- Introduce a decay-weighted (DECAYLINEAR) accumulation of the (low/close) signal to capture persistent behavioral biases rather than ephemeral daily price movements.

## Concrete changes from the parent
1. **Implemented residualized signal construction by subtracting the rolling market beta from the local price ratio.** — Residualizing against market beta ensures that the signal captures idiosyncratic stock performance rather than general market movements, directly addressing the low B2 Sharpe and improving structural alpha.
2. **Integrated Parkinson range volatility (high/low) as a denominator to normalize the signal against daily price noise.** — Using a volatility-based range normalization accounts for microstructure frictions and prevents noise-driven outliers from dominating the cross-sectional ranking.
3. **Applied an extended 60-day DECAYLINEAR smoothing to the target factor.** — Increasing the smoothing horizon reduces daily churning and signal-turnover costs, aligning the factor with the library's goal of slow, persistent, and low-turnover signals.

