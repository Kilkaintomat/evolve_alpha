# Factor `255b6b5d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`417fafba`; explore=`fe8da9dc`; inspirations=`db959d79`, `e92da20f`

## Why this mutation
The program leverages microstructure signals (VWAP pressure) combined with regime-dependent volatility dampeners (Parkinson range) to improve signal persistence and reduce noise. By incorporating overnight gap dynamics and a more robust liquidity normalization via log-turnover, the model better captures information diffusion while maintaining cross-sectional stability.

## Insights used
- strategy_mutation
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Integrated an overnight gap component and scaled it by relative volume to capture information diffusion persistence.** — Overnight gaps often harbor under-reacted information; scaling by relative volume isolates high-conviction moves, improving the signal's information content compared to pure intraday momentum.
2. **Replaced simple return-based volatility with a Parkinson-range based dampener.** — Range-based volatility captures intraday price dispersion better than simple return standard deviation, providing a more reliable dampener for volatile regimes and improving the Martin ratio.
3. **Implemented logarithmic turnover-to-ADV normalization for liquidity conditioning.** — Using log transformation for liquidity dampens the impact of extreme turnover spikes, preventing illiquid names from polluting the signal ranking and improving robustness.

