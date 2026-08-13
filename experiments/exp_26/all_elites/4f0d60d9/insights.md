# Factor `4f0d60d9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d72c9034`; explore=`07a3beba`; inspirations=`5b023ca6`, `b35abf8d`

## Why this mutation
I integrated a volatility-adjusted gap and residualized momentum to improve signal durability and beta-neutral performance. By scaling abnormal volume with a non-linear power transform, I amplified high-conviction liquidity signals while preserving the established EMA smoothing structure to keep turnover costs in check.

## Insights used
- Factor turnover is high (33.9) relative to the target (<10). Current DECAYLINEAR(20) is insufficient to constrain churn. Increase smoothness by extending decay windows or applying exponential smoothing (EMA) to the final output.
- The overnight_gap component is simple. Replace it with a volatility-adjusted gap: (open/close_prev - 1) * volume_weight, or use high/low ratios to gauge intraday pressure vs overnight moves.
- The abnormal_vol factor (ZSCORE of turnover ratio) is currently linear. Apply a non-linear transform like SIGNEDPOWER(abnormal_vol, 2) to increase the weight of high-conviction liquidity spikes.

## Concrete changes from the parent
1. **Implemented volatility-adjusted overnight gap and residualized momentum.** — Residualizing momentum improves beta-neutral book performance, while scaling the gap return by volume weight captures information leakage more effectively than simple price returns.
2. **Introduced non-linear scaling (SIGNEDPOWER) on abnormal volume.** — Non-linear transformation amplifies high-conviction liquidity spikes, which typically signal stronger alpha conviction than moderate, noise-dominated fluctuations.
3. **Extended EMA smoothing span from 40 to 120.** — Increasing the smoothing window significantly reduces signal churn and turnover costs, which is critical for maintaining fitness in a high-turnover environment.

