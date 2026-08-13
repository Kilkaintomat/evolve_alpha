# Factor `8ccaad4f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9ac28948`; explore=`ea667da2`; inspirations=`e46f4fbc`, `9333400d`

## Why this mutation
The current factor suffers from high turnover (77.1) and an aggressive 8-bar decay window, which inflates turnover costs. By lengthening the final smoothing window and replacing the hard Parkinson gate with a smoother, robust volatility penalty, I aim to preserve the alpha signal while significantly reducing churn and improving the RankICIR.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines multiple anomalies (momentum, spread, gap, volume divergence). The turnover is high (77.1). Reducing the reliance on noisy components will lower turnover and improve the RankICIR, which is currently 0.206.
- [parameter_tuning][fragile][medium]: The 8-bar DECAYLINEAR in the final step is too aggressive, contributing to high signal turnover. Lengthening this window to 21 bars will stabilize the ranking and reduce the 0.193 turnover penalty.
- [strategy_mutation][neutral][low]: The Parkinson regime gate (regime_gate) uses a 20-day EMA. Volatility-based gating often works better with longer windows to capture regime shifts rather than daily noise. Increase EMA to 60 days.

## Concrete changes from the parent
1. **Increased signal smoothing window from 8 bars to 21 bars for the final DECAYLINEAR output.** — Lengthening the final decay window reduces signal churn and enhances the persistence of the alpha, which is critical for lowering turnover costs and improving the RankICIR under the current fitness function.
2. **Extended Parkinson volatility gate EMA window from 20 to 60 days.** — A longer volatility window captures more meaningful regime shifts and avoids over-reacting to short-term daily spikes, leading to more stable exposure and improved tail-risk management.

