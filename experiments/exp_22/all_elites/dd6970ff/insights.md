# Factor `dd6970ff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fa32d149`; explore=`14cab0f2`; inspirations=`8fd9a23f`, `1c9c763c`

## Why this mutation
This mutation preserves the institutional microstructure signal (VWAP pressure) while moving from a rigid macro-tilt towards a more adaptive, liquidity-conditioned reversal mechanism to reduce turnover. By introducing a vol-of-vol filter based on Parkinson range, we suppress signals during high-noise regimes to improve Martin recency and consistency.

## Insights used
- Factor is overly slow (autocorr 0.978) and suffers from high turnover (signal_turnover_ann 37.4). Shift focus from long-term trend anchors to faster, short-term liquidity-conditioned reversals to lower turnover and improve recency IC.
- The VWAP pressure term (vwap - close) is a strong institutional signal. Enhance it by weighting by relative volume (volume / rolling_median_volume) to prioritize trades that signify genuine institutional conviction.
- Incorporate a vol-of-vol or range-based volatility filter (e.g., Parkinson range) to suppress positions during high-noise, low-conviction regimes.

## Concrete changes from the parent
1. **Integrated liquidity-weighting for the institutional signal component.** — Weighting VWAP-pressure by relative volume (actual / median volume) filters out low-conviction price deviations, increasing signal reliability.
2. **Implemented a regime-aware volatility filter using the Parkinson range.** — Suppressing the factor during high vol-of-vol regimes mitigates the Martin ratio degradation observed in past iterations by avoiding high-noise market segments.
3. **Reduced the smoothing decay window and introduced a faster reversal component.** — Reducing decay from 30 to 15 bars addresses the excessive signal lag, aiming to capture alpha before it decays while maintaining reasonable turnover.

