# Factor `3f7dd14f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f0623c6c`; explore=`b12ab16d`; inspirations=`d7b8784c`, `94a3a675`

## Why this mutation
This mutation preserves the range-based pressure mechanism from the parent while introducing volatility normalization and a longer smoothing window (EMA 60) to address high signal turnover. By incorporating volatility-scaling and market-neutral residual returns, the factor is better equipped to handle regime shifts and improve risk-adjusted performance.

## Insights used
- The current factor uses a 3-bar window for correlation and sum, resulting in high churn (autocorr 0.902). Increasing windows to 10-20 bars will stabilize the signal and reduce turnover costs.
- Signal turnover is high (77.2), significantly penalizing fitness (0.193 penalty). The factor autocorr is 0.899. Increase the EMA window from 20 to 60 to smooth the signal and reduce churn.
- The range oscillator (IMAX-IMIN) and intraday pressure (close/vwap) are combined linearly. Add a volatility normalization term (e.g., divide by TS_STD of returns) to ensure the factor scales correctly across high/low volatility regimes.

## Concrete changes from the parent
1. **Implemented volatility normalization and market-neutralization for the composite alpha signal.** — Volatility scaling ensures the factor is not dominated by high-volatility, noisy regimes, while residualization against market returns isolates idiosyncratic alpha, improving the signal's information content relative to market noise.
2. **Increased temporal smoothing window to 60 bars.** — Expanding the EMA window from 20 to 60 bars significantly reduces signal churn and turnover costs, which is critical given the observed high annual turnover penalty in previous iterations.

