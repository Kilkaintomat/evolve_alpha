# Factor `a969e3e9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e57d9481`; explore=`78946d69`; inspirations=`3a45e369`, `51fed563`

## Why this mutation
The existing momentum-reversal blend is saturated and shows high turnover. I am replacing the hand-tuned momentum blend with a multi-horizon rank-based correlation mechanism and introducing an Amihud-inspired liquidity filter to improve regime-specific robustness and consistency.

## Insights used
- strategy_innovation
- mechanism_design
- parameter_tuning

## Concrete changes from the parent
1. **Replaced rigid hand-tuned momentum weights with a multi-horizon rank-based correlation blend.** — Rank-based correlations are more robust to outliers and time-varying regime shifts than fixed weights, allowing the model to adapt to different decay stages of momentum more flexibly.
2. **Introduced an Amihud-style liquidity impact term (value/abs(ret)) as a filter.** — Liquidity-sensitive metrics help identify regimes where price movements are driven by institutional flow rather than microstructure noise, improving the beta-neutral book's quality.
3. **Integrated an overnight gap component (close_t-1 to open_t) to complement close-to-close momentum.** — Overnight gaps capture unique information flows and reduce reliance on microstructure-heavy intraday pricing, mitigating the high turnover observed in previous iterations.

