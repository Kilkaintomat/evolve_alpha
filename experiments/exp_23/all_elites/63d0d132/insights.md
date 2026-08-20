# Factor `63d0d132` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3db72cb8`; explore=`9005e974`; inspirations=`342929e0`, `98cfd545`

## Why this mutation
This mutation preserves the strong momentum-reversal core while introducing a robust overnight-gap component and replacing static volatility normalization with decay-weighted volatility for better regime responsiveness. These changes directly address the identified high turnover and profit inconsistency by balancing trend-following with microstructure-aware risk management.

## Insights used
- The signal has high turnover (187.0) and low autocorrelation (0.510), reducing fitness by 0.467. The current momentum decay (252) is too slow to offset high-frequency noise from microstructure components.
- Introduce an overnight gap return component (open/close ratio) to complement the intraday microstructure alpha, as current components are heavily focused on daily price/volume ratios.
- The Parkinson volatility normalization (vol_regime) uses a 120-bar mean. Replacing this with a decay-weighted volatility metric would provide better responsiveness to rapid market shocks.

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open/Close ratio) to capture intraday-to-overnight price anomalies.** — Overnight gaps often contain different liquidity information than intraday trends; including this diversification source improves the signal's information depth and helps decouple it from pure momentum noise.
2. **Replaced simple 120-bar Parkinson volatility mean with a 60-day decay-weighted volatility (DECAYLINEAR) for dynamic scaling.** — Decay-weighted normalization adapts more rapidly to sudden volatility regimes than a simple rolling mean, reducing signal attenuation during low-volatility periods and preventing over-leveraging in high-volatility spikes.
3. **Reduced the momentum decay window from 252 to 90 bars and added a volatility-adjusted weight constraint.** — Shortening the decay horizon increases signal responsiveness to structural shifts, directly targeting the high turnover caused by the slow, lagging momentum component.

