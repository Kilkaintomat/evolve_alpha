# Factor `5c6bfd11` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09fdd0f5`; explore=`94dd0eae`; inspirations=`7c11e029`, `ff58441d`

## Why this mutation
This evolution targets the high turnover (128.6) and style crowding of the parent by introducing a more robust, multi-horizon decay mechanism and integrating microstructure-based frictions. By replacing the simple 5-day EMA with a dual-window decay approach and adding a Corwin-Schultz liquidity spread estimator, we aim to capture persistent anomalies while dampening noise-driven rank reversals.

## Insights used
- turnover_optimization
- new_mechanism
- signal_mechanics

## Concrete changes from the parent
1. **Implemented a dual-horizon decay mechanism using DECAYLINEAR(60) and DECAYLINEAR(250) to stabilize signal persistency.** — High churn in the parent was driven by short-term EMA smoothing; longer-horizon decay linear windows prioritize stable historical trends over daily noise, reducing the turnover regularizer.
2. **Integrated a Corwin-Schultz spread estimator based on daily high/low ratios to capture microstructure frictions.** — Liquidity-based anomalies are currently under-represented; using the high/low ratio effectively proxies for bid-ask spread expansion, which is a known predictor of future idiosyncratic performance.
3. **Updated the regime-gating mechanism to use ZSCORE(vol_proxy) instead of RANK(vol_proxy).** — ZSCORE preserves information about the magnitude of volatility shocks, allowing for a more nuanced dampening of the signal in extreme market regimes than the ordinal RANK operator.

