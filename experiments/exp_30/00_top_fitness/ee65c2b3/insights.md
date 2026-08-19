# Factor `ee65c2b3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57690192`; explore=`48bc6f91`; inspirations=`62137944`, `9160d41e`

## Why this mutation
I am replacing the high-churn liquidity pressure signal with a more robust, low-turnover mechanism combining volume-to-shares turnover and price distance from rolling highs. This addresses the high turnover penalty and improves RankIC by anchoring the signal to long-term momentum-reversal and fundamental liquidity.

## Insights used
- Factor is nearly static (autocorr 0.999), leading to high signal turnover penalty. Reduce DECAYLINEAR window from 120 to 20-40 to capture faster microstructure mean reversion signals.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Replace linear scaling with a rank-based liquidity filter to reduce style overlap with canonical liquidity factors.

## Concrete changes from the parent
1. **Replaced raw volume pressure with turnover-normalized volume (volume/shares outstanding) and added a distance-to-high reversal component.** — Normalizing by shares outstanding creates a cross-sectionally stable liquidity measure, while the distance-to-high component provides a structural reversal mechanism that helps capture mean reversion in overextended stocks.
2. **Adjusted DECAYLINEAR window from 120 to 40 bars.** — The 120-bar window was overly aggressive in smoothing, creating high autocorrelation and sluggish responses to intraday anomalies; a 40-bar window provides better responsiveness while maintaining signal persistence.

