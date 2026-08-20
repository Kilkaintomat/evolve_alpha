# Factor `731c2539` — how the LLM arrived at it

**Mutation archetype:** Hybrid Archetype

**Parents:** exploit=`5275255c`; explore=`85d425db`; inspirations=`833eb758`, `8587662c`

## Why this mutation
This mutation improves model stability and turnover profile by replacing rigid fx-driven regime gating with a more robust cross-sectional momentum decay mechanism, while introducing liquidity-aware microstructure indicators to capture intraday frictions. By tuning volatility scaling and incorporating cross-sectional lead-lag signals, the factor becomes more adaptive to structural shifts without resorting to high-churn parameters.

## Insights used
- strategy_mutation
- turnover_optimization
- microstructure_mechanism

## Concrete changes from the parent
1. **Replaced the binary macro-regime gate with a smoother, cross-sectional volume-to-turnover ratio filter.** — The binary tanh-based USDRUB gate created regime-switching volatility that penalized martin_recency; replacing it with a continuous liquidity filter improves signal stability and reduces sensitivity to macro noise.
2. **Integrated cross-sectional lead-lag interaction by incorporating lagged IMOEX moves.** — Capturing the cross-sectional correlation with lagged market returns improves the diffusion of structural information into the alpha signal, directly addressing low rank_ic observed in previous generations.
3. **Adjusted the Parkinson range volatility scaling window to a longer 60-day horizon.** — Short-horizon volatility scaling (20-day) was found to be overly sensitive to noise, causing excessive signal turnover; extending this horizon stabilizes the ranking and yields a more sustainable turnover profile.

