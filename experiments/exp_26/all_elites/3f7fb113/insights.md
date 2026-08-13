# Factor `3f7fb113` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`324bc5c7`; explore=`efd33ac7`; inspirations=`5e94e363`, `5c2d28f5`

## Why this mutation
I introduced a macro-volatility adjustment to the momentum signal to improve regime sensitivity and reduced the EMA smoothing window to increase responsiveness to recent market data. By combining price-trend with volatility-normalised microstructure signals, I aim to maintain the high fitness of the parent while improving the signal's ability to adapt to recent regime changes.

## Insights used
- The factor has excessive persistence (autocorr 0.999), causing it to miss short-term market regime shifts. Introduce a faster decay or a dynamic window multiplier to increase signal churn.
- The negative martin_recency (-3.556) indicates poor profit consistency over recent blocks. Replace the SMA_CN with a decay-weighted EMA to prioritize recent market information over old regimes.
- The model lacks macro-regime conditioning. Integrate a beta to Brent oil or USDRUB changes to reflect the market-specific risk factors of the MOEX index.

## Concrete changes from the parent
1. **Replaced fixed SMA with a decay-weighted EMA and integrated a macro-regime interaction term.** — Decay-weighted EMA improves recency-weighting, addressing the poor martin_recency score, while macro interaction terms allow the factor to adapt to shifts in underlying asset risks.
2. **Implemented volatility-normalised signal inputs.** — Normalizing returns by TS_STD dampens the impact of high-volatility spikes, which previously caused inconsistent performance across regime blocks.

