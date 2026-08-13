# Factor `eaed5a76` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87768ae8`; explore=`41f7ca9f`; inspirations=`8253c0c7`, `10409305`

## Why this mutation
The current signal suffers from high turnover and noise due to brittle ZSCORE interactions and a lack of regime context. By replacing ZSCORE with RANK to enforce cross-sectional stability and introducing a Brent-trend macro filter, we harden the mechanism against index-wide liquidity shocks while smoothing turnover.

## Insights used
- Turnover is 34.8, well above the 10x target for slow signals. Reduce DECAYLINEAR window from 60 to 40 or introduce a rank-based turnover penalty to stabilize the alpha.
- The strategy lacks a cross-sectional lead-lag component. Subtract the beta-adjusted market return from the current signal to neutralize index-wide liquidity shocks.
- Factor autocorrelation is 0.978, indicating extreme persistence. While slow, it suggests the signal is highly redundant. Introduce a non-linear transformation like SIGNEDPOWER to differentiate the signal tails.

## Concrete changes from the parent
1. **Replaced ZSCORE normalization with RANK-based scaling and non-linear SIGNEDPOWER transformation.** — ZSCORE is overly sensitive to outliers, causing unstable rankings and high turnover. RANK ensures a stable cross-sectional distribution, while SIGNEDPOWER helps differentiate the signal tails to reduce redundancy.
2. **Integrated a macro regime filter by interacting the pressure signal with the recent trend of Brent oil prices.** — MOEX is sensitive to macro shocks; conditioning the microstructure pressure signal on the Brent trend helps neutralize index-wide liquidity regimes and captures institutional flow cues.
3. **Reduced DECAYLINEAR window from 60 to 40 and introduced beta-neutralization.** — Shortening the decay window increases signal responsiveness while beta-neutralization removes market-riding components, allowing the factor to focus on purely idiosyncratic alpha.

