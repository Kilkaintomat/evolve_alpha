# Factor `87041cb9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b1cee47`; explore=`4f3dfe47`; inspirations=`51d455c9`, `67fa6b8b`

## Why this mutation
This evolution addresses the high turnover (187 annual) and negative recency-weighted RankICIR observed in the parent by introducing a more stable rank-based ensemble and increasing EMA smoothing. By shifting from linear ZSCORE interactions to rank-based components, the factor gains cross-sectional robustness against MOEX's liquidity-driven tail risks, while the extended EMA window targets the turnover regularizer penalty.

## Insights used
- Factor turnover is high (187 annual), reducing fitness via regularizer (0.467). Strategy should increase smoothing (e.g., higher EMA windows) to lower signal_turnover_ann and improve net PnL.
- The negative martin_recency (-4.076) indicates inconsistent performance across recent blocks. Suggest introducing trend-quality filters like RSQUARE_T or volatility-weighting to favor more stable, persistent signals.
- The factor uses ZSCORE, which assumes normality. Given tail-risk concerns in MOEX, consider moving to RANK to enforce a uniform distribution across the 50-stock cross-section.

## Concrete changes from the parent
1. **Replaced linear ZSCORE signal interaction with a rank-based ensemble; specifically used RANK() across all components to ensure cross-sectional uniformity.** — ZSCORE assumes normality which is often violated in MOEX tail-risk events. Using RANK() forces a uniform distribution, making the signal intensity invariant to outliers and improving stability across time-periods.
2. **Increased EMA window for smoothing from 90 days to 180 days; introduced a more aggressive decay to mitigate turnover.** — The high annual turnover regularizer (0.467) significantly penalizes fitness. Increasing the smoothing window forces the strategy to be more selective and persistent, reducing transaction costs.
3. **Integrated an RSQUARE_T-based stability filter for the volume-weighted trend; specifically multiplied the trend component by the trend-quality score.** — The poor martin_recency score indicated inconsistent performance. Conditioning the momentum signal on quality metrics (like RSQUARE_T) ensures the factor only expresses conviction when the trend is statistically robust.

