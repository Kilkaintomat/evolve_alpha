# Factor `303cb343` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`7aa3d0c9`; inspirations=`08b9a653`, `73319f37`

## Why this mutation
The prior iteration suffered from excessive turnover (125.0), drowning out signal content with cost and regularizer penalties. By integrating a 40-day EMA smoothing buffer and shifting to an additive combination of microstructure signals, this mutation reduces churn while preserving the predictive power of the overnight gap and liquidity-spread mechanisms.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Increased signal smoothing from 5-bar to 40-bar EMA to lower turnover; specifically applied to the multiplicative components before ranking.** — High frequency (short window) signals created excessive churn (125.0 signal turnover). Increasing the EMA window forces the model to capture more persistent microstructure anomalies rather than daily noise.
2. **Transitioned from multiplicative combination of signals to an additive, rank-based ensemble.** — Multiplicative signals are highly non-linear and sensitive to regime shifts; additive rank combinations are more robust cross-sectionally and align better with the B2 beta-neutral projection.
3. **Expanded the Corwin-Schultz spread clipping range to capture wider liquidity regimes.** — Restricting the clip to [0.01, 0.5] ignored extreme tail liquidity events. A wider, more dynamic range allows the factor to better identify stocks with structural liquidity frictions.

