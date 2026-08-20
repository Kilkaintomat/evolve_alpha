# Factor `a743589a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f1fc6789`; explore=`3e6f36fe`; inspirations=`98ee55d0`, `4eecc7f6`

## Why this mutation
The current signal mechanism suffers from high turnover and low RankIC due to erratic 3-day reversal and binary thresholds. I am replacing these with a robust, volume-weighted momentum and microstructure mechanism that incorporates adj_close for better consistency and uses decay-based smoothing to enforce low signal churn.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion
- feature_engineering

## Concrete changes from the parent
1. **Implemented a volume-conditioned residual momentum signal using adj_close; replaced binary thresholds with continuous volatility-adjusted weighting.** — Binary switches and short-term reversals create high noise and turnover. A continuous, volume-adjusted residual momentum signal provides a more stable, persistent alpha that effectively filters out noise in the liquid cross-section.
2. **Integrated an abnormal turnover filter to refine liquidity-sensitive stock selection; specifically using median 60-bar turnover relative to current bar turnover.** — High turnover (85.2) limits fitness by capturing market noise. Abnormal volume metrics help isolate regime shifts and reduce the churn associated with unstable intraday price movements.

