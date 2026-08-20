# Factor `044399ee` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a104652`; explore=`ec623c78`; inspirations=`0f6e8769`, `bf8bbfe2`

## Why this mutation
This model addresses the excessive turnover and suboptimal drawdown control observed in recent generations by combining microstructure-based price pressure with a more robust, volatility-adjusted smoothing mechanism. By incorporating a VWAP-gap feature and replacing the rigid TS_ARGMAX with a more stable, volatility-scaled flow signal, we aim to enhance signal persistence and reduce the turnover regularizer penalty.

## Insights used
- The current 3-day correlation window is too short; signal_turnover_ann is 96 (high), causing a large regularizer penalty. Increase correlation windows (e.g., 20) to smooth turnover and improve the RankICIR.
- The factor relies solely on high/volume correlation. Incorporate vwap-gap features (close vs vwap) to introduce structural price-volume interplay and improve the beta-neutral book (currently negative B2 PnL).
- The negative Martin ratio indicates poor drawdown management. Introducing a volatility-scaling term (e.g., inverse of 20-day rolling return volatility) would scale down positions during turbulent regimes.

## Concrete changes from the parent
1. **Expanded the fundamental correlation window from 3 to 20 days and replaced the double-rank transformation with continuous correlation values.** — Increasing the window smooths out daily microstructure noise, reducing turnover costs, while using raw correlation values preserves cross-sectional signal magnitude that RANK() suppresses.
2. **Integrated a VWAP-based price pressure component and volatility-scaled position sizing.** — VWAP metrics capture institutional accumulation patterns more effectively than raw high-low ranges, while inverse-volatility scaling improves the Martin ratio by reducing exposure to high-volatility, high-drawdown regimes.

