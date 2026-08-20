# Factor `96d34d3c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`8b06de60`; inspirations=`def4d358`, `374997cf`

## Why this mutation
I am replacing the stagnant price-volume correlation mechanism with a multi-frequency decomposition of price pressure and liquidity risk. By isolating intraday microstructure (open-to-close) from relative price exhaustion (VWAP pressure) and scaling by idiosyncratic Parkinson volatility, the factor targets specific regime-based alpha rather than broad correlations.

## Insights used
- The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- Factor autocorrelation is 0.988, indicating extreme sluggishness. Introduce higher-frequency components or return-based differentials to break the stagnation and improve the RankIC decay horizon.
- Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.

## Concrete changes from the parent
1. **Implemented a multi-factor alpha signal combining intraday price pressure (Close/VWAP) and overnight gap drift (Open/Previous Close), normalized by a rolling Parkinson volatility.** — Moving away from long-window correlation (CORR60) to higher-frequency microstructure metrics addresses the stagnation and poor decay horizon. Normalizing by Parkinson range ensures the signal adapts to local volatility regimes, improving tail-risk performance.

