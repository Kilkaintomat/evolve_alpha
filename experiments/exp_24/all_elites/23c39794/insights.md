# Factor `23c39794` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d491f6d2`; explore=`aaa4e0bd`; inspirations=`8ee0e312`, `921a1e7b`

## Why this mutation
This mutation preserves the structural strength of the volume-aware momentum while introducing cross-sectional liquidity-beta conditioning to address saturation in style-anchored clusters. By replacing static ZSCOREs with robust RANK operations and refining the volatility filter, I aim to improve signal persistence and reduce the turnover regularizer penalty.

## Insights used
- Introduce a new mechanism based on cross-sectional liquidity-beta to market-wide Amihud shocks to differentiate from style-saturated momentum and reversal clusters.
- Replace these with RANK() to handle cross-sectional distributions robustly, as ZSCORE is sensitive to outliers in individual components.
- Consider a shorter-window weighted volatility (e.g., 60-day EMA) to improve tail-risk responsiveness.

## Concrete changes from the parent
1. **Implemented liquidity-beta conditioning as a cross-sectional interaction term.** — By calculating the beta of individual stock turnover to the market-wide Amihud shock, the signal gains exposure to liquidity risk premia distinct from price momentum, reducing correlation with existing style clusters.
2. **Standardized all signal syntheses to use RANK() instead of ZSCORE().** — RANK() mitigates the impact of extreme outliers in individual components which previously caused signal jitter and unnecessary turnover, leading to a more robust cross-sectional ordering.
3. **Transitioned from 252-day rolling volatility to 60-day EMA volatility for tail-risk adjustment.** — Shortening the volatility adaptation window improves responsiveness to changing market regimes, ensuring that signals are dynamically scaled to current risk conditions rather than historical averages.

