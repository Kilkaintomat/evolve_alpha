# Factor `51a4325a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`39b8ab94`; inspirations=`51d9f814`, `a372184d`

## Why this mutation
The previous mechanism suffered from extreme turnover and poor persistence. By shifting from a raw 20-bar product to a decay-weighted residual-momentum approach that incorporates volume-price divergence, we stabilize the ranking and reduce the turnover penalty, aiming for higher ICIR and better signal persistence.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce an overnight-intraday decomposition. Compare (Open/Close) returns to standard close-to-close returns to capture gap-specific anomalies that are less crowded than price-quantile strategies.
- Incorporate beta-residualization (REGBETA) explicitly within the entrypoint to align with the target metric, reducing market-correlated noise in the factor values.

## Concrete changes from the parent
1. **Implemented a beta-residualized momentum mechanism using a longer 60-bar lookback for drift detection.** — Residualizing momentum against the market return removes market-wide noise, ensuring the signal captures stock-specific drift. Lengthening the window from 20 to 60 bars aligns better with intraday persistence profiles and reduces signal churn.
2. **Incorporated an overnight gap signal (Open/Close_prev) as a reversal filter.** — Overnight gaps often represent overreactions to news that revert upon market opening. Combining this with residualized momentum creates a multi-factor approach that improves information capture without relying on high-frequency price ratios.
3. **Replaced short-window EMA smoothing with a 60-bar DECAYLINEAR to enforce signal persistence.** — DECAYLINEAR gives more weight to recent observations while maintaining long-term context, which effectively stabilizes the rank series and lowers turnover regularizer impact.

