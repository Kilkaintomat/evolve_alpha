# Factor `97a39406` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3549d991`; explore=`b24f90c2`; inspirations=`a76e32d1`, `4acd96ac`

## Why this mutation
This factor departs from simple momentum by combining a volatility-scaled overnight-intraday gap signal with abnormal turnover to capture microstructure frictions. By moving to a multi-component, regime-adaptive design, it addresses the style-crowding issue found in the parent while improving the information decay profile.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce overnight vs intraday decomposition.
- [strategy_mutation][beneficial][medium]: Explore liquidity-microstructure (Corwin-Schultz spread) as a substitute for simple Parkinson range.
- [parameter_tuning][beneficial][medium]: The abnormal_vol factor... Replacing this with a relative volume rank... may improve RankIC.

## Concrete changes from the parent
1. **Implemented an overnight-intraday decomposition combined with relative abnormal turnover.** — Overnight gaps often hold different informational content than intraday moves, helping to differentiate from pure momentum. Combining this with a volatility-normalized turnover ratio isolates institutional flow, which is more predictive of short-term alpha.
2. **Replaced static volatility scaling with a relative cross-sectional volatility rank.** — Static scaling is often too sensitive to regime shifts. By ranking volatility cross-sectionally, the factor relative-performance signal is normalized, which improves consistency across market regimes and helps mitigate drawdown.

