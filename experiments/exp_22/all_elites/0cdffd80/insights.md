# Factor `0cdffd80` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3b654bd`; explore=`55e4bfdf`; inspirations=`c1e1f625`, `a8c7b0de`

## Why this mutation
This model blends the price-volume interplay mechanism from Parent 2 with a stability-inducing trend following mechanism suggested by the insights. We replace raw volume with abnormal volume to capture institutional flow shocks and smooth the signal using decay to reduce the high turnover cost identified in Parent 2.

## Insights used
- Introduce intraday microstructure features like VWAP vs Close deviations or high-low range volatility (Parkinson) to replace simple price-change signals, aiming to lower style_max_corr and improve RankIC.
- Replace raw volume rank with 'abnormal volume' (volume / EMA(volume, 60)) to capture institutional flow shocks rather than just size ranking.
- The high turnover (signal_turnover_ann=64.5) penalizes fitness unnecessarily. Incorporate a time-series decay (e.g., EMA) on the factor ranking to smooth transitions and reduce turnover regularization costs.

## Concrete changes from the parent
1. **Replaced raw volume ranking with abnormal volume ratio (volume / 60-day EMA) to capture institutional liquidity shocks.** — Raw volume is biased by firm size and creates style crowding; scaling by a longer-term moving average identifies relative surges in activity which often correlate with alpha dissemination.
2. **Incorporated a 20-day EMA decay on the cross-sectional ranking to improve signal persistence.** — High turnover metrics in previous generations suggest the signal is too noisy; applying an exponential moving average to the final rank matrix stabilizes the holdings and reduces the turnover regularizer penalty.

