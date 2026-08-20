# Factor `acfcf95e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `0e908435`

## Why this mutation
I am introducing a liquidity-adjusted momentum-reversal hybrid by combining a 20-bar VWAP-to-Close ratio for trend detection with a 5-bar volume-weighted turnover ratio to condition the signal. This structural change targets the high turnover and low persistence identified in parent factors by utilizing volume-price interplay rather than simple price deltas.

## Insights used
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The model lacks overnight signal components. Incorporate Open-to-Close vs Close-to-Open return decomposition to exploit gap-based overnight reversal patterns common in MOEX data.

## Concrete changes from the parent
1. **Implemented a volume-weighted liquidity-momentum mechanism using the ratio of VWAP to Close, smoothed with a 20-bar EMA.** — Replacing simple SMA with VWAP-based metrics captures microstructure liquidity friction, while EMA smoothing reduces signal noise and turnover-driven transaction costs.
2. **Added an overnight gap reversal component using the difference between Open and previous Close, cross-sectionally ranked.** — Integrating overnight price gaps targets the mean-reversion anomalies present in MOEX open auctions, providing an independent alpha source to the intraday trend.

