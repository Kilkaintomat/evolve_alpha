# Factor `96cc1cb1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`9f51479c`; inspirations=`083fe757`, `891fe145`

## Why this mutation
Increased the smoothing decay window to reduce high signal turnover and stabilize the rank-correlation. Integrated a volatility-normalized overnight gap and dynamic liquidity pressure to improve signal quality and address regime-dependent performance issues.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.
- Liquidity pressure (vwap/price) is a good mechanism but currently static. Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 200 bars.** — Extending the smoothing window reduces high turnover and costs, allowing the factor to capture more persistent alpha while keeping the signal-turnover_ann within the target range.
2. **Introduced volatility normalization to the overnight gap calculation.** — Normalizing the gap by its rolling standard deviation prevents extreme, noisy gaps in illiquid stocks from dominating the cross-sectional ranking.
3. **Added dynamic liquidity conditioning using turnover-to-moving-average ratio.** — Detecting abnormal volume surges relative to the 60-bar mean helps the factor identify liquidity exhaustion, improving the robustness of the microstructure-based alpha.

