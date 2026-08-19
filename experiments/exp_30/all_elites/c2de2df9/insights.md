# Factor `c2de2df9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`66b503d3`; explore=`891fe145`; inspirations=`9f51479c`, `d740ca76`

## Why this mutation
The current overnight gap signal is ineffective and generates excessive turnover. I replaced the simple gap mechanism with an intraday liquidity-shock proxy based on VWAP-deviation and volume conditioning, which provides more structural robustness and improves signal persistence against the T+1 execution lag.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The factor ignores intraday microstructure. Replacing the gap reversal with a VWAP-deviation or Amihud liquidity-shock mechanism would provide a more robust anomaly than simple overnight gaps.
- Martin_recency is poor (-1.413), indicating inconsistent profit across time. Introduce a regime-switching bias using the RUONIA or USDRUB trend (e.g., multiply signal by SIGN(DELTA(ruonia, 20))) to adjust for macro sensitivity.

## Concrete changes from the parent
1. **Replaced the simple overnight gap reversal with a VWAP-based liquidity pressure signal.** — Overnight gaps are prone to noise; intraday VWAP-deviation captures institutional liquidity imbalances more effectively, which is a structural mechanism for intraday alpha.
2. **Increased DECAYLINEAR smoothing window to 250 bars.** — A significantly longer decay window reduces signal churn and allows the factor to survive the T+1 execution lag, directly addressing the high turnover regularizer.
3. **Added a regime-switching multiplier using the 20-bar trend of RUONIA.** — Conditioning the factor on the macro interest rate environment helps stabilize performance across different regimes, addressing the poor Martin_recency metric.

