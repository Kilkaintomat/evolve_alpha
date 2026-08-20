# Factor `98026774` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26eccb34`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `02e208af`

## Why this mutation
I am introducing a liquidity-adjusted volume shock mechanism to replace the noisy price-trend component, addressing the high style correlation while maintaining performance. By integrating a relative turnover measure and reducing the smoothing window, the signal becomes more adaptive to microstructure shifts while lowering the excessive persistence that led to high style max correlation.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on raw returns normalized by range. With style_max_corr of 0.871, it acts like a momentum clone. Shift to liquidity-adjusted volume-price interplay to improve diversification.
- [strategy_mutation][beneficial][medium]: The liquidity weight log(v+1) is static. Replace with a relative turnover measure like turnover/TS_MEAN(turnover, 20) to focus on abnormal volume shocks rather than just size.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.968, indicating excessive persistence. Reduce the 63-bar DECAYLINEAR to 21 or 30 to increase turnover adaptability and capture faster mean-reversion signals.

## Concrete changes from the parent
1. **Implemented a relative turnover ratio to capture abnormal volume shocks; specifically replaced static log(volume) with turnover/TS_MEAN(turnover, 20).** — Static liquidity weights often favor large-cap stocks by default, causing high style correlation. Abnormal volume shocks are a more distinct micro-signal that helps capture liquidity-risk premia rather than pure price momentum.
2. **Reduced the smoothing window duration to increase signal responsiveness; specifically decreased the DECAYLINEAR window from 63 to 21 bars.** — The 63-bar window was contributing to high rank autocorrelation (0.968) and rigid persistence. A shorter window allows the factor to catch mean-reversion faster, reducing the risk of being trapped in stale momentum positions.

