# Factor `ad3e213d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`27333dbc`; inspirations=`c6b6217f`, `c3c07f08`

## Why this mutation
The factor is currently penalized by high turnover and slow responsiveness. I introduced a Corwin-Schultz liquidity friction component to capture microstructure anomalies and replaced the static 90-day trend with a more responsive regime-aware volatility filter to improve Martin ratio consistency.

## Insights used
- Factor is overly slow (autocorr 0.967) and penalized by turnover_reg (0.118). Reduce EMA window or use shorter-term components to decrease signal lag and improve sensitivity.
- Martin_recency is poor (-2.889), suggesting performance is not consistent across blocks. Replace static 252-day vol scaling with a regime-aware volatility filter to improve stability.
- The 90-day DECAYLINEAR trend is redundant with 252-day dist_to_high. Replace one with a liquidity-based factor (e.g., Amihud or turnover-ratio) to reduce style correlation (0.698).

## Concrete changes from the parent
1. **Integrated Corwin-Schultz liquidity friction proxy to replace redundant long-term trend components.** — High-frequency microstructure friction is often a strong, independent predictor of short-term cross-sectional returns. Replacing redundant long-term momentum with this reduces style correlation.
2. **Replaced static 252-day volatility scaling with regime-aware adaptive volatility filter.** — Static scaling fails to adapt to sudden market regime shifts. An adaptive filter helps derisk during high-volatility regimes, improving consistency (Martin ratio).
3. **Reduced trend smoothing window to improve signal responsiveness.** — The previous 90-day window was too slow, leading to high autocorrelation and excessive turnover costs; reducing this helps the signal capture regime transitions faster.

