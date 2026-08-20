# Factor `11e688a6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5200a996`; explore=`78946d69`; inspirations=`3a45e369`, `487d579e`

## Why this mutation
This mutation introduces a liquidity-sensitive filter using Amihud-style volume-to-return relationships to replace the crude relative range filter, addressing the high signal turnover and poor consistency. I also decompose price returns into overnight gaps and intraday changes to exploit informational advantages in microstructure, aiming to improve RankIC and signal persistence.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [strategy_innovation]

## Concrete changes from the parent
1. **Replaced the relative range volatility filter with an Amihud-inspired liquidity-adjusted volatility penalty.** — The previous range-based approach was too sensitive to microstructure noise; using the relationship between volume and return (Amihud) provides a more robust estimate of liquidity-related volatility, reducing churn.
2. **Decomposed returns into overnight gaps and intraday price changes.** — Overnight gaps often contain distinct information from intraday moves; separating these allows the alpha to weight overnight persistence differently from intraday reversal, reducing style correlation and improving RankIC.

