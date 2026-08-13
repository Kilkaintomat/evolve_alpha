# Factor `50020adf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f790892`; explore=`8fefb0b8`; inspirations=`d6dca84c`, `653beeb9`

## Why this mutation
This mutation preserves the trend-following core from Parent 2 but transforms it from a brittle slope-based signal into a robust, liquidity-and-volatility-aware mechanism. By incorporating volume-based conviction and microstructure spread penalties, we significantly lower the style correlation while maintaining the strong trend-following performance observed in the MOEX environment.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (SLOPE_T/close) is a high-correlation style clone. Mutation must shift from price-trend to liquidity/microstructure.
- [strategy_mutation][beneficial][high]: Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume).
- [strategy_mutation][beneficial][medium]: Integrate microstructure measures: use Corwin-Schultz spread proxy (high/low variation) as a denominator for the momentum signal.

## Concrete changes from the parent
1. **Integrated abnormal volume scaling to modulate trend conviction; multiplied trend by the ratio of current volume to its 60-day moving average.** — High-conviction trends are more likely to persist; scaling by relative volume filters out noise-driven price slopes and helps identify institutional participation.
2. **Introduced Corwin-Schultz-inspired spread penalty as a denominator; used the ratio of high/low prices as a proxy for microstructure noise.** — This penalizes illiquid or highly volatile price action, directing the signal toward cleaner, more reliable trends and reducing style correlation with pure momentum strategies.

