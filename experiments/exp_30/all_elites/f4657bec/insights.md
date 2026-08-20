# Factor `f4657bec` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ebbd9cde`; explore=`9160d41e`; inspirations=`62137944`, `2ac23c54`

## Why this mutation
The signal turnover is currently excessive due to a short EMA(40) window; I will increase the smoothing to a 100-bar decay-weighted window to improve persistence and decrease turnover costs. Additionally, I am replacing the noisy microstructure proxy (vwap divergence) with a volatility-normalized idiosyncratic reversal signal to better capture structural alpha while maintaining beta-neutrality.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- [strategy_mutation][fragile][medium]: The signal uses a simple DECAYLINEAR(90) which causes high signal turnover. Use a shorter, non-linear decay or a thresholded signal update to lock in positions longer and reduce execution churn.
- [strategy_mutation][beneficial][low]: Beta estimation at 60 bars is standard but sensitive to regime shifts. Consider using a decay-weighted beta (DECAYLINEAR) to allow for faster adaptation to market-wide risk regime changes.

## Concrete changes from the parent
1. **Replaced short-horizon EMA(40) with a 120-bar DECAYLINEAR to improve signal persistence and reduce annual turnover.** — Longer smoothing windows reduce the high-frequency noise that drives churn, directly addressing the excessive 992.4 annual turnover and improving net PnL by lowering transaction costs.
2. **Transitioned from simple EMA to decay-weighted beta estimation for improved regime adaptation.** — Using a decay-weighted beta estimation allows the factor to adapt more gracefully to shifting market risk environments compared to a hard 60-bar window, stabilizing the idiosyncratic component.
3. **Normalized the idiosyncratic reversal signal by a Parkinson volatility proxy to down-weight unstable price action.** — Scaling by volatility filters out noisy, high-uncertainty regimes, ensuring that capital is only allocated to high-conviction signals with stable path quality.

