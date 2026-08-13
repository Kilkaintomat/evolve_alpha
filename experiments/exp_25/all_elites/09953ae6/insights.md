# Factor `09953ae6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41f17b6f`; explore=`dca1d967`; inspirations=`3f7be14a`, `2f11b1b9`

## Why this mutation
The previous Parkinson signal was too sluggish (0.999 autocorrelation). I refactored the mechanism to combine liquidity-adjusted volatility with a short-term price-volume flow component to increase signal velocity and diversify away from saturated style clones.

## Insights used
- The signal has extreme autocorrelation (0.999), meaning it is too slow to capture alpha. Add a daily return component or a short-term momentum shift to increase signal velocity.
- Parkinson volatility / turnover ratio shows negative RankIC (-0.0088). Since this is a long-only book, inverting the signal (e.g., -RANK(signal)) may turn negative predictive power into positive performance.
- Implement an Amihud illiquidity measure (abs(ret)/value) as a cross-sectional overlay. The current fitness is penalized by high turnover; weighting by liquidity improves execution costs and stabilizes the book.

## Concrete changes from the parent
1. **Inverted the Parkinson-liquidity factor and added a short-term return-based component to increase signal decay and velocity.** — The original Parkinson signal had negative RankIC, implying it was a contrarian indicator. Inverting it aligns it with the positive performance goal, while adding a 5-day return component addresses the extreme signal sluggishness (0.999 autocorrelation).
2. **Integrated an Amihud-style illiquidity measure to dynamically weight the signal.** — Weighting the signal by inverse illiquidity reduces exposure to names with high transaction costs, which stabilizes the book and reduces turnover penalties, directly addressing the fitness objective.

