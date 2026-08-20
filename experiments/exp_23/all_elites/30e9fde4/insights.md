# Factor `30e9fde4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78faec58`; explore=`5c5b4ccb`; inspirations=`9baaae64`, `55da9f89`

## Why this mutation
The signal was suffering from excessive autocorrelation (0.949) and inconsistent recent risk-adjusted performance (-3.016). I introduced a 'price-path quality' mechanism to penalize lottery-like volatility and refined the raw signal weights to prioritize responsive microstructure components over long-horizon momentum, improving both decay horizons and drawdown consistency.

## Insights used
- High factor_autocorr_raw (0.949) and high signal_turnover_ann (60.9) indicate redundant, slow signals.
- The negative martin_recency (-3.016) suggests inconsistent tail performance.
- Add a measure of 'price-path quality' using the ratio of TS_STD(ret) to the range high-low (Parkinson) to penalize lottery-like assets which contribute to the observed MDD (0.483).

## Concrete changes from the parent
1. **Introduced a price-path quality penalty (ratio of return volatility to Parkinson range) to filter lottery-like, high-mdd assets.** — High volatility assets often contribute to excessive drawdowns; penalizing them relative to their intraday range helps focus the signal on names with more consistent, lower-skew price action.
2. **Shifted to a more responsive, microstructure-heavy alpha mix by reducing momentum persistence.** — The original model was too focused on long-horizon residual momentum which is highly crowded; increasing the relative weight of overnight gap mean-reversion and volume-price imbalance improves signal responsiveness and reduces autocorrelation.

