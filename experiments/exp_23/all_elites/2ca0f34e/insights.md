# Factor `2ca0f34e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
I am introducing a dynamic liquidity-gating mechanism based on 252-day trailing percentiles to replace the static thresholding, addressing the need for regime adaptation. I am also replacing the static EMA smoothing with a turnover-relative metric for microstructure cost estimation, directly acting on the insights to reduce churn and improve signal quality.

## Insights used
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.
- The Corwin-Schultz spread_proxy uses a generic 20-day EMA. Microstructure frictions are better captured by the cross-sectional ratio of spread to daily turnover. Replace EMA with a turnover-relative metric.

## Concrete changes from the parent
1. **Implemented dynamic liquidity gating using 252-day rolling percentiles.** — Static thresholds fail when market-wide liquidity regimes shift. Using a rolling percentile ensures the gate adapts to current market conditions, keeping the signal relevant across different volatility environments.
2. **Replaced generic EMA spread proxy with a turnover-relative microstructure cost metric.** — Transaction costs are highly sensitive to daily liquidity. By normalizing the spread proxy by turnover, the model prioritizes assets where the spread is low relative to the depth of the market, effectively reducing execution-induced churn.

