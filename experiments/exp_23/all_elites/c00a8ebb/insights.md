# Factor `c00a8ebb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e46f4fbc`; explore=`fecfff8b`; inspirations=`12325c0d`, `4f846b8e`

## Why this mutation
I am addressing the high turnover and instability by introducing a stronger volume-normalized gap alpha and replacing the brittle volatility threshold with a more robust, non-linear regime gate. These changes focus on reducing signal churn while preserving the predictive power of the momentum-gap combination.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_refinement][beneficial][low]
- [parameter_optimization][rigid][medium]

## Concrete changes from the parent
1. **Implemented volume-weighted overnight gap alpha; specifically normalized the gap by the ratio of overnight volume to recent average volume to ensure high-conviction overnight moves dominate.** — This filters low-conviction overnight noise that previously contributed to churn, addressing the high turnover observed in the parent.
2. **Replaced the binary sigmoid regime gate with a more persistent EMA-based volatility modulator; specifically using a longer 60-day EMA of Parkinson volatility to drive regime-sensitive scaling.** — This provides a smoother, more persistent regime signal that helps reduce the factor's sensitivity to transient daily noise, directly improving signal stability.
3. **Shifted momentum lookback from 60 to 40 days to better balance trend robustness and agility.** — The 60-day window was too slow for the current market regime; a 40-day window improves responsiveness to momentum shifts without re-introducing high-frequency decay.

