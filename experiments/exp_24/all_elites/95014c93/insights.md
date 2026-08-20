# Factor `95014c93` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a9937ecd`; explore=`f7f7e417`; inspirations=`9739acdd`, `86ac84e8`

## Why this mutation
This model synthesizes a volatility-momentum hybrid with modern market-neutrality techniques. By incorporating REGBETA residualization and smoothing the volatile regime-switching component using EMA, I aim to lower turnover and improve the information horizon while addressing the beta-exposure weakness identified in the parent.

## Insights used
- strategy_mutation: The beta-neutral book B2 underperforms (b2_sharpe: 0.068), suggesting the alpha is not orthogonal to the market. Residualize the entire factor against `mkt_ret` using REGBETA.
- mechanism_design: The current logic mixes close prices and volatility, making the factor volatile. Replace the standard deviation component with a cross-sectional liquidity metric like turnover or Amihud ratio to capture structural frictions.
- noise_reduction: The ternary `_ite` function using pct_change is extremely sensitive to daily noise. Use SMA_CN on the volatility component to stabilize the regime switching input.

## Concrete changes from the parent
1. **Integration of REGBETA to residualize the factor against market returns, ensuring orthogonality.** — Residualization removes market-beta noise, directly targeting the identified low Sharpe in beta-neutral books and ensuring the alpha captures idiosyncratic security performance.
2. **Replacement of raw standard deviation with a stability-filtered turnover-based volatility anomaly.** — Replacing standard deviation with turnover-based regime indicators reduces signal sensitivity to extreme price events and anchors the factor in structural liquidity frictions rather than pure price volatility.

