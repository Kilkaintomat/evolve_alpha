# Factor `05fa2dc1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`07a0c0bb`; explore=`86ac84e8`; inspirations=`9739acdd`, `1e2dc28e`

## Why this mutation
I am synthesizing a new mechanism by combining the price-volume correlation structure of Parent 2 with the liquidity-filtering insights and intraday range momentum suggested by the Parent 1 analysis. By using a 40-bar rolling window for correlation and conditioning it with normalized turnover, I aim to significantly reduce signal churn while increasing the information horizon.

## Insights used
- The current 10-day open-volume correlation shows high turnover (111.8) and poor ICIR (0.011).
- Replace the 10-day correlation with a longer window (e.g., 20-40) to increase signal stability and reduce turnover.
- Exploit price-volume divergence by incorporating Amihud liquidity ratios or daily turnover ratio (turnover) as a conditioning filter

## Concrete changes from the parent
1. **Increased the rolling window length for price-volume correlation from 10 to 40 bars to improve rank stability.** — Short windows cause high signal noise and excessive turnover costs. A 40-bar window provides a more stable, medium-term signal structure.
2. **Integrated a turnover-based liquidity filter to scale the correlation signal by the 60-day median turnover.** — Scaling by turnover suppresses noisy signals from low-liquidity stocks, which improves the cross-sectional quality and reduces the impact of microstructure noise.

