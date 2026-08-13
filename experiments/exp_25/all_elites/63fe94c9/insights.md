# Factor `63fe94c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`160bad77`; explore=`bd20f499`; inspirations=`72be62d8`, `2ea89340`

## Why this mutation
I am replacing the slow, binary macro-trend mechanism with a continuous 21-day volatility-scaled trend to increase signal responsiveness. Additionally, I introduced a Corwin-Schultz spread proxy to complement the Amihud-illiquidity factor, diversifying the microstructure risk capture while preserving the stable 60-day EMA ranking approach.

## Insights used
- [strategy_mutation][harmful][high]: The macro-conditioning using USDRUB trend (252-bar DELTA) is too slow (rank autocorrelation 0.952). Replace the long-term trend with a 21-bar short-term regime sign to capture faster shifts.
- [mechanism_expansion][beneficial][high]: The model ignores microstructure frictions beyond Amihud. Add a Corwin-Schultz spread proxy (high/low ratios) as an additional component to the liquidity-risk factor for better signal diversity.

## Concrete changes from the parent
1. **Replaced the 252-bar binary USDRUB trend with a 21-day continuous trend signal using TS_MEAN and DELTA.** — The 252-bar window was overly rigid, leading to high rank autocorrelation (0.952). A 21-day window provides faster regime adaptation, enabling the signal to capture macro-volatility shifts more effectively.
2. **Integrated a Corwin-Schultz spread proxy (log(high/low) ratio) as an additional liquidity risk component.** — Expanding the microstructure friction metrics beyond just Amihud (return/turnover) captures a more holistic view of trading costs, which improves signal robustness across different liquidity regimes.

