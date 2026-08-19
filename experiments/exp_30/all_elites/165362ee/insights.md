# Factor `165362ee` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`891fe145`; explore=`214b20ca`; inspirations=`66b503d3`, `91deef92`

## Why this mutation
The existing strategy relies on noisy, high-turnover components (overnight gaps and EMA-based residual returns) that fail to survive the 3bp execution lag. This mutation introduces a robust microstructure mechanism by calculating VWAP-to-Close divergence as a proxy for execution pressure and applying a Parkinson range volatility scaler to filter noise, fundamentally shifting from a reactive gap-tracker to a structural liquidity-pressure model.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_reinitialization][fragile][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced high-turnover EMA-based gap signals with a VWAP-divergence mechanism (Close/VWAP - 1) and a Parkinson range volatility scaler.** — VWAP-divergence captures persistent execution friction that is less sensitive to overnight noise than gap returns; Parkinson scaling adapts to intraday volatility regimes, stabilizing the signal against noise without needing to manually tune fixed-window averages.
2. **Switched from a 20-bar EMA to a 60-bar DECAYLINEAR filter for signal persistence.** — A 20-bar EMA reacts too quickly to microstructure noise, causing excessive churn and high turnover costs; 60-bar DECAYLINEAR enforces a longer-term memory that aligns with the T+1 execution lag and reduces signal turnover.

