# Factor `8f8a7f7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ccdaa1c7`; explore=`30496885`; inspirations=`e143a3de`, `8fa6ded9`

## Why this mutation
The mutation replaces the complex, noisy volatility-based skewness anomaly with a robust volume-price interplay mechanism, specifically volume-divergence on momentum. By integrating an overnight-intraday decomposition and sharpening the beta-neutralization window to 60 days, we reduce style crowding and improve signal responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Integration of volume-price divergence (correlation between returns and volume) to filter momentum signals.** — This filters out 'fake' momentum legs where price moves occur without trading conviction, reducing signal noise and improving RankIC.
2. **Decomposition of overnight (Open/Close_prev) and intraday (Close/Open) components.** — Exploiting unique gap behavior adds an informational dimension distinct from pure close-to-close momentum, reducing correlation with standard style factors.
3. **Reduction of REGBETA estimation window from 252 to 60 days.** — Faster beta adaptation ensures more accurate residualization in shifting macro regimes, leading to cleaner idiosyncratic alpha.

