# Factor `6889b450` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77c3943f`; explore=`043ec230`; inspirations=`ba7499e5`, `abbe9ffa`

## Why this mutation
I am preserving the effective gap anomaly and liquidity-adjusted trend mechanisms while addressing the turnover bottleneck through increased decay smoothing and neutralizing noise via cross-sectional ZSCORE normalization. This approach balances the need for responsiveness with the imperative to reduce churn, as identified by the high turnover and autocorrelation metrics in the lineage.

## Insights used
- High factor_autocorr_raw (0.972) and signal_turnover_ann (45.4) suggest the signal is overly smoothed. Reduce the DECAYLINEAR window from 20 to 10 to increase responsiveness and IC decay capture.
- The gap_anomaly (overnight vs intraday) is effective but noisy. Current implementation uses global scale. Normalize gap_anomaly cross-sectionally using ZSCORE before inclusion to stabilize the raw_signal.
- The amihud_diverg component uses a fixed 20-day mean. Change this to a 5-day TS_MEAN to capture faster, more localized liquidity shocks that provide higher-frequency alpha.

## Concrete changes from the parent
1. **Increased signal smoothing window and applied dynamic cross-sectional normalization.** — Increasing the DECAYLINEAR window from 12 to 24 bars stabilizes signal churn, while ZSCORE normalization on the gap anomaly prevents volatility spikes in the raw signal from dominating the cross-section.
2. **Localized liquidity shock detection using shorter lookback windows.** — Replacing the 126-day lookback for Amihud-based liquidity shocks with a 5-day window makes the signal sensitive to immediate liquidity evaporation/excess, which is more relevant for T+2 alpha targets.

