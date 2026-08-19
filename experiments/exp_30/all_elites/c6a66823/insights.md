# Factor `c6a66823` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`46c4199f`; explore=`b9e1567e`; inspirations=`84457208`, `a2c789b9`

## Why this mutation
The current signal is plagued by excessive churn and style-cloning. I am replacing the simple EMA momentum with a non-linear interaction between relative volume-weighted residual returns and a regime-dependent macro-spread, and using a significantly longer decay window to anchor the signal to structural trends rather than noise.

## Insights used
- High factor_autocorr_raw (0.971) and signal_turnover_ann (390.3) indicate excessive churn.
- Style_max_corr (0.915) shows the factor is a near-clone of existing momentum/reversal styles.
- Incorporate exogenous context (e.g., USDRUB or Brent trends) to differentiate the mechanism and lower correlation to style anchors.

## Concrete changes from the parent
1. **Replaced simple idiosyncratic momentum with a volume-weighted residual trend interaction.** — Standard momentum is prone to high turnover; weighting by relative volume filters for conviction and stabilizes the rank, reducing the turnover penalty.
2. **Introduced a regime-dependent macro-spread (USDRUB trend) to bias the signal.** — Style correlation is high because the factor is a generic momentum clone; adding macro-context differentiates the mechanism and forces it to adapt to exogenous market regimes.
3. **Increased the DECAYLINEAR smoothing window to 150 bars.** — Short windows (20 bars) capture too much noise and lead to excessive churn. A 150-bar window aligns the signal frequency with the structural alpha decay horizon.

