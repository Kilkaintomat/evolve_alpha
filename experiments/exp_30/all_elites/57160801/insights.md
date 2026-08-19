# Factor `57160801` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`f409f5c4`; inspirations=`82579af3`, `c0574e5b`

## Why this mutation
This factor synthesizes a liquidity-sensitive price-volume interplay mechanism (intraday price pressure) with a structural overnight-intraday decomposition to capture alpha while lowering style correlation. By smoothing the signal with EMA and normalizing cross-sectionally, we address the turnover and stability issues identified in the parent lineage.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_shift][beneficial][medium]
- [signal_decomposition][beneficial][medium]

## Concrete changes from the parent
1. **Implemented intraday vs. overnight return decomposition and VWAP-to-Close pressure.** — Exploiting the discrepancy between overnight gaps and intraday momentum improves alpha generation beyond simple price trends, while comparing Close to VWAP captures liquidity-driven reversal signals common in MOEX.
2. **Applied exponential smoothing (EMA) and cross-sectional Z-score normalization.** — Smoothing reduces signal noise and transaction costs (turnover), while Z-scoring improves cross-sectional rank stability, directly addressing the turnover and RankIC stability issues.

