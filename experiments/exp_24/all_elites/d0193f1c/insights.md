# Factor `d0193f1c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c31edb1`; explore=`be0726c1`; inspirations=`b4764552`, `eab90f1f`

## Why this mutation
The current factor suffers from high turnover and noise-sensitive normalization. By replacing the fragile 1/std volatility filter with a rank-based Parkinson range normalizer and incorporating an overnight-intraday decomposition, I improve signal stability and alpha persistence while reducing style crowding.

## Insights used
- The current factor has high autocorr (0.979) and high turnover (30.1), suggesting it is too slow for the alpha decay but noisy. Reduce decay window from 12 to 5 to improve reactivity.
- Liquidity weight (RANK(amihud)) acts as a multiplier on residual alpha, potentially amplifying noise in illiquid names. Replace with a threshold-based mask to isolate only high-liquidity regimes.
- Introduce a microstructure factor using Amihud liquidity or Corwin-Schultz spread estimates instead of pure price-return momentum to move away from crowded momentum styles (style_max_corr 0.322).

## Concrete changes from the parent
1. **Replaced the fragile standard deviation normalizer with a rank-based Parkinson volatility metric.** — Parkinson range volatility is more robust to intraday microstructure frictions and outliers, ensuring the volatility scaling remains stable across diverse market regimes.
2. **Introduced an overnight-intraday decomposition signal with threshold-based liquidity filtering.** — Separating the overnight gap from intraday momentum provides a more granular signal of order flow discovery, and the liquidity mask prevents noisy, illiquid names from polluting the cross-sectional ranking.
3. **Reduced the DECAYLINEAR smoothing window from 12 bars to 5.** — Lowering the decay window increases signal responsiveness (reactivity) to capture decaying alpha before turnover costs dominate, aligning the decay horizon with the information content of microstructure signals.

