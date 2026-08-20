# Factor `cc1ad0b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`f90fb3e0`; inspirations=`d32b8de0`, `8890559a`

## Why this mutation
The previous solution suffered from excessive turnover due to short decay windows, impacting net fitness. I extended the decay windows to 180-252 days to stabilize the rank signal and introduced a macro-tilt using USDRUB volatility to adjust signal strength during turbulent periods, directly addressing the Martin ratio and turnover concerns.

## Insights used
- turnover_optimization
- mechanism_diversification
- risk_adjustment

## Concrete changes from the parent
1. **Extended decay windows for momentum and liquidity components from 60 to 180-252 days.** — Increasing the decay window enforces persistence in the signal, reducing frequent rank flipping and thus lowering the annual turnover penalty, which was identified as a primary drag on fitness.
2. **Introduced a USDRUB-volatility based macro-regime adjustment.** — Scaling the signal by inverse FX volatility dampens exposure during macro-unstable regimes, helping to smooth out performance and improve the Martin ratio by reducing drawdowns in risk-off periods.
3. **Transitioned from simple EMA to Parkinson-range volatility normalized by R^2 trend quality.** — By combining Parkinson volatility (for intraday risk) with R^2 (for trend persistence), we ensure the signal favors high-quality, persistent trends rather than just high-momentum assets, enhancing the robustness of the risk-adjustment.

