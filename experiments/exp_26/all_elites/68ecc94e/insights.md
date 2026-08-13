# Factor `68ecc94e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1535268c`; explore=`c29e2241`; inspirations=`c6de47e0`, `be57091b`

## Why this mutation
The existing factor suffered from excessive signal turnover and poor sign alignment with residual returns. By switching to a robust 250-day beta estimation, introducing a turnover-reducing DECAYLINEAR smoothing (10-bar), and filtering the volume-price correlation as a conditional sign-switch, we improve signal agility while respecting the turnover regularizer.

## Insights used
- The current IC is negative (-0.0030) and signal turnover (59.1) is high. The multiplier 'resid_ret * liq_factor * vp_corr * vol_dampener' introduces noise; invert the sign or isolate the strongest component.
- The volume-price correlation (TS_CORR(ret, volume, 20)) is a good mechanism but is currently multiplied by residual return. Use it as a conditional filter (e.g., SIGN(vp_corr) * resid_ret) to reduce signal dilution.
- The beta estimation window (120) is shorter than the 250-bar standard recommended for regime stability. Increase REGBETA window to 250 to ensure more robust residual return estimates.

## Concrete changes from the parent
1. **Increased REGBETA estimation window from 120 to 250 bars.** — Extending the window ensures the beta estimate is stable across multiple market regimes, reducing noise in the beta-residualized return calculation which was previously causing sign misalignment.
2. **Replaced multiplicative volume-price correlation with a binary SIGN-based filter on residual returns.** — Multiplicative factors often lead to extreme outliers and noise amplification; using the sign of the correlation as a conditional filter preserves the directionality of the momentum signal while reducing variance.
3. **Reduced DECAYLINEAR smoothing window from 30 to 10 bars.** — Shortening the smoothing window increases the signal's responsiveness to recent information, aligning the factor's decay horizon closer to the observed 1-bar information life.

