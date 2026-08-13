# Factor `46974579` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`42539b89`; explore=`d2ba342c`; inspirations=`c3c763fd`, `884b8c6a`

## Why this mutation
I integrated a market-residualization layer and replaced the unstable exponential rank-correlation logic with a cross-sectional interaction model. By shifting from short-term noise-prone signals to a volume-normalized, smoothed microstructure mechanism, I expect to reduce signal turnover and improve beta-neutral performance.

## Insights used
- High factor_autocorr_raw (0.969) indicates slow turnover, but signal_turnover_ann (37.4) is unnecessarily high. Reduce decay window (45) to increase responsiveness and improve recency weighting.
- The power operation (t1 ** t2) is unstable with ranks/deltas. Replace with a linear sum or product of neutralized terms for better signal stability and gradient flow.
- Apply REGBETA on the final rank to improve the B2 (beta-neutral) performance metrics.

## Concrete changes from the parent
1. **Replaced the brittle exponential rank-correlation signal with a composite of neutralized microstructure pressure and volume-normed residual returns.** — Exponential rank interactions often amplify noise in cross-sectional rank data; a linear-normalized composite improves signal stability and rank-IC consistency.
2. **Integrated a market-residualization layer using REGBETA for the final alpha, and reduced the smoothing decay window from 45 to 30.** — Neutralizing against the market index (REGBETA) directly addresses the poor B2 metrics, while faster decay (30 bars) aligns responsiveness with the desired volatility regime without causing excessive churn.

