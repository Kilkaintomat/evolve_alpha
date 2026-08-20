# Factor `8c1adb8c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`130b06e1`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
This model transitions from simple price-momentum to a residualized, liquidity-conditioned reversal mechanism. By decomposing the overnight gap and using VWAP-relative pricing, we capture microstructure frictions while reducing excessive turnover via exponential smoothing.

## Insights used
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- The model lacks overnight signal components. Incorporate Open-to-Close vs Close-to-Open return decomposition to exploit gap-based overnight reversal patterns common in MOEX data.
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.

## Concrete changes from the parent
1. **Implemented overnight gap and intraday residualization using VWAP.** — Separating overnight returns (close-to-open) from intraday returns (open-to-close) against VWAP benchmarks isolates behavioral gaps, improving signal independence from general market momentum.
2. **Added EMA smoothing to the cross-sectional factor output.** — Applying an exponential moving average to the final factor reduces high-frequency noise and churn, lowering the turnover penalty which was the primary drag on the parent's fitness.

