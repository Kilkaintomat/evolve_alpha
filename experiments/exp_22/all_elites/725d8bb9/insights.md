# Factor `725d8bb9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6dca84c`; explore=`fa22de3e`; inspirations=`8fefb0b8`, `2ab1da82`

## Why this mutation
The refined strategy incorporates a dynamic regime-sensitive weighting of the overnight gap while tightening the correlation window to better capture transient microstructure alpha. This addresses the high autocorrelation and poor residual alpha extraction identified in the program insights by improving signal reactivity.

## Insights used
- The signal combines Price-Position and Abnormal Volume via correlation (IC=0.0043, fitness=0.307). The mechanism is currently too slow (autocorr=0.966), leading to high signal turnover (50.2). Introduce faster intraday components.
- The 20-day window for TS_CORR and price channel is likely too long for MOEX liquidity, causing the low RankIC. Reduce windows to 5-10 days to capture more transient alpha.
- The overnight gap (gap) is combined with a static 0.3 weight. Introduce a dynamic weight for the gap based on recent volatility or market regime to better exploit opening price anomalies.

## Concrete changes from the parent
1. **Reduced lookback windows from 20 days to 8 days for microstructure components (correlation and price channel).** — Shortening the window captures transient alpha that currently dissipates before the 20-day signal can react, improving RankIC responsiveness to MOEX-specific liquidity regimes.
2. **Implemented a variance-weighted dynamic blending for the overnight gap component.** — Replacing static weights with a volatility-normalized blending (via inverse TS_STD of returns) allows the factor to downweight gap-based predictions during high-noise/high-volatility periods.

