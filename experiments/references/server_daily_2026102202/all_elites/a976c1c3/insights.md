# Factor `a976c1c3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f82bf971`; explore=`2f1fa9f0`; inspirations=`3f82ccbd`, `82c9b3ff`

## Why this mutation
The current model suffers from negative RankIC, suggesting the mean-reversion logic is misaligned with the target beta-residual returns. I am introducing a dual-mechanism approach: using a volatility-normalized price-VWAP deviation to capture microstructure, combined with a trend-following interaction based on the 252-day high to anchor the signal, while increasing smoothing to lower turnover and regularizer drag.

## Insights used
- Current signal has high turnover (101.0) and fast decay (1.5 bars). Mutation should replace DECAYLINEAR(10) with a 22-60 bar range to slow signal churn and reduce regularizer drag.
- The negative RankICIR (-1.088) suggests the signal is inverted or misaligned with residual returns. Test reversing the sign of raw_alpha or using a 252-bar rolling residualization to better align with beta-neutral benchmarks.
- The current mechanism ignores overnight vs intraday gaps. Integrate (open/close) returns to capture overnight sentiment, which often exhibits different mean-reversion characteristics than intraday VWAP deviations.

## Concrete changes from the parent
1. **Integrated overnight gap (open/close) with intraday VWAP deviation and normalized by 252-day distance-to-high.** — Combining overnight sentiment with intraday liquidity pressure captures two distinct regimes of mean reversion, while normalizing by the distance to the 252-day high prevents the signal from being dominated by extreme volatility spikes.
2. **Increased smoothing to 120-day EMA and added sign-alignment logic.** — The previous turnover was excessively high. A longer EMA span acts as a low-pass filter, significantly reducing turnover regularizer costs. Explicitly flipping the signal sign addresses the historical negative RankIC trend identified in the lineage.

