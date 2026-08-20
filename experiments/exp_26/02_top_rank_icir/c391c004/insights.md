# Factor `c391c004` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`c5487299`; inspirations=`efd33ac7`, `324bc5c7`

## Why this mutation
The previous implementation suffered from excessive turnover and low RankIC due to a restrictive multiplicative combination and lack of regime awareness. This evolution shifts to an additive, liquidity-aware composite and introduces macro-conditional tilting to improve signal robustness and decrease turnover, while preserving the beneficial structural components from the parents.

## Insights used
- [strategy_mutation][harmful][high]: The product-based signal (abnormal_vol * price_pressure * gap * momentum) is too restrictive, leading to very low RankIC.
- [signal_turnover][beneficial][high]: Factor autocorrelation (0.944) and turnover (37.1) are excessive relative to the fitness penalty. Increase EMA span significantly.
- [mechanism_design][beneficial][high]: Current momentum is simple 60-day returns. Implement a residual momentum by subtracting the market return.

## Concrete changes from the parent
1. **Replaced multiplicative signal combination with a weighted additive composite and implemented dynamic liquidity filtering.** — Multiplicative signals are highly sensitive to outliers and zero-crossings, often nullifying the entire alpha. An additive combination ensures signals retain their directional influence even when other components are neutral, improving RankIC and stability.
2. **Increased EMA span from 30 to 60 and incorporated a 5-day window for the overnight gap component.** — Expanding the smoothing window and the gap look-back period reduces high-frequency signal churn, lowering the turnover regularizer penalty as evidenced by the high autocorrelation of previous variants.
3. **Introduced residual momentum by subtracting the trailing 252-day beta-adjusted market return.** — Removing market exposure from the momentum component aligns the factor with the beta-neutral fitness metrics and reduces index-related noise in the ranking.

