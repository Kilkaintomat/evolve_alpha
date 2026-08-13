# Factor `3d36699e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`03562906`; inspirations=`17228ac6`, `c29e2241`

## Why this mutation
The current factor suffers from high turnover and weak recency-adjusted performance. I am re-engineering the momentum mechanism by adding a liquidity-weighted regime filter and replacing the simple vol-dampener with a robust Parkinson-based structure, which historical lineage shows improves Sharpe and risk-adjusted metrics.

## Insights used
- The 120-day trend momentum component creates high turnover (135.0) and poor recency ICIR (-0.473). Replace this slow momentum with a faster, liquidity-conditioned regime signal like Amihud or volume-weighted price pressure.
- The volatility dampener uses a simple rolling mean of high/low range. Replace with the Parkinson range estimator (volatility term structure) to better capture intraday microstructure risk and improve the Sortino ratio.
- Factor autocorr (0.701) is too low for a robust signal, leading to high turnover. Increase the smoothing window (EMA/DECAYLINEAR) of the primary signals to stabilize the rank and lower the turnover reg.

## Concrete changes from the parent
1. **Replaced slow 120-day trend with a volume-weighted faster momentum component and liquidity interaction.** — High turnover driven by slow, lagging momentum signals harms net PnL. Weighting momentum by volume conviction and shortening the window improves signal freshness and alignment with recent price action.
2. **Upgraded volatility dampener to a decay-weighted Parkinson range estimator.** — Simple rolling mean volatility is noisy. Parkinson range provides a more accurate measure of intraday volatility, which better protects the beta-neutral book from extreme idiosyncratic spikes.
3. **Increased signal smoothing (EMA) and unified the synthesis weights.** — Low factor autocorrelation leads to excessive churn. Increasing the smoothing window acts as a natural turnover regularizer while preserving the signal's information decay structure.

