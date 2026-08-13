# Factor `7c38b3b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5057e72c`; explore=`c796c1b7`; inspirations=`0b6eb808`, `d59bed17`

## Why this mutation
This model integrates microstructure-informed liquidity filters (Amihud) with high-frequency price pressure signals, applying cross-sectional normalization to stabilize outcomes and reduce outlier sensitivity. The structure aims to improve the RankIC by conditioning price-VWAP deviations on volume-based liquidity shocks.

## Insights used
- [turnover_regularization][beneficial][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated cross-sectional Amihud liquidity conditioning to penalize low-liquidity names which induce slippage.** — Conditioning the factor on Amihud liquidity (abs(ret)/value) improves the model's robustness by down-weighting illiquid assets that negatively impact the long-only book simulator accuracy.
2. **Refined price-pressure and volume-anomaly calculation using TS_RANK normalization before elementwise multiplication.** — Standardizing components via TS_RANK before interacting them prevents dominant, high-magnitude outliers from skewing the signal, leading to more stable cross-sectional rankings.
3. **Adjusted signal decay windows to 40/160 and increased fast_signal weighting relative to the previous version.** — Extending windows while keeping the decay mechanism stabilizes signal turnover and improves the RankIC/Sharpe balance, addressing the high turnover penalty observed in parent versions.

