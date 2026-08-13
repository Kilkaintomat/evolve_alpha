# Factor `81b0bf6e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b97ea609`; explore=`407b1085`; inspirations=`2d829e38`, `4823b4ba`

## Why this mutation
The factor currently suffers from high autocorrelation (0.977) and style crowding. I will introduce an Amihud-like liquidity-risk measure and transition the residual trend to a slope-based indicator (SLOPE_T) to improve signal quality, while balancing responsiveness with a 40-bar decay window to reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor suffers from high factor_autocorr_raw (0.977) and style_max_corr (0.839), indicating it is a slow-moving clone of momentum/volatility factors.
- [policy_bias_optimization][beneficial][medium]: The residual trend (40-bar EMA) is highly correlated with style anchors. Replace the simple EMA with a slope-based trend indicator (SLOPE_T) to improve signal quality.
- [mechanism_expansion][beneficial][high]: Current microstructure signals (CS spread, relative volume) are static. Introduce a dynamic Amihud liquidity measure.

## Concrete changes from the parent
1. **Replaced the EMA-based residual trend with a SLOPE_T-based trend indicator to improve signal quality and reduce library crowding.** — SLOPE_T captures the directional velocity of residuals rather than just the level, which is less prone to the slow, momentum-like smoothing that contributes to high style correlation.
2. **Introduced a dynamic Amihud-inspired liquidity risk component (absolute return divided by volume).** — Incorporating an Amihud-style liquidity measure adds a microstructure-based anomaly that is distinct from existing momentum/reversal styles, helping lower style_max_corr.
3. **Adjusted the lottery penalty window from 5 to 40 days to better capture sustained lottery-pumping effects.** — Aligning the lottery penalty window with the residual trend information horizon ensures that speculative junk is filtered based on sustained pump behavior rather than short-lived spikes.

