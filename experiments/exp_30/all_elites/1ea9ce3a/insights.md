# Factor `1ea9ce3a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b65b2140`; explore=`30e22fda`; inspirations=`d0adbe5d`, `fb52ac52`

## Why this mutation
The signal was improved by addressing the high turnover and low RankIC via a more robust liquidity-filtered reversal mechanism. I combined the VWAP-deviation price pressure with an overnight gap reversal signal, scaled by a longer-term Parkinson volatility metric to stabilize the ranking and reduce churn.

## Insights used
- High signal_turnover_ann (518) severely penalizes fitness. DECAYLINEAR(10) is too short for a momentum-based signal, causing excessive trading. Increase decay length to 40-60 bars to stabilize the ranking.
- The overnight gap reversal component is subtracted, but it may be better as a standalone term with a different weight. Consider replacing manual subtraction with a ZSCORE-weighted combination.
- The factor ignores intraday volume dynamics. Incorporate a volume-price correlation or VWAP-deviation term to capture liquidity-based anomalies that momentum alone misses.

## Concrete changes from the parent
1. **Integrated an overnight gap reversal component with an intraday VWAP-deviation reversal signal.** — Combining two orthogonal mean-reversion mechanisms (overnight gap and intraday VWAP pressure) improves signal robustness and coverage, reducing the reliance on a single anomaly.
2. **Increased the smoothing decay window from 10 bars to 50 bars.** — Extending the signal decay horizon significantly reduces annual signal turnover, aligning the trading frequency with the execution commission costs (3bp) and improving net profitability.
3. **Replaced short-lookback Parkinson volatility with a 60-bar lookback for normalization.** — A longer volatility lookback provides a more stable scaler, reducing sensitivity to transient intraday noise and improving RankIC stability.

