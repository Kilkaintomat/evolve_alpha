# Factor `24477a20` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`275ce19e`; explore=`65738401`; inspirations=`09e4f087`, `1606eedb`

## Why this mutation
I am combining the high-conviction residual momentum from Parent 2 with a more robust risk-adjustment mechanism. By replacing the brittle 21-day Parkinson dampener with a 63-day EMA and introducing a non-linear volume-price interaction, I expect to improve both signal persistence and drawdown consistency.

## Insights used
- [turnover_optimization]
- [mechanism_search]
- [risk_management]

## Concrete changes from the parent
1. **Increased the EMA lookback for Parkinson volatility dampener from 21 to 63 days.** — A 21-day window is prone to excessive noise, leading to erratic signal scaling and high turnover. A 63-day window provides a more stable estimate of risk, improving signal persistence and reducing turnover costs.
2. **Introduced a volume-price interaction term (vwap/close ratio) to capture microstructure inefficiencies.** — Microstructure friction often manifests as price drift relative to intraday VWAP. This non-linear term captures short-term over/underpricing distinct from traditional momentum, adding independence to the signal family.

