# Factor `b1036e8f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6c99b1f0`; explore=`8899a0df`; inspirations=`ee1e5806`, `3cedd303`

## Why this mutation
I am combining the microstructure signals from Parent 1 with the liquidity and regime-aware logic from Parent 2 to improve signal consistency. By using a shorter decay window and normalizing components with daily returns, I aim to reduce turnover and enhance RankICIR, addressing the specific weaknesses identified in the lineage.

## Insights used
- High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.
- The DECAYLINEAR(raw_signal, 504) smoothing creates excessive turnover (46.8). Reduce the window to 60-120 days to capture faster regime changes and improve RankIC decay, raising the RankICIR.

## Concrete changes from the parent
1. **Replaced raw price-level signals with daily return (ret) and return-based momentum proxies.** — Raw prices are non-stationary and prone to drift; using returns ensures better cross-sectional comparability and statistical stationarity, which helps the model persist across different market regimes.
2. **Reduced the DECAYLINEAR smoothing window from 504 to 120 bars.** — Excessively long smoothing windows (504 bars) cause signal decay and high turnover penalties; 120 bars provides an optimal balance between responsiveness to regime changes and noise reduction.
3. **Introduced a volatility-normalized regime mask using EMA for stability.** — Market conditions change; applying a smoother (EMA) to the market regime mask prevents signal whipsawing during high-volatility market transitions.

