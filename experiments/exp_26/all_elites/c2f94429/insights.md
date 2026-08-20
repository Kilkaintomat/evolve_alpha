# Factor `c2f94429` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2a91a6ad`; explore=`7235714f`; inspirations=`55bc28fd`, `77157663`

## Why this mutation
This evolution synthesizes high-conviction volume-weighted momentum with a more robust, non-linear volatility scaling mechanism. By replacing static weights with rank-based normalization and sharpening the Parkinson volatility input, we optimize for signal stability and cross-sectional edge as suggested by the beneficial insights.

## Insights used
- Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.
- The current trend signal uses volume-weighted returns effectively but is sensitive to noise. Replace TS_MEAN(vol, 60) with a DECAYLINEAR(vol, 60) to provide a smoother volume baseline for more consistent conviction filtering.

## Concrete changes from the parent
1. **Implemented a non-linear volatility penalty by applying a power transformation to the Parkinson range rank, creating a more aggressive dampening of noisy regimes.** — Linear volatility scaling proved insufficient for mitigating tail-risk in trending regimes; a non-linear gate (1/(1+RANK(vol)^2)) forces the signal to abstain more aggressively during high-volatility, low-signal-quality periods.
2. **Replaced the simple TS_MEAN volume baseline with a DECAYLINEAR volume baseline, and extended the trend decay window from 60 to 90.** — Smoothing the volume-conviction baseline and slowing the trend signal decay reduces signal noise and rank autocorrelation, helping to manage the turnover penalty while maintaining rank IC stability.

