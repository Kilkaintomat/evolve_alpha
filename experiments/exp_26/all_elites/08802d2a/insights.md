# Factor `08802d2a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`121487b7`; explore=`981b9f10`; inspirations=`4f08f7e3`, `99f1e5af`

## Why this mutation
This strategy targets the high style_max_corr and high turnover of the parent by introducing a multi-scale microstructure signal and a more robust, cross-sectional regime gate. By combining a 60-day EMA for persistence with asset-specific volatility scaling, we expect to stabilize the signal and reduce the execution-cost burden while improving adaptivity to regime shifts.

## Insights used
- The current signal relies on overnight and intraday momentum which are saturated families. Switch to microstructure-based signals like Corwin-Schultz spread or Amihud liquidity-beta to improve the style_max_corr (currently 0.869).
- Factor autocorrelation is 0.896, near the 0.9 threshold. Increase EMA lookbacks in the vw_trend component to reduce churn and decrease signal_turnover_ann, which currently penalizes fitness by 0.197.
- The regime gate uses mkt_vol, which is global. Replace with cross-sectional volatility (e.g., individual stock return standard deviation) to account for name-specific risk rather than just market-wide shifts.

## Concrete changes from the parent
1. **Replaced return-based momentum with a microstructure-pressure metric using close-vwap divergence.** — Return-based momentum is highly saturated; using price-vs-vwap divergence captures intraday microstructure imbalances that are less crowded.
2. **Implemented cross-sectional asset-level volatility scaling as a regime-adaptive gate.** — Replacing global market volatility with stock-specific return standard deviation allows the signal to discount names undergoing idiosyncratic risk spikes, improving overall portfolio stability.
3. **Increased EMA smoothing span for signal persistence.** — Expanding the EMA window from 15 to 60 days reduces high-frequency signal churn and lowers turnover-related costs, directly addressing the turnover penalty burden.

