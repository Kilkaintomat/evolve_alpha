# Factor `ec71d347` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`13b112e6`; inspirations=`387ab1af`, `f7f7e417`

## Why this mutation
This factor synthesizes the volume-weighted intraday price pressure mechanism from Parent 2 with the robust smoothing and liquidity-normalization techniques recommended by the insights. By replacing raw price ranges with volume-weighted liquidity dynamics and introducing an EMA filter, we address the high turnover and decay issues observed in the lineage.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The volume-weighted intraday price pressure ((((c-lo)-(h-c))/rng)*v) is clever but noisy. Filter this with volume-weighted moving averages or use relative volume (volume/SMA(volume, 20)) to normalize liquidity shocks.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator using relative liquidity normalization.** — Normalizing volume by its own SMA prevents high-liquidity days from disproportionately skewing the signal, reducing sensitivity to noise while maintaining the core predictive mechanic discovered in Parent 2.
2. **Added EMA smoothing operator to the factor output.** — Applying exponential smoothing significantly reduces the turnover regularizer penalty by increasing signal persistence and lowering the daily churn rate, which addresses the turnover issues found in both parents.

