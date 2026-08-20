# Factor `6b30cbf5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e21a63bf`; explore=`1f2a17b6`; inspirations=`f2c5f967`, `84cffe73`

## Why this mutation
I introduced a regime-aware volatility-adjusted momentum signal and integrated an overnight/intraday return split to capture microstructure drift. These changes address the high turnover and inconsistent performance (negative Martin ratio) of the parent by smoothing signals and diversifying alpha sources beyond raw price momentum.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax.
- The Martin ratio is negative (-1.698), indicating inconsistent performance. Add a volatility-normalizing layer.
- Introduce a cross-sectional interaction with 'overnight' vs 'intraday' return decomposition to exploit gap behavior.

## Concrete changes from the parent
1. **Introduced volatility-adjusted momentum with extended 60-bar EMA smoothing and daily return standard deviation scaling.** — This stabilizes rank autocorrelation and reduces turnover by penalizing noisy high-volatility price swings, transitioning from a reactive momentum signal to a persistent trend-following mechanism.
2. **Implemented overnight gap normalization using cross-sectional ZSCORE and intraday return interaction.** — Exploiting the gap between previous close and current open captures sentiment drifts that price-only momentum ignores, diversifying alpha and improving the signal's information horizon.
3. **Added a macro-regime filter based on the sign of the 20-day USDRUB trend.** — Conditioning the factor on macro trends forces the signal to align with broader market regimes, reducing exposure during volatile periods and improving the consistency of returns (Martin ratio).

