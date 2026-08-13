# Factor `57ebcc7f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d5ba88f5`; explore=`6c191064`; inspirations=`6e4b446a`, `29212d5e`

## Why this mutation
The refined factor combines a liquidity-sensitive price-volume mechanism (VWAP pressure) with a structural volume-price correlation component to capture persistent anomalies while avoiding the high-turnover pitfalls of the saturated price-only RSI families. By applying a 60-bar decay window and cross-sectional normalization, the signal is stabilized against T+1 execution lag and turnover penalties.

## Insights used
- The current factor (volatility-to-price ratio) is highly persistent (autocorr 0.995) and suffers from poor IC performance (-0.013). Replace this static volatility measure with a dynamic microstructure signal like Amihud or Corwin-Schultz.
- The 5-day window is too short, leading to high rank autocorr (0.733) and excessive turnover costs. Expanding the window to 20-60 days should stabilize the signal and lower the turnover penalty.
- The factor relies solely on 'close' price. Incorporate volume-price interplay (e.g., VWAP pressure: close/vwap - 1) to capture liquidity-driven alpha rather than just realized price volatility.

## Concrete changes from the parent
1. **Implemented a volume-price interplay metric (VWAP pressure) instead of pure realized volatility.** — VWAP pressure captures liquidity-driven deviations from the fair price, which is more predictive of short-term alpha than realized volatility while being less correlated with standard momentum.
2. **Extended signal window to 60 days with a linear decay function.** — Increasing the memory window reduces signal sensitivity to daily noise, lowering turnover costs and aligning the information horizon with T+1 execution constraints.

