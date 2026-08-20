# Factor `93776dad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`70c33364`; explore=`651992da`; inspirations=`220e2e4f`, `f46d4e38`

## Why this mutation
The factor suffers from high turnover and signal instability, evidenced by high signal_turnover_ann and negative martin_recency. I am introducing a stronger decay mechanism (DECAYLINEAR) to improve recency-weighted performance and utilizing a relative volume measure to replace the noisy VWAP pressure component.

## Insights used
- The signal turnover (87.4) is high and significantly penalizes fitness. Increasing the EMA windows beyond 120 or applying a stronger decay to the signals will improve fitness via reduced transaction costs.
- Introduce a liquidity-adjusted cross-sectional factor, such as the Amihud illiquidity measure, to replace the simple vol-weighted gap, which may be sensitive to noise in the volume data.
- The negative martin_recency (-2.25) suggests poor drawdowns in recent periods. Introduce a volatility-scaling mechanism (e.g., dividing signals by trailing 60-day range) to stabilize position sizing.

## Concrete changes from the parent
1. **Replaced EMA smoothing with DECAYLINEAR to allow for more granular control over information decay and recency-weighting.** — DECAYLINEAR provides a sharper information cut-off compared to the infinite tail of EMA, which helps in balancing historical trend capture with recent market regime sensitivity.
2. **Introduced a relative volume-based liquidity filter to replace high-churn microstructure components.** — Relative volume is a more robust proxy for institutional conviction than simple VWAP deviations, reducing spurious signals and improving signal turnover.

