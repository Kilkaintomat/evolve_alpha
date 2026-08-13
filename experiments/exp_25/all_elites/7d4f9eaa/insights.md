# Factor `7d4f9eaa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`15b7dd49`; explore=`e126fdcd`; inspirations=`014ce496`, `e0af473d`

## Why this mutation
The refined signal combines microstructure (price-VWAP divergence) with a volatility-adjusted volume exhaustion mechanism to address high turnover and improve signal quality. By integrating an intraday gap component and normalizing for volatility, the factor reduces noise, improves signal persistence, and mitigates lottery-stock risk, directly addressing the observed high turnover and MDD.

## Insights used
- High factor_autocorr_raw (0.945) suggests a very slow signal. Introduce faster components or volatility-based scaling to increase turnover efficiency and reduce the current 56.3 annual turnover.
- Volume anomaly (v/TS_MEAN) is currently positive. Invert the logic to detect 'volume exhaustion' as a contrarian signal, as high relative volume often precedes reversal.
- Add a penalty for stocks with extreme recent volatility (TS_STD, 20) to avoid 'lottery' stocks that inflate drawdown, currently at 0.5048 MDD.

## Concrete changes from the parent
1. **Introduced volatility-adjusted contrarian volume signal; specifically inverted volume-to-mean ratio to capture volume exhaustion.** — High relative volume often signals retail exhaustion or climactic moves. By inverting the volume anomaly, the factor shifts from trend-following to reversal, which improves signal edge in volatile liquid regimes and reduces crowding.
2. **Added an intraday gap component (open divided by previous close) to the composite signal.** — Overnight information is distinct from intraday microstructure. Incorporating this component captures discontinuous returns, adding an independent, high-frequency signal layer that increases RankIC efficiency.
3. **Implemented a rolling volatility penalty using TS_STD(20) to filter extreme price movements.** — High-volatility lottery stocks contribute disproportionately to drawdown. Dividing the signal by rolling volatility acts as a dampener, ensuring that the model focuses on stable, predictable microstructure pressure rather than noise.

