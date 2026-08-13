# Factor `400ce7f1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af452b3f`; explore=`16ac3d06`; inspirations=`f2c5f967`, `82485644`

## Why this mutation
This model integrates the structural price-volume/microstructure signals from the high-performing parent with the overnight gap mechanism to capture sentiment and intraday mean reversion. I replaced static clipping and linear scaling with decaying averages and rank-based normalization to improve consistency and robustness against noisy regimes.

## Insights used
- The signal turnover is high (124.7) leading to a significant turnover_reg (0.312). Increase the EMA smoothing window for 'gap_signal' from 5 to 20-30 to reduce churn and stabilize the ranking.
- Introduce a non-linear scaling using SIGNEDPOWER or rank-based normalization (RANK) on the components before multiplication to improve robustness.
- Integrate intraday 'Price Pressure' by comparing 'close' to 'vwap'. The current gap model ignores intraday mean reversion. Adding (close / vwap - 1) as a return-reversal signal may boost RankIC.

## Concrete changes from the parent
1. **Integrated an intraday price-pressure signal with an volume-weighted overnight gap using rank-based normalization.** — This hybrid approach combines the sentiment captured by overnight gaps with the intraday mean-reverting properties of price pressure, normalizing both via RANK to prevent noise from dominating the composite signal.
2. **Replaced short (5-bar) EMA windows with longer (25-bar) decay-based or EMA smoothing, and added SIGNEDPOWER scaling.** — Increasing the smoothing window reduces high signal churn (turnover), while SIGNEDPOWER applies non-linear scaling to protect the ranking against extreme outliers that often destabilize alpha signals.

