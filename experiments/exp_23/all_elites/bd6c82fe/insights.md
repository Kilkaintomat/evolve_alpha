# Factor `bd6c82fe` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`bb524b06`; explore=`c34d2b0e`; inspirations=`cf3d1828`, `63459cad`

## Why this mutation
This mutation replaces the saturated short-term reversal logic with a robust, volume-conditioned cross-sectional alpha. By integrating residual momentum and volume-weighted relative strength, we shift from a high-turnover strategy to a persistent one, directly addressing the information decay and excessive turnover observed in the parent.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The negative b2_net_pnl and b2_sharpe demonstrate the factor fails to capture non-market risk. Incorporate a residualization step using REGBETA(ret, mkt_ret, 252) to ensure the factor is truly beta-neutral.
- Introduce a liquidity-conditioned mechanism (e.g., Amihud or volume/turnover shocks). Volatility clusters are currently used; conditioning these on volume or turnover could better differentiate the performance of liquid stocks.

## Concrete changes from the parent
1. **Implemented identity-residual momentum using a 120-bar window with beta-neutralization.** — Beta-neutralization removes market noise, improving B2 book metrics, while the longer 120-bar lookback reduces signal turnover and increases persistence.
2. **Added volume-weighted relative strength as a liquidity-conditioned signal.** — Conditioning momentum on volume shocks acts as a signal validator, helping to differentiate performance among liquid names and lowering churn.

