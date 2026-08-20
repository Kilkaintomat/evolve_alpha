# Factor `ba0b7182` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b3a86318`; explore=`88a25a35`; inspirations=`3d70a220`, `0ae380cc`

## Why this mutation
The current signal has excessive persistence (autocorr 0.999) and high turnover costs due to long smoothing windows. I am replacing the rigid 60-bar DECAYLINEAR with a faster 10-bar EMA to capture microstructure, and introducing a volume-to-value ratio to scale the signal by liquidity, addressing the near-zero RankIC.

## Insights used
- The signal uses extreme smoothing (60-bar DECAYLINEAR), leading to excessive signal persistence (autocorr 0.997) and high turnover (112.2). Reduce smoothing windows to balance information decay and execution costs.
- Current signal (TS_MIN/close) is a basic reversal proxy. Introduce price-volume interaction (e.g., turnover-weighted reversal) to improve rank correlation, as the current RankIC is near zero (0.0011).

## Concrete changes from the parent
1. **Replaced the 60-bar DECAYLINEAR smoother with a 10-bar EMA.** — High persistence (autocorr ~0.999) suggests the factor is too slow to capture intraday anomalies; a faster window improves information recency.
2. **Incorporated a liquidity weight using volume divided by ruble turnover.** — Scaling by turnover-to-volume helps emphasize price moves that are more likely to be information-driven rather than liquidity-noise, improving RankIC.

