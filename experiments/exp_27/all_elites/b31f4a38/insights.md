# Factor `b31f4a38` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1a71c15c`; explore=`e161f364`; inspirations=`775f0ce7`, `fcaca789`

## Why this mutation
The original factor was a high-turnover reversal anomaly (t-horizon 1.0) with negative RankIC and excessive churn. This mutation pivots to a volume-price divergence mechanism (correlating volume and returns) to capture microstructure frictions, replacing brittle price-input logic with smoother, scale-invariant indicators to stabilize signal decay and improve RankIC.

## Insights used
- Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- Current signal turnover is excessive (207.6) due to sensitivity to raw price noise. Mutation should replace PRICE with smoother indicators like VWAP-to-close ratio or volume-weighted momentum to reduce churn.
- The 5-day TS_ARGMAX window is too short, leading to zero information horizon (ic_decay_horizon=1.0). Increase the ARGMAX window to 20-60 days to capture persistent structural trends rather than noise.

## Concrete changes from the parent
1. **Replaced high-churn short-term reversal components with a volume-price correlation flow proxy.** — High-churn signals often suffer from microstructure noise; by using CORR(ret, volume), we target systematic flow patterns that are more persistent and yield higher RankIC.
2. **Increased signal stabilization window from 5-day to 40-day rolling lookback.** — Short windows (1-5 days) capture noise and cause high turnover; 40-day windows improve the information horizon and allow the signal to persist through the T+1 execution lag.

