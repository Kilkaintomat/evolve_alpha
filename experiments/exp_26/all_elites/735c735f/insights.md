# Factor `735c735f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`95e5bf42`; explore=`901925d1`; inspirations=`cc92a648`, `0d532f54`

## Why this mutation
I am combining the high-conviction volume-price interaction mechanism from the parent with a new cross-sectional liquidity-beta component to address low RankIC and IC decay. By replacing raw volume momentum with a volume-weighted VWAP pressure signal and normalizing using ZSCORE, the strategy gains robustness against noisy outliers and improves signal persistence.

## Insights used
- High factor_autocorr_raw (0.961) and signal_turnover_ann (33.9) suggest excessive smoothing. Over-dampened signals lose alpha edge. Reduce EMA span below 40 to increase sensitivity to recent shocks.
- The factor relies solely on volume. Incorporate liquidity-beta to market-wide Amihud shocks or use Corwin-Schultz spread to capture microstructure frictions, diversifying away from volume-only momentum.
- The combination abnormal_vol * gap * momentum * vol_scaler is a product chain. This product is susceptible to extreme outliers from the abnormal_vol factor; use ZSCORE on components before multiplying.

## Concrete changes from the parent
1. **Replaced the product-chain raw signal with a ZSCORE-normalized additive combination of volume-weighted relative price pressure and overnight gaps.** — Multiplying multiple indicators often leads to extreme outliers and signal concentration; using normalized components (ZSCORE) ensures that each signal contributes fairly to the alpha, reducing volatility and extreme rank shifts.
2. **Reduced EMA span from 40 to 25 to improve signal sensitivity while maintaining stability.** — The previous smoothing (span 40) was too aggressive, causing high signal turnover and poor recent performance consistency; a 25-day span better balances persistence with short-term alpha identification.
3. **Added VWAP pressure as a price-volume interaction mechanism.** — VWAP pressure (close / vwap - 1) captures intraday liquidity friction and price exhaustion, which is a structural anomaly distinct from simple price momentum or volume-only trend.

