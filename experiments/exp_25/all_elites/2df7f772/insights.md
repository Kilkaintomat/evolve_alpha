# Factor `2df7f772` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f216b10`; explore=`e34509ca`; inspirations=`0b6eb808`, `8723f1ad`

## Why this mutation
This mutation addresses the high turnover and instability of the previous factor by replacing brittle EMA-based trend indicators with a liquidity-conditioned momentum and reversal framework. By integrating a volatility-normalized gap signal with a volume-supported price drift, I reduce signal noise and align the factor's mechanism with microstructure-informed patterns.

## Insights used
- The 126-bar EMA smoothing is excessive (autocorr 0.994), causing high signal lag. Reduce the EMA window to 20-60 to improve the IC decay horizon and sensitivity to recent market regime shifts.
- The model lacks overnight information. Incorporate the gap (open/close_prev) or the intraday range (high-low)/(close_prev) to capture microstructure inefficiencies that current price-mean friction misses.
- The volatility conditioning (1/vol_smooth) interacts with the friction term linearly. Consider using ZSCORE or RANK on the components BEFORE multiplying to prevent the friction signal from being dominated by raw volatility levels.

## Concrete changes from the parent
1. **Replaced high-lag 126-bar EMA smoothing with adaptive, shorter-window 40-bar smoothing.** — Reducing the smoothing window improves sensitivity to recent market regimes while the decay structure still provides enough stability to keep turnover costs manageable.
2. **Introduced volatility-normalized overnight price gaps.** — Integrating the gap signal (open vs previous day's close) allows the model to capture short-term microstructure inefficiencies that were ignored by strictly intraday friction measures.
3. **Implemented cross-sectional ZSCORE normalization on components prior to interaction.** — By normalizing signals like friction and abnormality of volume before multiplication, we prevent extreme values in raw price data from dominating the interaction and creating unstable signals.

