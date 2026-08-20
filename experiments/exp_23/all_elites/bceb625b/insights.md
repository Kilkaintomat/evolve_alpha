# Factor `bceb625b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e6e8cf89`; explore=`ff58441d`; inspirations=`b8eb7054`, `c91978df`

## Why this mutation
This mutation stabilizes the high-turnover strategy of the parent by increasing decay windows, while introducing oil-linked macro-tilt for better regime adaptability and residual volatility scaling to protect alpha generation. The core mechanism remains an idiosyncratic momentum factor, now more robust to microstructure noise and macro-regime shifts.

## Insights used
- strategy_mutation[beneficial][high]: Current signal turnover (56.3) is high, dragging fitness due to regularizer. Increase decay window of DECAYLINEAR from 30 to 60+ to stabilize rank autocorrelation and reduce turnover costs.
- strategy_mutation[beneficial][medium]: The macro-tilt uses USDRUB volatility; however, the model ignores BRENT oil prices which are structurally linked to the Russian market. Integrate BRENT price-relative momentum to improve regime adaptability.
- strategy_mutation[beneficial][medium]: Parkinson range vol is used for scaling, but it is not residualized. High idiosyncratic vol stocks are currently penalized uniformly; scale by residual volatility instead to avoid penalizing stock-specific alpha.

## Concrete changes from the parent
1. **Increased the smoothing decay window of the momentum factor and regime-modulation components from 30 to 90 bars.** — Signal churn was significantly eroding the fitness via the turnover regularizer; a longer decay window enforces persistence and reduces execution costs.
2. **Integrated BRENT crude oil price momentum into the regime-adjustment block.** — BRENT is a fundamental driver of the Russian market; adding this macro-tilt allows the factor to dynamically adjust positions based on oil-linked macro-risk regimes.
3. **Switched from Parkinson range volatility to residual volatility scaling for normalization.** — Scaling by total volatility penalizes stocks with naturally high idiosyncratic alpha; residual volatility scaling isolates and rewards stock-specific signal strength.

