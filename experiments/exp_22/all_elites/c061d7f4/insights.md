# Factor `c061d7f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9af596f9`; explore=`12430289`; inspirations=`5cfcdc7e`, `2e7d0e0a`

## Why this mutation
I am introducing a multi-factor additive ensemble that replaces the multiplicative interaction, which was a source of noise. I am also incorporating an Amihud-based liquidity shock mechanism and lengthening the decay window to address high signal churn.

## Insights used
- The signal uses multiplicative interaction of 4 different rank factors. Evidence: raw_signal multiplication. This likely causes extreme signal noise and low IC stability. Strategy: switch to a weighted additive ensemble.
- Factor turnover is high (63.4) relative to the 0.933 autocorrelation. This drains fitness. Evidence: turnover_reg 0.159. Strategy: Increase the DECAYLINEAR window from 10 to 40+ to reduce churn.
- Incorporate volume-price interplay by adding VWAP-deviation (close/vwap - 1) or relative turnover vs. moving average. Current logic ignores liquidity shocks which drive MOEX return dispersion.

## Concrete changes from the parent
1. **Replaced multiplicative signal interaction with a weighted additive ensemble using normalized ranks.** — Multiplicative combinations amplify outlier noise and reduce IC stability. Additive ensembles provide a more robust blending of diverse anomalous signals.
2. **Increased decay window from 10 to 45 bars and introduced an Amihud-style liquidity impact measure.** — Longer decay periods reduce turnover-related fitness drag, while adding liquidity sensitivity (abs_ret / value) captures structural volume-based alpha.

